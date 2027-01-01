// LeafPeek in development mode the whole way, as a developer has it: `npm run dev`, the reader for development, a made-up game that is shared, a press in the plugin's panel, and the program that saves (rust/keeper/). The folders are the test's own.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, beforeAll, expect, inject, it, onTestFinished } from "vitest";
import { pixelsOf } from "../../../tools/pixels.mjs";
import { makeReader } from "../../scripts/reader.ts";
import { latestIn } from "../../shared/reader-files.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { startDev, type Dev } from "../dev.ts";
import { OverlayProgram } from "../overlay-program.ts";
import { whySkipped } from "../real-reader.ts";
import { DEVELOPMENT_KEY, OF_CARGO } from "../settings.ts";
import { standIn } from "./canvas.ts";
import { hearsNews, startChromiumBesideOverlay } from "./chromium.ts";

const LIMIT = 20_000;
/** The panel waits 30 seconds for the answer to a capture (rust/development/src/panel.rs). */
const GIVES_UP = 60_000;
const skipped = whySkipped();

let database: Database, made: string;
/** Both readers, as they lie beside each other in a folder in which `npm run dev` was started with and without `--plain`. */
let reader: Record<string, Buffer>;
beforeAll(async () => {
  if (skipped) return;
  expect(spawnSync(process.execPath, [fileURLToPath(new URL("../../../tools/build-keeper.mjs", import.meta.url))], { stdio: ["ignore", "ignore", "inherit"] }).status).toBe(0);
  made = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  for (const development of [true, false]) makeReader(made, development);
  reader = Object.fromEntries([latestIn(made, true)!, latestIn(made)!].flatMap((version) => readdirSync(join(made, version)).map((name) => [`reader/${version}/${name}`, readFileSync(join(made, version, name))])));
  database = await emptyDatabase();
}, 900_000);
afterAll(async () => {
  await database?.[Symbol.asyncDispose]();
  if (made) rmSync(made, { recursive: true, force: true });
});

const TASK = { title: "A shop", work: "leafpeek.work/made-up", kind: "capture", platform: "any", pictures: "browser", amount: 3, instructions: "Open one." };

/** The site, with folders of its own for the tasks and the data, and a page that is signed in and shares the game. */
async function begins(how: "DEVELOPMENT" | "--plain"): Promise<{ dev: Dev; data: string; browser: Browser; context: BrowserContext; page: Page; overlay: OverlayProgram; written: string[] }> {
  const folder = mkdtempSync(join(made, "one-")), [data, tasks] = [join(folder, "data"), join(folder, "tasks")];
  mkdirSync(tasks);
  writeFileSync(join(tasks, "shops.yaml"), Object.entries(TASK).map(([name, value]) => `${name}: ${value}\n`).join(""));
  const dev = await startDev({ ...OF_CARGO, LEAFPEEK_DATABASE: database.address }, {
    ...reader,
    ".env.development.local": `LEAFPEEK_NAME_SIGN_IN=yes\nSUPABASE_URL=${inject("auth")}\nSUPABASE_SECRET_KEY=${DEVELOPMENT_KEY}\nDISCORD_CLIENT_ID=\nDISCORD_CLIENT_SECRET=\n`,
    ".env.development": "",
  }, data, tasks, ...(how === "--plain" ? [how] : []));
  onTestFinished(async () => { await dev.program.stop(); });
  const overlay = await new OverlayProgram(dev.home).open();
  onTestFinished(() => overlay[Symbol.asyncDispose]());
  const browser = await startChromiumBesideOverlay([], 9, "", overlay.port);
  onTestFinished(() => browser.close());
  const context = await browser.newContext();
  context.setDefaultTimeout(LIMIT);
  const written: string[] = []; // LeafPeek's log, which its worker writes into the browser's console, and whatever else is written there
  context.on("console", (message) => written.push(message.text()));
  await standIn(context);
  const page = await context.newPage();
  await page.goto(`${dev.home}/`);
  await page.getByLabel("Name").fill("Alex");
  await hearsNews(page, () => button(page, "Sign in with this name").click());
  await shares(page);
  return { dev, data, browser, context, page, overlay, written };
}
async function shares(page: Page): Promise<void> {
  await button(page, "Share the game").click();
  await expect.poll(() => button(page, "Start").isEnabled(), { timeout: LIMIT }).toBe(true);
  await button(page, "Start").click();
}
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
async function says(page: Page, words: string | RegExp, timeout = LIMIT): Promise<void> {
  await page.locator("main").getByText(words).first().waitFor({ timeout }).catch(async (error: Error) => {
    throw new Error(`${error.message}\n${page.url()} shows:\n${await page.locator("body").innerText()}`);
  });
}
/** Has the overlay join, and shares the game again. */
async function sharesBeside(page: Page, dev: Dev, overlay: OverlayProgram): Promise<void> {
  await page.goto(overlay.address);
  await button(page, "Connect the overlay").click();
  await page.getByText(/^Joined\. The overlay is connected/).first().waitFor();
  await page.goto(`${dev.home}/`);
  await page.reload(); // the address differs only behind the #, which loads nothing
  await shares(page);
}
const pluginsOf = (page: Page) => page.evaluate(() => window.stand.view?.plugins.map(({ name }) => name) ?? []);
const events = (data: string) => readFileSync(join(data, "tasks", "events.jsonl"), "utf8").trim().split("\n").map((line) => JSON.parse(line) as Record<string, unknown>);

/** The one picture of a result is the game as the canvas showed it: each of its pixels twice across and down. A canvas and the browser's stream may be off by a little. */
function isTheGame(result: string): Buffer {
  const [name, ...more] = readdirSync(join(result, "frames")), png = readFileSync(join(result, "frames", name!)), saved = pixelsOf(png), game = pixelsOf(readFileSync(new URL("game.png", import.meta.url)));
  expect([more, saved.width, saved.height]).toEqual([[], 2 * game.width, 2 * game.height]);
  let far = 0;
  for (let y = 0; y < saved.height; y += 1) {
    for (let x = 0; x < saved.width; x += 1) {
      for (const part of [0, 1, 2]) far = Math.max(far, Math.abs(saved.data[4 * (y * saved.width + x) + part]! - game.data[4 * ((y >> 1) * game.width + (x >> 1)) + part]!));
    }
  }
  expect(far).toBeLessThanOrEqual(6);
  return png;
}

/** What was read of several words, such as the names of items, maps and shops. No program says these by chance. */
const namesIn = (value: unknown): string[] => (typeof value === "string" ? (/\w \w/.test(value) ? [value] : []) : value && typeof value === "object" ? Object.values(value).flatMap(namesIn) : []);

/** Which of these bytes stand in something that the browser keeps for the site: in any database of any of its storages, in its caches, or in the page's own storage. With `plant` they are first put there, in a database of their own. */
const keptOf = (page: Page, wanted: Buffer[], plant = false) => page.evaluate(async ([wanted, plant]) => {
  const bytesOf = (text: string) => Uint8Array.from(atob(text), (letter) => letter.charCodeAt(0));
  const settled = <Got>(asked: IDBRequest<Got>) => new Promise<Got>((done, fail) => { asked.onsuccess = () => done(asked.result); asked.onerror = () => fail(asked.error); });
  if (plant) {
    const asked = indexedDB.open("planted");
    asked.onupgradeneeded = () => asked.result.createObjectStore("here");
    const its = await settled(asked), into = its.transaction("here", "readwrite");
    wanted.forEach((one, at) => into.objectStore("here").put({ deep: new Map([["it", bytesOf(one)]]) }, at));
    await new Promise((done) => { into.oncomplete = done; });
    its.close();
  }
  const pieces: Uint8Array[] = [], files = new Map<string, number>();
  const takes = (one: unknown): void => {
    if (typeof one === "string") pieces.push(new TextEncoder().encode(one));
    else if (one instanceof ArrayBuffer) pieces.push(new Uint8Array(one));
    else if (ArrayBuffer.isView(one)) pieces.push(new Uint8Array(one.buffer, one.byteOffset, one.byteLength));
    else if (one instanceof Blob) throw new Error("LeafPeek keeps no Blob, and this search looks into none");
    else if (one instanceof Map) for (const [key, value] of one) [key, value].forEach(takes);
    else if (one && typeof one === "object") Object.values(one).forEach(takes);
  };
  const { storageBuckets } = navigator as unknown as { storageBuckets: { keys(): Promise<string[]>; open(name: string): Promise<{ indexedDB: IDBFactory }> } };
  const storages = [indexedDB, ...(await Promise.all((await storageBuckets.keys()).map((name) => storageBuckets.open(name)))).map((bucket) => bucket.indexedDB)];
  let databases = 0;
  for (const storage of storages) {
    for (const { name } of await storage.databases()) {
      const its = await settled(storage.open(name!));
      databases += 1;
      for (const store of its.objectStoreNames) {
        const from = its.transaction(store).objectStore(store);
        // In the order of the keys, so that the parts of a file follow each other
        for (const one of await settled(from.getAll())) {
          takes(one);
          if (one?.files instanceof Map) for (const [path, size] of one.files) files.set(path, size); // the list of what LeafPeek keeps (web/library/src/reader/store.ts)
        }
      }
      its.close();
    }
  }
  for (const name of await caches.keys()) {
    const cache = await caches.open(name);
    for (const asked of await cache.keys()) pieces.push(new Uint8Array(await (await cache.match(asked))!.arrayBuffer()));
  }
  takes({ ...localStorage });
  takes({ ...sessionStorage });
  const all = new Uint8Array(await new Blob(pieces as BlobPart[]).arrayBuffer());
  const holds = (one: Uint8Array) => {
    for (let at = all.indexOf(one[0]!); at >= 0; at = all.indexOf(one[0]!, at + 1)) if (one.every((byte, n) => all[at + n] === byte)) return true;
    return false;
  };
  return { databases, files: [...files].sort(([one], [other]) => (one < other ? -1 : 1)), bytes: all.length, found: wanted.map((one) => holds(bytesOf(one))) };
}, [wanted.map((one) => one.toString("base64")), plant] as const);

it.skipIf(skipped)("a report and captures are saved as the game was shared, an answer that comes late counts, the newest is discarded, and nothing of it stays in the browser or in the site's output", async () => {
  const { dev, data, context, page, overlay, written } = await begins("DEVELOPMENT");
  await expect.poll(() => pluginsOf(page), { timeout: LIMIT }).toContain("development");
  await page.evaluate(() => { location.hash = "#/plugin/development"; });
  await says(page, "Development: task 1 of 1");
  await says(page, "(Capture x3) A shop: 0 of 3");

  // The Market Analyzer keeps the shop that it sees in the picture, and the report comes only after that
  const filesOf = async () => (await keptOf(page, [])).files.map(([path]) => path);
  await expect.poll(filesOf, { timeout: LIMIT }).toContain("plugin-data/market_analyzer/scans.sqlite3");
  const before = await keptOf(page, []);
  await button(page, "Report").click();
  await button(page, "Unrecognized element").click();
  await button(page, "Item").click();
  await says(page, /^saved report-item-/);
  const [report, ...more] = readdirSync(join(data, "reports"));
  expect(more).toEqual([]);
  await says(page, new RegExp(`^saved ${report}: `));
  const folder = join(data, "reports", report!), png = isTheGame(folder);
  const readings = readFileSync(join(folder, "readings.json"), "utf8"), its = JSON.parse(readings);
  expect([its.about, its.pictures, its.pictures_from, its.picture, its.values.level.value]).toEqual(["item", "browser", "mac", { width: 2560, height: 1440 }, 41]);
  expect(events(data)).toMatchObject([{ event: "report", status: "saved", name: report }]);

  // The answer to the first capture is held on its way back until the panel has given up, and the second capture's until the first has been counted
  const held = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
  let captures = 0;
  await context.route("**/development-results", async (route) => {
    const sent = route.request().postDataBuffer();
    if (!sent?.includes('"kind": "capture"')) return route.continue();
    const mine = held[captures++]; // before the site answers, so that the two cannot change places
    const answer = await route.fetch();
    await mine?.promise;
    return route.fulfill({ response: answer });
  });
  await button(page, "Capture").click();
  await says(page, /^No answer from LeafPeek about the capture for shops after 30 seconds/, GIVES_UP);
  await says(page, "(Capture x3) A shop: 0 of 3");
  await button(page, "Capture").click();
  held[0]!.resolve();
  await says(page, "(Capture x3) A shop: 1 of 3");
  held[1]!.resolve();
  await says(page, "(Capture x3) A shop: 2 of 3");
  expect(captures).toBe(2);
  for (const name of ["shops-1", "shops-2"]) isTheGame(join(data, "tasks", "shops", name));

  await button(page, "Discard Last").click();
  await says(page, /^Discard shops-2 /);
  await button(page, "Yes, Discard").click();
  await says(page, "(Capture x3) A shop: 1 of 3");
  expect([readdirSync(join(data, "tasks", "shops")).sort(), readdirSync(join(data, "tasks", "shops", "discarded"))]).toEqual([[".last", "discarded", "shops-1"], ["shops-2"]]);
  expect(events(data).map(({ event, status, name }) => [event, status, name])).toEqual([["report", "saved", report], ["result", "saved", "shops-1"], ["result", "saved", "shops-2"], ["discard", "discarded", "shops-2"]]);

  // The browser keeps the same files as before, and they are no larger by any part of a picture
  const after = await keptOf(page, []), size = (kept: typeof after) => kept.files.reduce((sum, [path, bytes]) => sum + (path.includes("log") ? 0 : bytes), 0);
  expect(after.files.map(([path]) => path)).toEqual(before.files.map(([path]) => path));
  expect(size(after) - size(before)).toBeLessThan(png.length / 20);

  // Over the game it is the same panel
  await sharesBeside(page, dev, overlay);
  await overlay.until((heard) => heard.some(({ type, view }) => type === "view" && JSON.stringify(view).includes("(Capture x3) A shop: 1 of 3")));

  // What must not stay anywhere: a row of the picture, plain in both orders and as the saved file has it packed, the readings, and the run's secret
  const { data: pixels, width, height } = pixelsOf(png), row = [...Array(200).keys()].map((x) => 4 * (width * (height / 2) + width / 2 + x));
  const secret = await (await fetch(`${dev.home}/reader/${latestIn(made, true)}/development-results`, { headers: { "sec-fetch-site": "same-origin" } })).text();
  expect(secret).toMatch(/^[0-9a-f]{64}$/);
  const secrets = [Buffer.from(row.flatMap((at) => [pixels[at]!, pixels[at + 1]!, pixels[at + 2]!])), Buffer.from(row.flatMap((at) => [pixels[at + 2]!, pixels[at + 1]!, pixels[at]!])), Buffer.from(row.flatMap((at) => [...pixels.subarray(at, at + 4)])),
    png.subarray(png.length >> 1, (png.length >> 1) + 200), Buffer.from(readings.slice(readings.indexOf('"values"'), readings.indexOf('"values"') + 200)), Buffer.from(secret)];
  const kept = await keptOf(page, secrets);
  expect(kept.databases).toBeGreaterThan(0);
  expect(kept.bytes).toBeGreaterThan(10_000);
  expect(kept.found).toEqual(secrets.map(() => false));
  expect((await keptOf(page, secrets, true)).found).toEqual(secrets.map(() => true)); // so the search does find them
  const names = namesIn(its.values);
  expect(names.length).toBeGreaterThan(0);
  for (const [what, said] of [[dev.program.output, "outcome=saved"], [written.join("\n"), "LeafPeek"]] as const) {
    expect(what).toContain(said); // so it is the whole of it
    expect(secrets.map((one) => Buffer.from(what).includes(one))).toEqual(secrets.map(() => false));
    expect(names.filter((name) => what.includes(name))).toEqual([]);
  }
}, 240_000);

it.skipIf(skipped)("with --plain there is no such panel", async () => {
  const { dev, data, page, overlay } = await begins("--plain");
  await expect.poll(() => pluginsOf(page), { timeout: LIMIT }).toContain("market_analyzer");
  expect(await pluginsOf(page)).not.toContain("development");
  await sharesBeside(page, dev, overlay);
  const views = () => overlay.heard.filter(({ type }) => type === "view").map(({ view }) => JSON.stringify(view));
  await overlay.until(() => views().some((view) => view.includes("market_analyzer")));
  expect(views().filter((view) => view.includes("development"))).toEqual([]);
  expect(existsSync(data)).toBe(false);
}, 120_000);
