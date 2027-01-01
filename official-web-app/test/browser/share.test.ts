// Sharing the game in a real browser, on a build, with LeafPeek's real reader: from the press to every page, and all that can go wrong on the way.
// A canvas stands in for the game's window (canvas.ts), so nothing of a screen is taken. The texts stand here as the player reads them.
import { cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { DatabaseSync } from "node:sqlite";
import { gunzipSync } from "node:zlib";
import type { Browser, BrowserContext, Locator, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, inject, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { makeBreakingReader, makeHangingReader, makeRealReader, whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";
import { Silent } from "../silent.ts";
import { set, standIn } from "./canvas.ts";
import { hearsNews, startChromium, startChromiumIn } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const SIGN_IN = "https://play.example/sign-in";
/** For whatever waits for the reader. */
const LIMIT = 20_000;

const NO_PICTURE_LEAVES = "Your browser reads the game itself, on this computer. No picture of the game is sent to the site, unless you add one to a problem report.";
const WHAT_IS_KEPT = "The site gets nothing of what is read, unless you report a problem or join a party. Settings, shop visits and sessions are kept in this browser, for this account. A private window forgets them when it is closed.";
const CANNOT_SEE = "LeafPeek cannot see the game. Choose the game's own window, not a tab or the whole screen. It must not be minimised, and your character must be in the game.";
const NORMAL_SIZE = "The game draws its interface at normal size. From a browser, LeafPeek then reads only the status bar: no map, inventory, shops or descriptions. "
  + "For double size, choose UI Size \"Ideal\" and a game window of 2560 × 1440. On a Mac's Retina screen the size is double already.";
const NO_WINDOW = "No window was shared. Press the button to choose one.";
const MAC_REFUSES = "Did no list of windows open? Then macOS does not let this browser record the screen. "
  + "Allow it in System Settings, under Privacy & Security, Screen & System Audio Recording, and open the browser again.";
const LEVEL = "Level 41 · HP 1,381 of 1,381";
const DOUBLE = "Double size: everything can be read";
const ELSEWHERE = "LeafPeek runs in another tab of this browser.";
const ELSEWHERE_NOW = "LeafPeek runs in another tab of this browser now.";
const NOWHERE = "LeafPeek stopped here to go on in another tab of this browser, but it does not run there now.";
const ASKED = "Another tab of this browser has asked for LeafPeek, so it has stopped here.";
const NOT_SAVED = /^LeafPeek could not save what is new: /;
const NO_ANSWER = "The other tab does not answer. It may not be able to save; look there first. Close it, and LeafPeek goes on here by itself.";
const THE_CHECK = "What LeafPeek sees in this window";
const ENDED = "Sharing has ended. The last values stay.";
const LOOK_UP = "Look up prices without the game";
/** The library's own sentence after a break (web/library/src/reader/broke.ts). */
const RESTARTED = "LeafPeek had a fault and has started again by itself: what it noted in the last seconds can be missing, and a session that was running has to be resumed.";
const PLUGINS = ["Debugger", "Market Analyzer", "Party Quester", "Progression Tracker"];

/** The reader's files in the order in which they are loaded. */
const LOADS = ["worker.js", "leafpeek.wasm", "own-debugger.js", "own-party_quester.js", "own-progression_tracker.js"], ITSELF = "leafpeek.wasm", LOADING = "LeafPeek is loading.";

const skipped = whySkipped();
let folder: string;
let version: string;
let database: Database;
let silent: Silent;
let server: Server;
let front: Front;
let frontPort: number;
let browser: Browser;
let context: BrowserContext;
/** Each rule of the pages' policy that a page of the test broke. */
let broken: string[];

beforeAll(async () => {
  if (skipped) return;
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  mkdirSync(join(folder, "empty"));
  version = makeRealReader(join(folder, "reader"), inject("reader"));
  database = await serverDatabase();
  silent = await Silent.before(database.address);
  server = await Server.start(silent.address, { LEAFPEEK_READER_VERSION: version, SUPABASE_SECRET_KEY: DEVELOPMENT_KEY! }); // with the key, an account can be deleted
  front = new Front(Number(new URL(server.address).port), server.discord);
  frontPort = await front.open();
  browser = await startChromium(NAMES, frontPort, front.key);
}, 90_000);
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await silent?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  if (folder) rmSync(folder, { recursive: true, force: true });
});

/** What every page of this context has: the canvas, a limit, and an ear for broken rules. */
async function prepare(context: BrowserContext, options?: Parameters<typeof standIn>[1]): Promise<void> {
  context.setDefaultTimeout(LIMIT);
  await context.exposeFunction("noteBroken", (rule: string) => { broken.push(rule); });
  await context.addInitScript(() => addEventListener("securitypolicyviolation", ({ effectiveDirective, blockedURI }) =>
    void (window as unknown as { noteBroken: (rule: string) => void }).noteBroken(`${effectiveDirective} ${blockedURI}`)));
  await standIn(context, options);
}

beforeEach(async (test) => {
  test.skip(skipped !== null, skipped ?? "");
  server.discord.player = newPlayer();
  front.reader = join(folder, "reader");
  broken = [];
  context = await browser.newContext();
});
afterEach(async () => {
  await context?.close();
  expect(broken ?? []).toEqual([]);
});

/** Waits for this, and says what the page shows if it does not come. */
async function there(page: Page, what: Locator, state: "visible" | "hidden" = "visible"): Promise<void> {
  await what.waitFor({ state }).catch(async (error: Error) => {
    const shown = await page.locator("body").innerText({ timeout: 1000 }).catch(() => "nothing that can be read");
    throw new Error(`${error.message}\n${page.url()} shows:\n${shown}`);
  });
}
const text = (page: Page, sentence: string | RegExp) => page.getByText(sentence, { exact: true });
const says = (page: Page, sentence: string | RegExp) => there(page, text(page, sentence));
const saysNoMore = (page: Page, sentence: string | RegExp) => there(page, text(page, sentence), "hidden");
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
const press = async (page: Page, name: string) => { await there(page, button(page, name)); await button(page, name).click(); };
const sideBar = (page: Page) => page.getByRole("navigation", { name: "LeafPeek", exact: true });
const sideBarSays = (page: Page, sentence: string | RegExp) => there(page, sideBar(page).getByText(sentence, { exact: true }));
const heading = (page: Page, name: string) => there(page, page.getByRole("heading", { level: 1, name, exact: true }));
const canPress = (page: Page, name: string, can: boolean) => expect.poll(() => button(page, name).isEnabled(), { timeout: LIMIT, message: `whether ${name} can be pressed` }).toBe(can);
/** Goes to a page as a link to it does, also where there is no link before Start. */
const goTo = (page: Page, hash: string) => page.evaluate((to) => { location.hash = to; }, hash);
const running = (page: Page) => page.evaluate(() => window.stand.running());
const calls = (page: Page) => page.evaluate(() => window.stand.calls);
const askedReader = () => front.asked.map(({ what }) => what).filter((what) => what.includes("/reader/"));
/** What the reader needs before it reads. */
const TO_READ = ["leafpeek.wasm", "own-debugger.js", "own-party_quester.js", "own-progression_tracker.js", "worker.js"];
/** The frame's page, for each plugin that is shut in and starts. The reader asks for it first to see whether it is there, and then the frame loads it. */
const ITS_FRAME = ["plugin-frame.html", "plugin-frame.html"];
/** What it loads when the first plugin that is shut in starts, which none does during the check. */
const TO_SHUT_IN = [...ITS_FRAME, "plugin-guard.js", "plugin-kit.js", "table-items.json", "table-pictures.json", "table-shared-icons.json"];
/** All these files of the reader were asked for, and nothing besides. */
function askedFor(...files: string[]): void {
  expect(askedReader().map((what) => what.split("/").at(-1)!).sort()).toEqual(files.sort());
}

async function signIn(page: Page): Promise<void> {
  await page.goto(HOME);
  await button(page, "Sign in with Discord").click();
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await heading(page, "Overview");
}

/** A page on which a player has just signed in. */
async function signedIn(options?: Parameters<typeof standIn>[1]): Promise<Page> {
  await prepare(context, options);
  const page = await context.newPage();
  await signIn(page);
  return page;
}

/** Shares the game and waits until it was seen. */
async function toTheCheck(page: Page): Promise<void> {
  await press(page, "Share the game");
  await says(page, THE_CHECK);
  await canPress(page, "Start", true);
}

async function toReading(page: Page): Promise<void> {
  await toTheCheck(page);
  await press(page, "Start");
  await sideBarSays(page, /^Reading/);
}

/** Which plugins the reader says are running, whatever the page draws. */
const pluginsRun = (page: Page) => page.evaluate(() => window.stand.view!.plugins.map(({ on }) => on));
/** They start one after another, a moment after Start. The Debugger, the first, is off until the player turns it on. */
const pluginsStarted = (page: Page) => expect.poll(() => pluginsRun(page), { timeout: LIMIT, message: "whether each plugin runs that is on at first" }).toEqual([false, true, true, true]);

/** A setting of the Market Analyzer, which every LeafPeek has. */
const daysOf = (page: Page) => page.getByLabel("Lookback days");
async function setDays(page: Page, days: string): Promise<void> {
  await goTo(page, "#/settings/market_analyzer");
  await daysOf(page).fill(days);
  await daysOf(page).press("Enter");
  await says(page, "Saved");
}
async function hasDays(page: Page, days: string): Promise<void> {
  await goTo(page, "#/settings/market_analyzer");
  await expect.poll(() => daysOf(page).inputValue(), { timeout: LIMIT }).toBe(days);
}

/** The Overview's card with the values of the status bar shows the level. */
async function showsTheLevel(page: Page): Promise<void> {
  const card = page.getByRole("region", { name: "Status bar", exact: true });
  await there(page, card.getByText("1,381 / 1,381"));
  await there(page, card.getByText("41", { exact: true }));
}

async function signOut(page: Page): Promise<void> {
  await goTo(page, "#/profile");
  await press(page, "Sign out");
  await page.waitForURL(SIGN_IN);
}

/** What version 0.3, whose reader was in Python, left behind after some minutes in a browser, as tests/browser/python.json.gz has it: the Debugger on, 14 days, two shop visits and a session that has ended. */
const { format, runs: [{ steps }] } = JSON.parse(gunzipSync(readFileSync(new URL("../../../tests/browser/python.json.gz", import.meta.url))).toString()) as
  { format: number; runs: [{ steps: { files: Record<string, { bytes: string }> }[] }] };
const files03 = new Map(Object.entries(steps.at(-1)!.files).filter(([path]) => !path.startsWith("logs/")).map(([path, { bytes }]) => [path, Buffer.from(bytes, "base64")])); // logs were never kept

/** The files that are kept for the one player of this browser, out of its first copy, once these have taken the place of all in both copies, if any are given. The reader's worker must have ended. */
async function keptFiles(page: Page, instead?: Map<string, Buffer>): Promise<Map<string, Buffer>> {
  const files = await page.evaluate(async ([format, instead]) => {
    const settled = <T>(asked: IDBRequest<T>) => new Promise<T>((done, fail) => { asked.onsuccess = () => done(asked.result); asked.onerror = () => fail(asked.error); });
    const { storageBuckets } = navigator as unknown as { storageBuckets: { open(name: string): Promise<{ indexedDB: IDBFactory }> } };
    const bucket = await storageBuckets.open("leafpeek-second"), name = (await indexedDB.databases()).map(({ name }) => name!).find((name) => name.startsWith("leafpeek:"))!;
    for (const browsers of instead ? [indexedDB, bucket.indexedDB] : []) {
      const database = await settled(browsers.open(name)), change = database.transaction("files", "readwrite"), store = change.objectStore("files");
      const over = new Promise((done, fail) => { change.oncomplete = done; change.onabort = () => fail(change.error); });
      const { count } = await settled(store.get("/list"));
      store.clear();
      for (const [path, bytes] of instead!) store.put(new Uint8Array(bytes), path);
      store.put({ format, savedAt: Date.now(), count, files: new Map(instead!.map(([path, bytes]) => [path, bytes.length])) }, "/list");
      await over;
      database.close();
    }
    const database = await settled(indexedDB.open(name)), store = database.transaction("files").objectStore("files");
    const [paths, contents] = await Promise.all([settled(store.getAllKeys()), settled(store.getAll())]);
    database.close();
    const found = new Map<string, number[]>(); // a file above 64 KB lies in parts, whose keys are its path and their number, and come in their order
    for (const [at, key] of paths.entries()) {
      const path = String(Array.isArray(key) ? key[0] : key);
      if (path !== "/list") found.set(path, [...found.get(path) ?? [], ...contents[at] as Uint8Array]);
    }
    return [...found];
  }, [format, instead ? [...instead].map(([path, bytes]) => [path, [...bytes]] as const) : null] as const);
  return new Map(files.map(([path, bytes]) => [path, Buffer.from(bytes)]));
}
/** The rows of each table of the Market Analyzer's records, once SQLite has found the file whole. */
function recordsIn(files: Map<string, Buffer>): Record<string, unknown[]> {
  const file = join(folder, "records.sqlite3");
  writeFileSync(file, files.get("plugin-data/market_analyzer/scans.sqlite3")!);
  const database = new DatabaseSync(file, { readOnly: true });
  try {
    expect(database.prepare("pragma integrity_check").all()).toEqual([{ integrity_check: "ok" }]);
    const names = database.prepare("select name from sqlite_master where type = 'table' order by name").all().map(({ name }) => String(name));
    return Object.fromEntries(names.map((name) => [name, database.prepare(`select * from "${name}" order by rowid`).all().map((row) => ({ ...row }))]));
  } finally {
    database.close();
    rmSync(file);
  }
}

/** What version 0.4.0 had kept (tests/from_0_4_0/README.md): some shop visits, and a session that has not ended. */
const TOP04 = fileURLToPath(new URL("../../../tests/from_0_4_0/folder/", import.meta.url));
const files04 = new Map(readdirSync(TOP04, { recursive: true, withFileTypes: true }).filter((one) => one.isFile()).map((one) => join(one.parentPath, one.name)).map((file) => [relative(TOP04, file).replaceAll("\\", "/"), readFileSync(file)]));

const FAILS = /^LeafPeek cannot save: .+ What is new is lost when this page closes\. Free some space on the disk\.$/;
/** Leaves the site no room, and gives what ends that. Before the first share: the browser asks how much room there is only once in 30 seconds, as long as there was enough. */
async function noRoom(page: Page): Promise<() => Promise<unknown>> {
  const devtools = await context.newCDPSession(page);
  await devtools.send("Storage.overrideQuotaForOrigin", { origin: HOME, quotaSize: 1000 });
  return () => devtools.send("Storage.overrideQuotaForOrigin", { origin: HOME });
}

it("a player shares the game, sees that it is read, starts, and uses every page, and the site learns nothing of it", async () => {
  const page = await signedIn();
  const elsewhere: string[] = [];
  page.on("request", (request) => { if (!/^(https:\/\/play\.example\/|data:|blob:)/.test(request.url())) elsewhere.push(request.url()); });
  page.on("websocket", (socket) => elsewhere.push(socket.url()));
  front.asked.length = 0;
  await page.reload(); // so that what follows is the whole of a visit
  await sideBarSays(page, "No game is shared");
  await says(page, NO_PICTURE_LEAVES);
  await says(page, WHAT_IS_KEPT);
  expect(askedReader()).toEqual([]); // whoever only looks loads nothing

  await toTheCheck(page);
  await sideBarSays(page, "Checking the window");
  for (const line of [LEVEL, "Kerning City", DOUBLE]) await says(page, line);
  // No plugin runs before Start, and no page draws one.
  expect(await pluginsRun(page)).toEqual([false, false, false, false]);
  for (const [hash, name] of [["#/plugin/debugger", "Plugins"], ["#/settings", "Settings"], ["#/", "Overview"]] as const) {
    await goTo(page, hash);
    await heading(page, name);
    await says(page, THE_CHECK);
    for (const title of PLUGINS) expect(await page.getByText(title).count(), `${title} at ${hash}`).toBe(0);
  }

  await press(page, "Start");
  await sideBarSays(page, /^Reading/);
  await showsTheLevel(page);
  await pluginsStarted(page);
  for (const title of PLUGINS) {
    await sideBar(page).getByRole("link", { name: new RegExp(`^${title}`) }).click();
    await heading(page, title);
    await there(page, button(page, "Stop sharing"));
  }
  await goTo(page, "#/plugin/debugger");
  await page.getByRole("switch", { name: "Run", exact: true }).click();
  await expect.poll(() => pluginsRun(page), { timeout: LIMIT }).toEqual([true, true, true, true]);
  await there(page, page.getByRole("main").getByText("Moon Rock").first()); // from the shop in the picture
  await setDays(page, "14");
  await goTo(page, "#/profile");
  await heading(page, "Profile");
  await there(page, button(page, "Stop sharing"));
  await goTo(page, "#/settings/market_analyzer");
  await expect.poll(() => daysOf(page).inputValue()).toBe("14");

  expect(elsewhere).toEqual([]);
  const allowed = new RegExp(`^(GET /(\\?.*)?|GET /favicon\\.ico|GET /_next/static/\\S+|GET /reader/${version.replaceAll(".", "\\.")}/\\S+|POST /news|POST /session/renew|POST /party)$`);
  expect(front.asked.map(({ what }) => what).filter((what) => !allowed.test(what))).toEqual([]);
  // At Start the page asks once whether the player is in a party. That names the account that the cookie names too, and nothing that was read.
  expect(front.asked.filter(({ body }) => body !== "").map(({ what, body }) => [what, body])).toEqual([["POST /party", expect.stringMatching(/^account=[0-9a-f-]{36}$/)]]);
  askedFor(...TO_READ, ...TO_SHUT_IN, ...ITS_FRAME, ...ITS_FRAME); // Party Quester and the Progression Tracker, and the Debugger once it was turned on
}, 120_000);

it("where no game is seen Start stays off and the page says what to do, and another window is checked from the beginning", async () => {
  const page = await signedIn({ shows: "plain" });
  await press(page, "Share the game");
  await says(page, THE_CHECK);
  await canPress(page, "Start", false);
  await says(page, CANNOT_SEE);
  await canPress(page, "Start", false);
  await says(page, "Not seen. The minimap may be closed; LeafPeek works without it.");

  // The chooser is closed: the window that is shared stays.
  await set(page, { chooser: "closed" });
  await press(page, "Choose another window");
  await says(page, NO_WINDOW);
  await says(page, THE_CHECK);
  expect(await running(page)).toBe(1);

  await set(page, { chooser: "canvas", shows: "double" });
  await press(page, "Choose another window");
  await says(page, LEVEL);
  await canPress(page, "Start", true);
  await saysNoMore(page, CANNOT_SEE);
  await saysNoMore(page, NO_WINDOW);
  expect(await running(page)).toBe(1); // the one before has ended
  expect(await calls(page)).toEqual([1, 2, 3].map(() => ({ inPress: true, readers: 1 })));

  // While the chooser is open Start is off, since the window chosen there would be read without a check.
  await set(page, { chooser: "waits" });
  await press(page, "Choose another window");
  await canPress(page, "Start", false);
  await page.evaluate(() => window.stand.choose("closed"));
  await canPress(page, "Start", true);

  // A picture that was not read does not count as seen, though the values of the one before still stand there.
  await set(page, { problem: "it is too large" });
  await says(page, "The newest picture could not be read: it is too large.");
  await canPress(page, "Start", false);
  await set(page, { problem: null });
  await canPress(page, "Start", true);

  await set(page, { shows: "plain" });
  await canPress(page, "Start", false);
  await says(page, CANNOT_SEE);
}, 120_000);

it("the chooser opens within the press however slowly the reader loads, which goes on when the chooser is closed", async () => {
  const page = await signedIn();
  /** Holds back the files whose names hold this, until the test lets them go. */
  const held = LOADS.map((name) => ({ name, ...Promise.withResolvers<void>() }));
  front.holds = (what) => held.find(({ name }) => what.includes("/reader/") && what.includes(name))?.promise;
  try {
    await set(page, { chooser: "waits" });
    await press(page, "Share the game");
    // The reader is made first, so that it loads while the player chooses.
    expect(await calls(page)).toEqual([{ inPress: true, readers: 1 }]);
    await canPress(page, "Share the game", false);
    await page.evaluate(() => window.stand.choose("closed"));
    await says(page, NO_WINDOW);
    await sideBarSays(page, "No game is shared");
    await set(page, { chooser: "canvas" });
    await press(page, "Share the game");
    expect(await calls(page)).toEqual([1, 2].map(() => ({ inPress: true, readers: 1 }))); // the same reader
    await sideBarSays(page, "LeafPeek is loading");
    for (const place of LOADS.keys()) {
      await says(page, LOADING);
      held[place]!.resolve();
    }
    await says(page, LEVEL);
    await canPress(page, "Start", true);
  } finally {
    for (const { resolve } of held) resolve();
    front.holds = () => undefined;
  }
}, 120_000);

describe("two tabs", () => {
  /** Another tab of the same browser, with the same player. */
  async function anotherTab(): Promise<Page> {
    const page = await context.newPage();
    await page.goto(HOME);
    await heading(page, "Overview");
    return page;
  }
  const readers = (page: Page) => page.evaluate(() => window.stand.readers.length);

  it("the second says that LeafPeek runs in the first, and can share as soon as that one is loaded again, closed or without its reader", async () => {
    const first = await signedIn();
    const second = await anotherTab(); // open already when the first one begins
    await there(second, button(second, "Share the game"));
    await toReading(first);
    await says(second, ELSEWHERE);
    expect(await button(second, "Share the game").count()).toBe(0);
    const third = await anotherTab(); // opened while it runs
    await says(third, ELSEWHERE);
    expect(await button(third, "Share the game").count()).toBe(0);
    await third.close();

    // A share that has ended lets nothing go: that reader still holds what it read.
    await press(first, "Stop sharing");
    await says(first, ENDED);
    await says(second, ELSEWHERE);
    await press(first, "Share again");
    await sideBarSays(first, /^Reading/);
    await says(second, ELSEWHERE);
    expect(await readers(second)).toBe(0);

    await first.reload();
    await there(second, button(second, "Share the game"));
    await saysNoMore(second, ELSEWHERE);
    await toReading(first);
    await says(second, ELSEWHERE);
    await first.evaluate(() => window.stand.failReader("a made-up reason"));
    await there(second, button(second, "Share the game"));

    await toReading(second);
    await says(first, ELSEWHERE);
    await there(first, button(first, "Save the log")); // of the reader that failed there
    await second.close();
    await there(first, button(first, "Share the game"));
  }, 120_000);

  it("that share in the same moment: one reads, and the other gives its window back and says why", async () => {
    const tabs = [await signedIn(), await anotherTab()];
    const loaded = tabs.map((page) => {
      const files: string[] = [];
      page.on("request", (request) => { if (request.url().includes("/reader/")) files.push(request.url().split("/").at(-1)!); });
      return files;
    });
    await Promise.all(tabs.map((page) => there(page, button(page, "Share the game"))));
    await Promise.all(tabs.map((page) => page.evaluate(() => [...document.querySelectorAll("button")].find(({ textContent }) => textContent === "Share the game")?.click()))); // gone when the other was quicker still
    const loser = await Promise.any(tabs.map(async (page) => { await says(page, ELSEWHERE); return page; }));
    const winner = tabs.find((page) => page !== loser)!;
    await canPress(winner, "Start", true);
    expect([await running(winner), await running(loser)]).toEqual([1, 0]);
    expect(await loser.evaluate(() => window.stand.view)).toBeNull(); // no host was made there
    // Nor was anything more loaded there. Of two downloads of one large file at once the browser can break one off, and that can be the winner's.
    expect(loaded[tabs.indexOf(loser)]!.filter((file) => file !== "worker.js")).toEqual([]);
    expect(loaded[tabs.indexOf(winner)]).toContain(ITSELF);
    await winner.close();
    await toTheCheck(loser);
  }, 120_000);

  const useItHere = (page: Page) => press(page, "Use it here");

  it("`Use it here` brings LeafPeek over with a setting changed a moment before, ends the share there, and back again", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    await toReading(first);
    await pluginsStarted(first);
    await says(second, ELSEWHERE);
    await setDays(first, "14");
    await useItHere(second);
    await canPress(second, "Start", true);
    expect(await calls(second)).toEqual([{ inPress: true, readers: 1 }]);
    await says(first, ELSEWHERE_NOW);
    await there(first, button(first, "Use it here"));
    expect([await running(first), await running(second)]).toEqual([0, 1]);
    await press(second, "Start");
    await hasDays(second, "14");

    await setDays(second, "21");
    await useItHere(first);
    await canPress(first, "Start", true);
    await says(second, ELSEWHERE_NOW);
    await press(first, "Start");
    await hasDays(first, "21");
    expect([await running(first), await running(second)]).toEqual([1, 0]);
    await first.close();
    await there(second, button(second, "Share the game"));
  }, 180_000);

  it("a chooser that is closed after `Use it here` leaves the other tab reading", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    await toReading(first);
    await set(second, { chooser: "waits" });
    await useItHere(second);
    await second.waitForFunction(() => window.stand.loading === "leafpeek"); // its reader runs, and is all but loaded
    await sideBarSays(first, /^Reading/);
    await second.evaluate(() => window.stand.choose("closed"));
    await says(second, NO_WINDOW);
    await says(second, ELSEWHERE);
    await canPress(second, "Use it here", true);
    await showsTheLevel(first);
    await sideBarSays(first, /^Reading/);
    expect(await running(first)).toBe(1);
    // Its reader is gone, so it does not take the data later by itself.
    await first.close();
    await there(second, button(second, "Share the game"));
    expect(await second.evaluate(() => navigator.locks.query().then(({ held, pending }) => [...held!, ...pending!].filter(({ mode }) => mode === "exclusive").length))).toBe(0);
  }, 120_000);

  it("two tabs that press `Use it here` at once: one has it in the end, and the other has the button again", async () => {
    const first = await signedIn();
    const two = [await anotherTab(), await anotherTab()];
    await toReading(first);
    await setDays(first, "14");
    await Promise.all(two.map((page) => there(page, button(page, "Use it here"))));
    await Promise.all(two.map((page) => page.evaluate(() => [...document.querySelectorAll("button")].find(({ textContent }) => textContent === "Use it here")!.click())));
    const count = async (name: string) => (await Promise.all(two.map((page) => page.getByRole("button", { name, exact: true, disabled: false }).count()))).reduce((all, one) => all + one, 0);
    await expect.poll(async () => [await count("Start"), await count("Use it here")], { timeout: 2 * LIMIT }).toEqual([1, 1]);
    await says(first, ELSEWHERE_NOW);
    expect((await Promise.all([first, ...two].map(running))).sort()).toEqual([0, 0, 1]);
    const winner = await button(two[0]!, "Start").count() === 1 ? two[0]! : two[1]!;
    await press(winner, "Start");
    await hasDays(winner, "14");
  }, 180_000);

  it("a tab that hangs is not ended: the player is told to close it, and then LeafPeek goes on without a press", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    mkdirSync(join(folder, "hangs", version), { recursive: true });
    writeFileSync(join(folder, "hangs", version, "worker.js"), `onmessage = ({ data }) => { if (data.keep) navigator.locks.request("leafpeek:" + data.keep, () => { new BroadcastChannel("leafpeek:" + data.keep).postMessage("mine"); setTimeout(() => { for (;;); }); return new Promise(() => {}); }); };`);
    front.reader = join(folder, "hangs");
    await press(first, "Share the game");
    await says(second, ELSEWHERE);
    front.reader = join(folder, "reader");
    await useItHere(second);
    await says(second, "The other tab saves what it has read. Then LeafPeek goes on here.");
    const asked = Date.now();
    await says(second, NO_ANSWER);
    expect(Date.now() - asked).toBeGreaterThan(8000); // it says so after 10 seconds, of which some can have gone by before the look
    await sideBarSays(second, "The other tab does not answer");
    expect(await running(second)).toBe(1); // the window waits
    await first.close();
    await canPress(second, "Start", true);
    await says(second, LEVEL);
    expect((await calls(second)).length).toBe(1);
  }, 120_000);

  it("a tab that cannot save keeps its data and says why, both tabs tell the player, and nothing is lost once there is room", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    const room = await noRoom(first);
    await toReading(first);
    await says(first, FAILS);
    await setDays(first, "14");
    await goTo(first, "#/");
    await useItHere(second);
    await says(first, /^LeafPeek could not save what is new: /);
    await says(first, ASKED);
    await showsTheLevel(first); // the last values stay
    await says(second, NO_ANSWER);
    await press(first, "Try again");
    await says(first, /^LeafPeek could not save what is new: /);
    expect(await second.evaluate(() => window.stand.view)).toBeNull(); // it still has not begun
    await room();
    await press(first, "Try again");
    await says(first, ELSEWHERE_NOW);
    await canPress(second, "Start", true);
    await press(second, "Start");
    await hasDays(second, "14");
  }, 180_000);

  /** From now on this page notes when its reader was asked for the data, and how often it saved, also as `window.heard`. */
  const listenTo = (page: Page) => page.evaluateHandle(() => {
    const [asked, saved] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
    const heard = { asked: asked.promise, saved: saved.promise, saves: 0, savesWhenAsked: 0 };
    Object.assign(window, { heard });
    let last: number | null | undefined;
    window.stand.readers.at(-1)!.addEventListener("message", ({ data }) => {
      if (data.type === "keeping") {
        if (last !== undefined && data.savedAt !== last) { heard.saves += 1; saved.resolve(); }
        last = data.savedAt;
      } else if (data.type === "leaving") {
        heard.savesWhenAsked = heard.saves;
        asked.resolve();
      }
    });
    return heard;
  });
  /** Presses "Use it here" and waits until that tab's reader is loaded. It asks at once when a window is chosen, which `asksNow` does. */
  async function readyToAsk(page: Page): Promise<void> {
    await set(page, { chooser: "waits" });
    await useItHere(page);
    await page.waitForFunction(() => window.stand.loading === "leafpeek");
    await expect.poll(() => page.workers()[0]!.evaluate((file) => performance.getEntriesByType("resource").some(({ name }) => name.endsWith(file)), `/${ITSELF}`), { timeout: LIMIT }).toBe(true);
  }
  const asksNow = (page: Page) => page.evaluate(() => window.stand.choose("canvas"));
  /** Changes the setting to 14 days, and right after a save to 21. The next save is due only a second later, so the other tab must ask before that: when it has asked, there must be no more
   * saves than `saves`. One more means that this computer was too slow for the test. */
  async function changeWithoutASave(page: Page) {
    const heard = await listenTo(page);
    await setDays(page, "14");
    await heard.evaluate(({ saved }) => saved);
    const saves = await heard.evaluate(({ saves }) => saves);
    await daysOf(page).fill("21");
    await daysOf(page).press("Enter");
    await expect.poll(() => page.evaluate(() => JSON.stringify(window.stand.view)), { timeout: LIMIT, interval: 10 }).toMatch(/"lookback_days":\s*21\b/);
    return { heard, saves };
  }
  /** How many readers of this browser hold a player's data, or stand in line for them. */
  const locks = (page: Page) => page.evaluate(() => navigator.locks.query().then(({ held, pending }) => [...held!, ...pending!].filter(({ mode }) => mode === "exclusive").length));

  it("a tab that is closed right after it asked: the other one saves and lets go, says that LeafPeek runs nowhere, and goes on after a press", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    await toReading(first);
    await pluginsStarted(first);
    await setDays(first, "14");
    const heard = await listenTo(first);
    await useItHere(second);
    await heard.evaluate(({ asked }) => asked);
    await second.close();
    await says(first, NOWHERE);
    expect([await running(first), await locks(first)]).toEqual([0, 0]);
    await toReading(first);
    await hasDays(first, "14");
    expect(await text(first, NOWHERE).count()).toBe(0);
  }, 180_000);

  it("a tab that is closed while the other one cannot save: that one keeps its data, what it says stays true, and it lets go once there is room", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    const room = await noRoom(first);
    await toReading(first);
    await says(first, FAILS);
    await setDays(first, "14");
    await useItHere(second);
    await says(first, NOT_SAVED);
    await second.close();
    await says(first, ASKED);
    await there(first, button(first, "End it here without saving"));
    await room();
    await press(first, "Try again");
    await says(first, NOWHERE);
    await toReading(first);
    await hasDays(first, "14");
  }, 180_000);

  it.each([["before the page has heard of it", true], ["right after the page has heard of it", false]] as const)(
    "a player who signs out in the moment in which another tab asks, %s: one last save is for both, and nothing is lost", async (_, before) => {
      const first = await signedIn();
      const second = await anotherTab();
      const questions: string[] = [];
      for (const page of [first, second]) page.on("dialog", (dialog) => { questions.push(dialog.type()); void dialog.accept(); });
      await toReading(first);
      await pluginsStarted(first);
      let [finished, savesWhenAsked] = [0, 0];
      await first.exposeFunction("noteFinished", () => { finished += 1; });
      await first.exposeFunction("noteAsked", (saves: number) => { savesWhenAsked = saves; });
      await readyToAsk(second);
      await first.evaluate((before) => {
        // A listener that captures is called before the page's own, and one that is added now after it.
        const { noteFinished, noteAsked } = window as unknown as { noteFinished: () => void; noteAsked: (saves: number) => void };
        window.stand.readers.at(-1)!.addEventListener("message", ({ data }) => {
          if (data.type === "finished") noteFinished();
          if (data.type !== "leaving") return;
          noteAsked((window as unknown as { heard: { saves: number } }).heard.saves);
          [...document.querySelectorAll("button")].find(({ textContent }) => textContent === "Sign out")!.click();
        }, { capture: before });
      }, before);
      const { saves } = await changeWithoutASave(first);
      await goTo(first, "#/profile");
      await there(first, button(first, "Sign out"));
      await asksNow(second);
      await first.waitForURL(SIGN_IN);
      await second.waitForURL(SIGN_IN);
      expect({ finished, savesWhenAsked, questions }).toEqual({ finished: 1, savesWhenAsked: saves, questions: [] });
      await second.close();
      await signIn(first);
      await toReading(first);
      await hasDays(first, "21");
    }, 180_000);

  it("a tab that cannot save lets go without that when the player says so, and the other one goes on with what was saved before", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    const room = await noRoom(first);
    await toReading(first);
    await says(first, FAILS);
    await setDays(first, "14");
    await useItHere(second);
    await says(first, NOT_SAVED);
    expect(await second.evaluate(() => window.stand.view)).toBeNull(); // it still waits
    await room();
    await press(first, "End it here without saving");
    await says(first, ELSEWHERE_NOW);
    await canPress(second, "Start", true);
    await press(second, "Start");
    await hasDays(second, "7"); // nothing was ever saved
  }, 180_000);

  it("a change that is made less than a second after a save, and so is not saved yet, goes over to the other tab", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    await toReading(first);
    await pluginsStarted(first);
    await readyToAsk(second);
    const { heard, saves } = await changeWithoutASave(first);
    await asksNow(second);
    await heard.evaluate(({ asked }) => asked);
    expect(await heard.evaluate(({ savesWhenAsked }) => savesWhenAsked)).toBe(saves);
    await canPress(second, "Start", true);
    await press(second, "Start");
    await hasDays(second, "21");
  }, 180_000);

  it("a tab that cannot save still shows the last values, so after a sleep it is covered until the news say that nobody else has signed in", async () => {
    const first = await signedIn();
    const second = await anotherTab();
    await noRoom(first);
    await toReading(first);
    await says(first, FAILS);
    await goTo(first, "#/");
    await useItHere(second);
    await says(first, NOT_SAVED);
    await showsTheLevel(first);

    const turn = (state: string) => first.evaluate((state) => {
      Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, state);
    await first.clock.install();
    await turn("hidden");
    await first.clock.setSystemTime(Date.now() + 8 * 60 * 60 * 1000); // no timer of the page runs, as when the computer slept
    const [asked, over] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
    front.holds = (what) => {
      if (what !== "POST /news") return undefined;
      asked.resolve();
      return over.promise;
    };
    const level = first.getByRole("region", { name: "Status bar", exact: true }).getByText("1,381 / 1,381");
    try {
      expect(await level.isVisible()).toBe(true);
      await turn("visible");
      expect(await level.isVisible()).toBe(false);
      await asked.promise;
      expect([await level.isVisible(), await text(first, ASKED).isVisible()]).toEqual([false, false]);
      over.resolve();
      await there(first, level);
      await says(first, NOT_SAVED);
    } finally {
      over.resolve();
      front.holds = () => undefined;
    }
  }, 180_000);
});

describe("looking up prices without the game", () => {
  /** A player who comes back to what version 0.4.0 had kept. */
  async function comesBack(): Promise<Page> {
    const page = await signedIn();
    await toTheCheck(page);
    await signOut(page); // their place in this browser is there now
    await keptFiles(page, files04);
    await signIn(page);
    await there(page, button(page, LOOK_UP));
    return page;
  }
  async function looks(page: Page): Promise<void> {
    await press(page, LOOK_UP);
    await heading(page, "Market Analyzer");
    await sideBarSays(page, "No game is shared");
  }
  const search = (page: Page) => page.getByLabel("Search an item, for example Meat", { exact: true });
  /** The item that was searched, opened in full above all others. Its figures are those of the last days, so none is asked for: the records are from one day. */
  const found = (page: Page) => page.locator("section", { has: page.getByRole("heading", { level: 3, name: "Garnet" }) }).getByText("Etc", { exact: true }).first();
  async function searches(page: Page): Promise<void> {
    expect(await found(page).count()).toBe(0);
    await search(page).fill("Garnet");
    await search(page).press("Enter");
    await there(page, found(page));
  }

  it("opens what was kept with one press and no window, and the game can be shared from there, with nothing of another plugin changed", async () => {
    const page = await comesBack();
    front.asked.length = 0;
    await goTo(page, "#/plugin/market_analyzer");
    await page.reload(); // so that what follows is the whole of a visit
    await sideBarSays(page, "No game is shared");
    await there(page, button(page, LOOK_UP));
    expect(askedReader()).toEqual([]);
    await goTo(page, "#/");
    await heading(page, "Overview");

    await looks(page);
    expect([await calls(page), await pluginsRun(page)]).toEqual([[], [false, true, false, false]]);
    expect(await sideBar(page).getByRole("link", { name: /Debugger|Party Quester|Progression Tracker/ }).count()).toBe(0);
    await there(page, sideBar(page).getByRole("link", { name: /^Market Analyzer/ }));
    await says(page, "8 shop visits, 36 listings");
    await there(page, page.getByRole("main").getByText("1.90M").first()); // a price among the newest listings
    await searches(page);
    for (const [hash, name, sentence] of [["#/plugin/progression_tracker", "Progression Tracker", "You see the Progression Tracker here while a game is shared."],
      ["#/settings", "Settings", "Here you change LeafPeek's settings and your plugins', while a game is shared."]] as const) {
      await goTo(page, hash);
      await heading(page, name);
      await says(page, sentence);
    }
    // No plugin's frame. What this browser still has from the visit before it does not ask for
    const files = askedReader().map((what) => what.split("/").at(-1)!);
    expect(files).toContain("worker.js");
    expect(files.filter((file) => !TO_READ.includes(file))).toEqual([]);
    const allowed = new RegExp(`^(GET /(\\?.*)?|GET /favicon\\.ico|GET /_next/static/\\S+|GET /reader/${version.replaceAll(".", "\\.")}/\\S+|POST /news)$`); // and so not `/party`
    expect(front.asked.map(({ what }) => what).filter((what) => !allowed.test(what))).toEqual([]);

    await goTo(page, "#/plugin/market_analyzer");
    await there(page, found(page));
    await set(page, { chooser: "closed" });
    await press(page, "Share the game");
    await says(page, NO_WINDOW);
    await there(page, found(page)); // the page that looks stays as it was
    expect(await search(page).inputValue()).toBe("Garnet");
    await set(page, { chooser: "canvas" });
    await toTheCheck(page);
    expect((await calls(page)).map(({ inPress }) => inPress)).toEqual([true, true]);
    for (const line of [LEVEL, "Kerning City", DOUBLE]) await says(page, line);
    expect(await pluginsRun(page)).toEqual([false, false, false, false]);
    for (const title of [...PLUGINS, "Garnet"]) expect(await page.getByText(title).count(), title).toBe(0);
    expect(await page.getByText(/another tab|other tab/).count()).toBe(0);

    await signOut(page);
    const after = await keptFiles(page);
    const ofOthers = (files: Map<string, Buffer>) => Object.fromEntries([...files].filter(([path]) => path.startsWith("plugin-data/") && !path.startsWith("plugin-data/market_analyzer/")).map(([path, bytes]) => [path, bytes.toString("base64")]).sort());
    expect(Object.keys(ofOthers(files04)).join()).toContain("plugin-data/progression_tracker/");
    expect(ofOthers(after)).toEqual(ofOthers(files04)); // the same files, and each to the last byte
    const [before, now] = [recordsIn(files04), recordsIn(after)];
    expect([now.visits, now.listings]).toEqual([before.visits, before.listings]);

    // And with Start the session is there as it was left, and the shop in the picture comes to the records.
    await signIn(page);
    await looks(page);
    await toReading(page);
    await expect.poll(() => pluginsRun(page), { timeout: LIMIT }).toEqual([true, true, true, true]); // the Debugger was on at version 0.4.0 too
    await goTo(page, "#/plugin/progression_tracker");
    await there(page, button(page, "Resume"));
    await goTo(page, "#/plugin/market_analyzer");
    await says(page, /^9 shop visits, /);
  }, 180_000);

  it("a second tab has no button to look, `Use it here` brings LeafPeek over, and the first says so and can look again later", async () => {
    const first = await comesBack();
    await looks(first);
    const second = await context.newPage();
    await second.goto(HOME);
    await says(second, ELSEWHERE);
    expect([await button(second, LOOK_UP).count(), await button(second, "Share the game").count()]).toEqual([0, 0]);
    await press(second, "Use it here");
    await canPress(second, "Start", true);
    await says(first, ELSEWHERE_NOW);
    await there(first, button(first, "Use it here"));
    expect(await button(first, LOOK_UP).count()).toBe(0);
    await second.close();
    await looks(first);
    await searches(first);
  }, 120_000);

  const runs = (page: Page) => page.getByRole("switch", { name: "Run", exact: true });
  const isOn = (page: Page, is: boolean) => expect.poll(() => runs(page).getAttribute("aria-checked"), { timeout: LIMIT }).toBe(String(is));
  /** The player has turned the plugin off where there is no room to save that, and then shares the game. Gives what makes room again. */
  async function sharesUnsaved(page: Page): Promise<() => Promise<unknown>> {
    const room = await noRoom(page);
    await looks(page);
    await runs(page).click();
    await isOn(page, false);
    await says(page, FAILS);
    await press(page, "Share the game");
    await says(page, NOT_SAVED);
    expect([await running(page), await text(page, THE_CHECK).count()]).toEqual([1, 0]); // the window waits
    return room;
  }

  it("a change that cannot be saved stays when the game is shared, also when that share ends, until a second try works", async () => {
    const page = await signedIn(), room = await sharesUnsaved(page);
    await press(page, "Try again");
    await says(page, NOT_SAVED);
    await page.evaluate(() => window.stand.endShare());
    await expect.poll(() => running(page), { timeout: LIMIT }).toBe(0);
    await says(page, NOT_SAVED);
    await there(page, button(page, "Go on without saving"));
    await room();
    await press(page, "Try again");
    await says(page, "Sharing has ended. Share the game again.");
    await there(page, button(page, LOOK_UP));
    await toReading(page);
    await goTo(page, "#/plugin/market_analyzer");
    await isOn(page, false);
  }, 120_000);

  it("the player can go on without a change that cannot be saved, and then the check begins", async () => {
    const page = await signedIn();
    await sharesUnsaved(page);
    await press(page, "Go on without saving");
    await canPress(page, "Start", true);
    expect(await running(page)).toBe(1);
    await press(page, "Start");
    await goTo(page, "#/plugin/market_analyzer");
    await isOn(page, true); // as it was saved last, or never
  }, 120_000);
});

it("a game at normal size is told in the check and after Start, and so is a picture that was not read", async () => {
  const page = await signedIn({ shows: "normal" });
  await toTheCheck(page);
  await says(page, LEVEL);
  await says(page, "Normal size");
  await says(page, NORMAL_SIZE);
  await press(page, "Start");
  await sideBarSays(page, /^Reading/);
  await showsTheLevel(page);
  await says(page, NORMAL_SIZE);

  await set(page, { problem: "it is too large" });
  await says(page, "The newest picture could not be read: it is too large.");
  await set(page, { problem: null, shows: "double" });
  await saysNoMore(page, "The newest picture could not be read: it is too large.");
  await saysNoMore(page, NORMAL_SIZE);
}, 120_000);

it("a second visit in the same browser loads no file of the reader again but worker.js, about which it asks", async () => {
  const kept = await startChromiumIn(join(folder, "profile"), NAMES, frontPort, front.key);
  try {
    await prepare(kept);
    const page = kept.pages()[0] ?? await kept.newPage();
    await signIn(page);
    front.asked.length = 0;
    await toTheCheck(page);
    askedFor(...TO_READ);
    await page.reload();
    front.asked.length = 0;
    await toTheCheck(page);
    expect(askedReader()).toEqual([`GET /reader/${version}/worker.js`]);
  } finally {
    await kept.close();
  }
}, 120_000);

it.each(["getDisplayMedia", "MediaStreamTrackProcessor"] as const)("a browser without %s is told which one can, and loads nothing", async (without) => {
  front.asked.length = 0;
  const page = await signedIn({ without });
  await says(page, "LeafPeek reads the game in Chrome or Edge on a computer.");
  expect(await button(page, "Share the game").count()).toBe(0);
  expect(askedReader()).toEqual([]);
}, 90_000);

it("a site without the reader says so", async () => {
  await using without = await Server.start(silent.address);
  const { port } = front;
  const page = await signedIn();
  front.port = Number(new URL(without.address).port);
  try {
    await page.reload();
    await says(page, "This site was set up without LeafPeek's reader, so no game can be shared here.");
    expect(await button(page, "Share the game").count()).toBe(0);
  } finally {
    front.port = port;
  }
  // On a computer that several people use this matters without a reader too.
  await goTo(page, "#/profile");
  await says(page, "What LeafPeek keeps for you stays in this browser.");
}, 90_000);

it.each([["MacIntel", 1], ["Win32", 0]] as const)("on %s the page says what to do when no window was chosen, and what else the chooser says", async (platform, macs) => {
  const page = await signedIn({ platform });
  await set(page, { chooser: "closed" });
  await press(page, "Share the game");
  await says(page, NO_WINDOW);
  expect(await text(page, MAC_REFUSES).count()).toBe(macs);
  await set(page, { chooser: "broken" });
  await press(page, "Share the game");
  await says(page, "The browser could not share the window: Could not start video source.");
  expect(await text(page, NO_WINDOW).count()).toBe(0);
}, 90_000);

it("a reader that cannot be loaded is told with what to do, and the next press makes another", async () => {
  const page = await signedIn();
  front.reader = join(folder, "empty");
  await press(page, "Share the game");
  await says(page, /^LeafPeek could not be loaded: .+ Reload the page and try again\.$/);
  await expect.poll(() => running(page)).toBe(0);
  front.reader = join(folder, "reader");
  await toTheCheck(page);
  expect(await calls(page)).toEqual([{ inPress: true, readers: 1 }, { inPress: true, readers: 2 }]);
}, 90_000);

it("a reader whose program breaks off while it is loaded is told too, and does not load for ever", async () => {
  const page = await signedIn();
  front.cuts = (what) => what.includes("/reader/") && what.includes(ITSELF);
  try {
    await press(page, "Share the game");
    await says(page, /^LeafPeek could not be loaded: .+ Reload the page and try again\.$/);
    await expect.poll(() => running(page)).toBe(0);
  } finally {
    front.cuts = () => false;
  }
  await toTheCheck(page);
}, 90_000);

describe("a tab from before an update, whose reader's files the site no longer has", () => {
  const SESSION = "kept from before; click Resume to go on", VISIT = "1 shop visit, 2 listings";
  const recorded = async (page: Page) => { await goTo(page, "#/plugin/market_analyzer"); await says(page, VISIT); };
  /** Signs out, which saves first. */
  async function leave(page: Page): Promise<void> {
    await goTo(page, "#/profile");
    await press(page, "Sign out");
    await page.waitForURL(SIGN_IN);
  }
  /** What the site has after the update: of this version nothing, or all but one file, as when the update comes while the reader is loaded. */
  function onlyWithout(gone: string): string {
    if (gone === "everything") return join(folder, "empty");
    const left = mkdtempSync(join(folder, "left-"));
    cpSync(join(folder, "reader"), left, { recursive: true });
    rmSync(join(left, version, gone));
    return left;
  }
  /** The browser forgets what it had of the site's files, so none of them comes from there. */
  const forgetFiles = async (page: Page) => { await (await context.newCDPSession(page)).send("Network.clearBrowserCache"); };

  it("asks for a reload when it has yet to load the reader, and nothing that was kept is lost", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    await goTo(page, "#/plugin/progression_tracker");
    await press(page, "Start session");
    await there(page, button(page, "Pause"));
    await recorded(page);
    await leave(page);
    await signIn(page);
    for (const gone of ["everything", ...LOADS]) {
      await page.goto("about:blank");
      await page.goto(HOME);
      front.reader = onlyWithout(gone);
      await forgetFiles(page);
      await press(page, "Share the game");
      await says(page, /^LeafPeek could not be loaded: .+ Reload the page and try again\.$/);
      await expect.poll(() => running(page)).toBe(0);
    }
    front.reader = join(folder, "reader");
    await page.reload();
    await toReading(page);
    await hasDays(page, "14");
    await goTo(page, "#/plugin/progression_tracker");
    await says(page, SESSION);
    await goTo(page, "#/plugin/market_analyzer");
    await says(page, /^[12] shop visits?, /);
  }, 180_000);

  it("goes on reading and saving when it has loaded the reader, and asks again only for the frame of a plugin that starts later, of which it says that it could not be loaded", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    front.reader = join(folder, "empty");
    await forgetFiles(page);
    front.asked.length = 0;
    await setDays(page, "14");
    await goTo(page, "#/settings/debugger");
    await page.getByRole("switch", { name: "Run", exact: true }).click();
    // The reader asks the site for the frame each time, and not the browser (web/library/src/reader/plugins/files.ts)
    await goTo(page, "#/plugin/debugger");
    await says(page, /Debugger could not be loaded: .+ LeafPeek tries it again\. If that does not help, load the page anew\.$/);
    await recorded(page);
    await press(page, "Stop sharing");
    await says(page, ENDED);
    await press(page, "Share again");
    await sideBarSays(page, /^Reading/);
    expect(new Set(askedReader().map((what) => what.split("/").at(-1)))).toEqual(new Set(["plugin-frame.html"]));
    await leave(page);
    front.reader = join(folder, "reader");
    await signIn(page);
    await toReading(page);
    await hasDays(page, "14");
    await goTo(page, "#/plugin/market_analyzer");
    await says(page, /^[12] shop visits?, /);
  }, 180_000);
});

it("a reader that stops later is told with its reason, its log can be saved, and the next one is checked anew", async () => {
  const page = await signedIn();
  await toReading(page);
  await page.evaluate(() => window.stand.failReader("out of memory"));
  await says(page, "LeafPeek's reader has stopped: out of memory. What it had saved is kept. Press a button to start it again.");
  await sideBarSays(page, "No game is shared");
  await expect.poll(() => running(page)).toBe(0);
  await there(page, button(page, "Save the log"));
  await toTheCheck(page);
  expect((await calls(page)).map(({ readers }) => readers)).toEqual([1, 2]);
}, 120_000);

it.each(["the button", "the browser"])("a share that %s ends leads back to the first card before Start, and after it keeps the values, and sharing again needs no check", async (by) => {
  const page = await signedIn();
  const end = () => (by === "the button" ? press(page, "Stop sharing") : page.evaluate(() => window.stand.endShare()));
  await toTheCheck(page);
  await end();
  await says(page, "Sharing has ended. Share the game again.");
  await sideBarSays(page, "No game is shared");
  expect(await running(page)).toBe(0);

  await toReading(page);
  const pace = page.locator(".lp-version + .lp-pace"); // the pictures read each second, under the version
  await expect.poll(() => pace.allInnerTexts(), { timeout: LIMIT }).toEqual([expect.stringMatching(/^(<1|\d+) FPS$/)]);
  await end();
  await says(page, ENDED);
  await sideBarSays(page, "Sharing has ended");
  await expect.poll(() => pace.count()).toBe(0);
  await showsTheLevel(page);
  await there(page, page.getByText(/last known/).first());
  await there(page, button(page, "Save the log"));
  expect(await running(page)).toBe(0);

  // The chooser is closed: the values stay, and so does the button.
  await set(page, { chooser: "closed" });
  await press(page, "Share again");
  await says(page, NO_WINDOW);
  await set(page, { chooser: "canvas", shows: "plain" });
  await press(page, "Share again");
  await sideBarSays(page, /^Reading/);
  await saysNoMore(page, ENDED);
  expect(await text(page, THE_CHECK).count()).toBe(0);
  await says(page, CANNOT_SEE); // on a wrong window the strip says so
  await set(page, { shows: "double" });
  await saysNoMore(page, CANNOT_SEE);
  expect((await calls(page)).every(({ inPress, readers }) => inPress && readers === 1)).toBe(true); // one reader all along
}, 120_000);

it("a slow computer is told what it misses for as long as it is slow, and is sent to no other program", async () => {
  const page = await signedIn();
  await toReading(page);
  const [FEWER, TOO_SLOW] = ["This computer reads fewer pictures, so some gain messages can be missed.", "This computer is too slow to read the game in the browser."];
  await set(page, { slow: "fewer" });
  await says(page, FEWER);
  await set(page, { slow: "too slow" });
  await says(page, TOO_SLOW);
  expect(await page.getByText(/installed on the computer/).count()).toBe(0);
  await set(page, { slow: null });
  await saysNoMore(page, TOO_SLOW);
  expect(await running(page)).toBe(1);
});

describe("a plugin that never returns", () => {
  const SILENT = /^LeafPeek has not answered for \d+ seconds\. A plugin may be stuck\.$/;
  /** The seconds that the page may take to say so: 20, and what the start of the plugins and a slow computer add. */
  const TOLD = 40_000;

  it("is told, and LeafPeek is started without plugins; that one is turned off, and the others start", async () => {
    makeHangingReader(join(folder, "hangs"), join(folder, "reader"), version);
    front.reader = join(folder, "hangs");
    const page = await signedIn();
    await toReading(page);
    await text(page, SILENT).waitFor({ timeout: TOLD });
    await says(page, "What was read in the last seconds is lost.");
    await there(page, button(page, "Start the reader again"));
    expect(await running(page)).toBe(1); // nothing was ended

    await press(page, "Start it without plugins");
    await saysNoMore(page, SILENT);
    await says(page, THE_CHECK);
    await canPress(page, "Start", true);
    await press(page, "Start");
    await says(page, "LeafPeek runs without plugins. Turn the one that hung off in Settings, then start the others.");
    await goTo(page, "#/");
    await showsTheLevel(page);
    expect(await pluginsRun(page)).toEqual([false, false, false, false]);

    await goTo(page, "#/settings/debugger");
    const run = page.getByRole("switch", { name: "Run", exact: true });
    await expect.poll(() => run.getAttribute("aria-checked"), { timeout: LIMIT }).toBe("true");
    await run.click();
    await expect.poll(() => run.getAttribute("aria-checked"), { timeout: LIMIT }).toBe("false");
    await press(page, "Start the plugins");
    await expect.poll(() => page.evaluate(() => window.stand.view!.plugins.map(({ name, on }) => `${name} ${on}`)), { timeout: LIMIT })
      .toEqual(["debugger false", "market_analyzer true", "party_quester true", "progression_tracker true"]);
    await saysNoMore(page, /^LeafPeek runs without plugins/);
  }, 180_000);
});

describe("what LeafPeek keeps in this browser", () => {
  /** The types of the questions that the browser asked. Each is answered so that the page is left. */
  function questions(page: Page): string[] {
    const asked: string[] = [];
    page.on("dialog", (dialog) => { asked.push(dialog.type()); void dialog.accept(); });
    return asked;
  }
  /** Changes both copies of the one part that is there, as the page's own scripts could, and gives both lists. The reader's worker must have ended. */
  const inTheDatabase = async (page: Page, how: "newer" | "a file less" | "nothing") => [await inOneCopy(page, how, false), await inOneCopy(page, how, true)].join();
  /** Of the two copies the first is damaged, and the second is whole, three saves older and from two hours and a quarter before. */
  const onlyAnOlderOne = async (page: Page) => { await inOneCopy(page, "three saves older", true); await inOneCopy(page, "a file less", false); };
  const inOneCopy = (page: Page, how: "newer" | "a file less" | "three saves older" | "nothing", second: boolean) => page.evaluate(async ([how, second]) => {
    const { storageBuckets } = navigator as unknown as { storageBuckets: { open(name: string): Promise<{ indexedDB: IDBFactory }> } };
    const bucket = second ? await storageBuckets.open("leafpeek-second") : null, browsers = bucket?.indexedDB ?? indexedDB;
    const name = (await browsers.databases()).map(({ name }) => name!).find((name) => name.startsWith("leafpeek:"))!;
    const settled = <T>(asked: IDBRequest<T>) => new Promise<T>((done, fail) => { asked.onsuccess = () => done(asked.result); asked.onerror = () => fail(asked.error); });
    const database = await settled(browsers.open(name));
    const change = database.transaction("files", "readwrite"), files = change.objectStore("files");
    const over = new Promise((done) => { change.oncomplete = done; });
    const list = await settled(files.get("/list"));
    if (how === "newer") files.put({ ...list, format: list.format + 1 }, "/list");
    if (how === "a file less") files.delete("settings/plugins/market_analyzer.yaml");
    if (how === "three saves older") files.put({ ...list, count: list.count - 3, savedAt: list.savedAt - 135 * 60_000 }, "/list");
    await over;
    // A reader that kept nothing must have changed nothing.
    const held = JSON.stringify({ ...list, files: [...list.files] });
    database.close();
    return held;
  }, [how, second] as const);
  /** `all`: as when the browser deletes a site's data by itself; the mark in localStorage stays then. `damaged`: as when it deletes only the files that a kill has damaged. `old page`: as the button of the
   * version did that was online from 2026-12-23 and knew one copy only. */
  const deleteTheDatabase = (page: Page, how: "all" | "damaged" | "old page" = "all") => page.evaluate(async (how) => {
    const { storageBuckets } = navigator as unknown as { storageBuckets: { delete(name: string): Promise<void> } };
    const name = (await indexedDB.databases()).map(({ name }) => name!).find((name) => name.startsWith("leafpeek:"))!;
    const gone = how === "old page" ? [name] : (await indexedDB.databases()).map(({ name }) => name!);
    for (const name of gone) await new Promise((done) => { indexedDB.deleteDatabase(name).onsuccess = done; });
    if (how === "all") await storageBuckets.delete("leafpeek-second");
    if (how === "old page") localStorage.removeItem(name.replace("leafpeek:", "leafpeek-kept-"));
  }, how);

  it("a setting changed just before signing out is there for the same account, and not for another one in between", async () => {
    const page = await signedIn();
    const asked = questions(page);
    const first = server.discord.player;
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    await goTo(page, "#/profile");
    await says(page, "Reading the game ends too. What LeafPeek keeps for you stays in this browser.");
    await signOut(page);

    server.discord.player = newPlayer();
    await signIn(page);
    await toReading(page);
    await hasDays(page, "7");
    await setDays(page, "21");
    await signOut(page);

    server.discord.player = first;
    await signIn(page);
    await toReading(page);
    await hasDays(page, "14");
    expect(await page.evaluate(async () => (await indexedDB.databases()).filter(({ name }) => name!.startsWith("leafpeek:")).length)).toBe(2);
    expect(asked).toEqual([]);
  }, 180_000);

  /** Until the setting is saved, which is due a second after its change at most. */
  const isKept = (page: Page, days: string) => expect.poll(() => page.evaluate(async () => {
    const name = (await indexedDB.databases()).map(({ name }) => name!).find((name) => name.startsWith("leafpeek:"))!;
    const settled = <T>(asked: IDBRequest<T>) => new Promise<T>((done, fail) => { asked.onsuccess = () => done(asked.result); asked.onerror = () => fail(asked.error); });
    const database = await settled(indexedDB.open(name));
    const bytes = await settled(database.transaction("files").objectStore("files").get("settings/plugins/market_analyzer.yaml"));
    database.close();
    return new TextDecoder().decode(bytes);
  }), { timeout: LIMIT }).toContain(`lookback_days: ${days}`);
  it("without room the page says that LeafPeek cannot save, until there is room again; then a reload asks nothing and loses nothing", async () => {
    const page = await signedIn();
    const asked = questions(page);
    const room = await noRoom(page);
    await toReading(page);
    await says(page, FAILS);
    await setDays(page, "14");
    await room();
    await saysNoMore(page, FAILS); // it tries again by itself
    await isKept(page, "14");
    await page.reload();
    await toReading(page);
    await hasDays(page, "14");
    expect(asked).toEqual([]);
  }, 180_000);

  it("without room the browser asks before a reload, and signing out goes on only once all is saved or the player says so", async () => {
    const page = await signedIn();
    const asked = questions(page);
    const room = await noRoom(page);
    await toReading(page);
    await says(page, FAILS);
    await page.reload();
    expect(asked).toEqual(["beforeunload"]);

    await toReading(page);
    await setDays(page, "28");
    await goTo(page, "#/profile");
    await press(page, "Sign out");
    await says(page, /^LeafPeek could not save what is new: /);
    await press(page, "Try again");
    await says(page, /^LeafPeek could not save what is new: /);
    expect(page.url()).toContain("#/profile");
    await room();
    await press(page, "Try again");
    await page.waitForURL(SIGN_IN);
    expect(asked).toEqual(["beforeunload"]);
    await signIn(page);
    await toReading(page);
    await hasDays(page, "28");
  }, 240_000);

  it("a connection that the browser closes costs nothing, and data that the player clears are not written back", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    await isKept(page, "14");

    // The browser's own page for its databases closes the connections and deletes nothing, as the browser itself does after one failed write.
    const another = await page.evaluateHandle(async () => {
      const name = (await indexedDB.databases()).map(({ name }) => name!).find((name) => name.startsWith("leafpeek:"))!;
      const asked = indexedDB.open(name);
      await new Promise((done) => { asked.onsuccess = done; });
      return { closed: new Promise((done) => { asked.result.onclose = () => done(null); }) };
    });
    const inside = await context.newPage();
    await inside.goto("chrome://indexeddb-internals/");
    const closes = inside.getByText("Force close", { exact: true }); // one for each of the two copies
    await expect.poll(() => closes.count()).toBe(2);
    for (const close of await closes.all()) await close.click();
    await another.evaluate(({ closed }) => closed);
    await inside.close();
    await setDays(page, "21");
    await isKept(page, "21");
    const NOTHING = "LeafPeek keeps nothing in this browser now: the browser has deleted what was kept, or lost it.";
    expect(await text(page, NOTHING).count()).toBe(0);

    const devtools = await context.newCDPSession(page);
    await devtools.send("Storage.clearDataForOrigin", { origin: HOME, storageTypes: "indexeddb" });
    await says(page, NOTHING); // though nothing changed since
    await setDays(page, "28");
    await signOut(page);
    expect(await page.evaluate(async () => (await indexedDB.databases()).length)).toBe(0);
  }, 180_000);

  it("data of a newer LeafPeek, damaged ones and deleted ones are told, and nothing changes before a press", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    const anew = async (how: () => Promise<unknown>) => { await signOut(page); await how(); await signIn(page); };

    // Of the two copies one is gone, as after a crash in the middle of a save. Nothing is lost, and nobody is asked.
    await anew(() => deleteTheDatabase(page, "damaged"));
    await toReading(page);
    await hasDays(page, "14");

    await anew(() => inTheDatabase(page, "a file less"));
    const lost = /^LeafPeek cannot read 1 of the \d+ files that it keeps here: settings\/plugins\/market_analyzer\.yaml\.$/;
    await press(page, "Share the game");
    await says(page, lost);
    const before = await inTheDatabase(page, "nothing");
    await press(page, "Try again");
    await saysNoMore(page, lost);
    await says(page, lost); // it looked once more, with another reader
    expect(await page.evaluate(() => window.stand.readers.length)).toBe(2);
    expect(await inTheDatabase(page, "nothing")).toBe(before);
    await press(page, "Go on without them");
    await says(page, THE_CHECK);
    await canPress(page, "Start", true);
    await press(page, "Start");
    await hasDays(page, "7");
    await setDays(page, "14");

    // The newest copy is damaged and the other one is older: the player is told of it, and chooses.
    const older = /^There is an older copy, and LeafPeek can read every file in it\. It is from \d{4}-\d\d-\d\d \d\d:\d\d, 2 hours older than the newest one \(\d{4}-\d\d-\d\d \d\d:\d\d\)\.$/;
    const asks = async () => {
      for (const sentence of [lost, "It holds the Market Analyzer's settings.", older, "Nothing changes until you choose.", "LeafPeek looks at both copies once more. Nothing is lost by it.", /^Everything is as it was then: settings, records, /,
        /^What was in the files that cannot be read is lost for good, since the older copy is overwritten too\. /]) await says(page, sentence);
      for (const name of ["Try again", "Use the older copy", "Go on without them"]) await there(page, button(page, name));
    };
    await anew(() => onlyAnOlderOne(page));
    await press(page, "Share the game");
    await asks();
    const both = await inTheDatabase(page, "nothing");
    await press(page, "Try again");
    await saysNoMore(page, older);
    await asks();
    expect(await inTheDatabase(page, "nothing")).toBe(both);
    await press(page, "Use the older copy");
    await says(page, THE_CHECK);
    await canPress(page, "Start", true);
    await press(page, "Start");
    await hasDays(page, "14");

    await anew(() => onlyAnOlderOne(page)); // both copies were whole again: else the second one would not be what is asked about
    await press(page, "Share the game");
    await asks();
    await press(page, "Go on without them");
    await says(page, THE_CHECK);
    await canPress(page, "Start", true);
    await press(page, "Start");
    await hasDays(page, "7");
    await setDays(page, "14");

    let newer = "";
    await anew(async () => { await inTheDatabase(page, "newer"); newer = await inTheDatabase(page, "nothing"); });
    await press(page, "Share the game");
    await says(page, "What is kept here is from a newer LeafPeek. Reload this page.");
    await there(page, button(page, "Reload"));
    await press(page, "Go on, and keep nothing");
    await says(page, THE_CHECK);
    await canPress(page, "Start", true);
    await press(page, "Start");
    await says(page, /^LeafPeek keeps nothing in this browser now: /);
    await setDays(page, "21");
    await signOut(page);
    expect(await inTheDatabase(page, "nothing")).toBe(newer);

    await deleteTheDatabase(page);
    await signIn(page);
    await toTheCheck(page);
    const DELETED = "This browser has deleted what LeafPeek kept here. It begins with nothing.";
    await says(page, DELETED);
    await press(page, "OK");
    await saysNoMore(page, DELETED);
  }, 240_000);

  it("damaged data are asked about when the player looks up prices too, with no window, and what they chose holds for the share after it", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    const lost = /^LeafPeek cannot read 1 of the \d+ files that it keeps here: settings\/plugins\/market_analyzer\.yaml\.$/;
    for (const [answer, days] of [["Use the older copy", "14"], ["Go on without them", "7"]] as const) {
      await signOut(page);
      await onlyAnOlderOne(page);
      await signIn(page);
      await press(page, LOOK_UP);
      await says(page, lost);
      for (const name of ["Try again", "Use the older copy", "Go on without them"]) await there(page, button(page, name));
      expect(await button(page, "Share the game").count()).toBe(0);
      const both = await inTheDatabase(page, "nothing"), readers = await page.evaluate(() => window.stand.readers.length);
      await press(page, "Try again");
      await expect.poll(() => page.evaluate(() => window.stand.readers.length), { timeout: LIMIT }).toBe(readers + 1);
      await says(page, lost);
      expect(await inTheDatabase(page, "nothing")).toBe(both);
      expect(await calls(page)).toEqual([]);
      await press(page, answer);
      await heading(page, "Market Analyzer");
      await toTheCheck(page); // without a question
      await press(page, "Start");
      await hasDays(page, days);
    }
  }, 240_000);

  it("data that a page of the first version deleted, which knew one copy only, do not come back out of the second", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await setDays(page, "14");
    await isKept(page, "14");
    await signOut(page);
    await deleteTheDatabase(page, "old page");
    await signIn(page);
    await toReading(page);
    await hasDays(page, "7");
    expect(await text(page, /^This browser has deleted what LeafPeek kept here/).count()).toBe(0); // somebody did, and knows it

    // The same while this page's reader still loads. The mark was there when Share was pressed.
    await setDays(page, "14");
    await isKept(page, "14");
    await signOut(page);
    await signIn(page);
    const held = Promise.withResolvers<void>();
    front.holds = (what) => (what.includes("/reader/") && what.includes("worker.js") ? held.promise : undefined);
    try {
      await press(page, "Share the game");
      await says(page, LOADING);
      await deleteTheDatabase(page, "old page");
    } finally {
      front.holds = () => undefined;
      held.resolve();
    }
    await canPress(page, "Start", true);
    await press(page, "Start");
    await hasDays(page, "7");
  }, 180_000);

  it("a reader that gives no answer is asked about after 10 seconds, and only the player ends it", async () => {
    const page = await signedIn();
    // A reader that says it is ready, and then nothing any more.
    mkdirSync(join(folder, "silent", version), { recursive: true });
    writeFileSync(join(folder, "silent", version, "worker.js"),
      `postMessage({ type: "keeping", state: "on", why: null, lost: [], empty: false, heldBack: [], files: 1, bytes: 1, savedAt: 1 }); postMessage({ type: "ready" });`);
    front.reader = join(folder, "silent");
    await press(page, "Share the game");
    await says(page, THE_CHECK);
    await goTo(page, "#/profile");
    await page.clock.install();
    await press(page, "Sign out");
    await sideBarSays(page, "LeafPeek is saving");
    expect(await text(page, THE_CHECK).count()).toBe(0);
    // A second press waits for the same save. It must not leave the page past it.
    const left: string[] = [];
    page.on("request", (request) => { if (request.isNavigationRequest()) left.push(request.url()); });
    for (const name of ["Sign out", "Sign out everywhere", "Sign out"]) await press(page, name);
    await sideBarSays(page, "LeafPeek is saving");
    expect(left).toEqual([]);
    // Nor is it forgotten when the player goes to another page meanwhile, or when the page learns that this browser was signed out elsewhere.
    await goTo(page, "#/settings");
    await using accounts = signInDatabase();
    await accounts.ask("delete from auth.sessions s using auth.identities i where i.user_id = s.user_id and i.provider_id = $1", [server.discord.player.id]);
    const news = page.waitForResponse("**/news");
    await page.evaluate(() => dispatchEvent(new Event("online")));
    expect((await news).status()).toBe(401);
    await sideBarSays(page, "LeafPeek is saving");
    const STUCK = "LeafPeek has not finished saving. A plugin may be stuck.";
    expect(await text(page, STUCK).count()).toBe(0);
    await page.clock.runFor(10_100);
    await says(page, STUCK);
    expect(await button(page, "Try again").count()).toBe(0);
    await press(page, "Leave without saving");
    await page.waitForURL(`${SIGN_IN}?problem=already_signed_out`); // it says that other devices may still be signed in
    expect(left.filter((url) => url.includes("/sign-out")).map((url) => new URL(url).pathname)).toEqual(["/sign-out/everywhere"]);
  }, 90_000);
});

describe("a player who had version 0.3, whose reader was in Python", () => {
  it("finds the settings, the shop visits and the session that it kept, and goes on with them", async () => {
    const page = await signedIn();
    await toReading(page);
    await pluginsStarted(page);
    await signOut(page); // the player's place in this browser is there now
    expect([...(await keptFiles(page, files03)).keys()].sort()).toEqual([...files03.keys()].sort());

    await signIn(page);
    await toReading(page);
    await expect.poll(() => pluginsRun(page), { timeout: LIMIT }).toEqual([true, true, true, true]); // the Debugger stays on
    expect(await text(page, /^This browser has deleted what LeafPeek kept here/).count()).toBe(0);
    await hasDays(page, "14");
    await goTo(page, "#/plugin/market_analyzer");
    await says(page, "3 shop visits, 6 listings"); // the two of before, and the shop in the picture
    await signOut(page);
    const after = await keptFiles(page), [before, now] = [recordsIn(files03), recordsIn(after)];
    expect([before.visits!.length, now.visits!.length]).toEqual([2, 3]);
    for (const [table, rows] of Object.entries(before)) expect(now[table]!.slice(0, rows.length), table).toEqual(rows);
    for (const [path, bytes] of files03) if (!path.endsWith(".sqlite3")) expect(after.get(path)!.toString(), path).toBe(bytes.toString());
  }, 120_000);
});

it("a reader that breaks starts again by itself: the player reads what happened, keeps what was saved, and a report names the place and no more", async () => {
  makeBreakingReader(join(folder, "breaks"), join(folder, "reader"), version);
  front.reader = join(folder, "breaks");
  const page = await signedIn();
  await toReading(page);
  await pluginsStarted(page);
  await setDays(page, "14");
  await goTo(page, "#/");
  expect(await text(page, RESTARTED).count()).toBe(0);
  await page.evaluate(() => new BroadcastChannel("breaks").postMessage("picture"));
  await there(page, text(page, RESTARTED).first());
  await sideBarSays(page, /^Reading/); // the share goes on, with no press
  expect([await running(page), (await calls(page)).length]).toEqual([1, 1]);
  await pluginsStarted(page);
  await hasDays(page, "14");
  await page.getByRole("link", { name: "Report a problem or suggest something", exact: true }).click();
  const details = JSON.parse(await page.getByRole("region", { name: "What goes with it", exact: true }).innerText());
  expect(details.places).toEqual([expect.stringMatching(/^web\/src\/page_exports\.rs:\d+$/)]);
  expect(JSON.stringify(details)).not.toMatch(/quarmby7|borrow|LeafPeek broke|worker\.js/i);
}, 120_000);

it("a reader that breaks while it closes: the player reads that all before is saved, and goes on with one press", async () => {
  makeBreakingReader(join(folder, "breaks"), join(folder, "reader"), version);
  front.reader = join(folder, "breaks");
  const page = await signedIn();
  await toReading(page);
  await pluginsStarted(page);
  await setDays(page, "14");
  await page.evaluate(() => new BroadcastChannel("breaks").postMessage("close"));
  await goTo(page, "#/profile");
  await press(page, "Sign out");
  await says(page, "LeafPeek had a fault while it closed: what it noted in the last seconds can be missing. Everything before that is saved.");
  for (const other of ["Try again", "Leave without saving"]) expect(await button(page, other).count(), other).toBe(0);
  await press(page, "Go on");
  await page.waitForURL(SIGN_IN);
  front.reader = join(folder, "reader");
  await signIn(page);
  await toReading(page);
  await hasDays(page, "14");
}, 120_000);

describe("deleting while tabs read", () => {
  /** How many databases there are in both storages together, and how many marks. */
  const what = (page: Page) => page.evaluate(async () => {
    const { storageBuckets } = navigator as unknown as { storageBuckets: { open(name: string): Promise<{ indexedDB: IDBFactory }> } };
    const bucket = await storageBuckets.open("leafpeek-second");
    return [(await indexedDB.databases()).length + (await bucket.indexedDB.databases()).length, Object.keys(localStorage).length];
  });
  /** One tab that reads, another that waits for its turn, and the questions that both asked before they were left. */
  async function twoTabs(): Promise<{ reads: Page; waits: Page; asked: string[] }> {
    const reads = await signedIn(), waits = await context.newPage(), asked: string[] = [];
    for (const page of [reads, waits]) page.on("dialog", (dialog) => { asked.push(dialog.type()); void dialog.accept(); });
    await toReading(reads);
    await pluginsStarted(reads);
    await setDays(reads, "14");
    await waits.goto(HOME);
    await says(waits, ELSEWHERE);
    return { reads, waits, asked };
  }

  it.each([["the tab that reads", "reads"], ["the tab that waits", "waits"]] as const)("the account goes from %s, both tabs leave without a question, and nothing is written again", async (_, from) => {
    const { asked, ...tabs } = await twoTabs();
    const page = tabs[from], other = tabs[from === "reads" ? "waits" : "reads"];
    await goTo(page, "#/profile");
    await press(page, "Delete my account");
    await press(page, "Delete everything");
    await page.waitForURL(`${SIGN_IN}?problem=deleted`);
    await other.waitForURL(SIGN_IN);
    expect([await what(page), asked]).toEqual([[0, 0], []]);
  }, 180_000);

  it("the data go from the tab that reads, and the same player begins with nothing", async () => {
    const { reads, waits, asked } = await twoTabs();
    await goTo(reads, "#/profile");
    await press(reads, "Delete my data in this browser, and sign out");
    await press(reads, "Delete my data here");
    await reads.waitForURL(SIGN_IN);
    await waits.waitForURL(SIGN_IN);
    expect([await what(reads), asked]).toEqual([[0, 0], []]);
    await signIn(reads);
    await toReading(reads);
    await hasDays(reads, "7");
  }, 180_000);
});

it("a player who was signed out elsewhere is led away without a question, though a share runs", async () => {
  const page = await signedIn();
  const asked: string[] = [];
  page.on("dialog", (dialog) => { asked.push(dialog.type()); void dialog.accept(); });
  await toReading(page);
  await using accounts = signInDatabase();
  await accounts.ask("delete from auth.sessions s using auth.identities i where i.user_id = s.user_id and i.provider_id = $1", [server.discord.player.id]);
  await page.evaluate(() => dispatchEvent(new Event("online"))); // it asks for the news then
  await page.waitForURL(SIGN_IN);
  expect(asked).toEqual([]);
}, 120_000);

it("reading goes on when the site has a new version, and while server and database are away", async () => {
  const page = await signedIn();
  await toReading(page);
  await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
  const { port } = front;
  /** Has the page ask for the news now, and waits for an answer with this status. */
  const asks = (status: number) => Promise.all([page.waitForResponse((answer) => answer.url() === `${HOME}news` && answer.status() === status),
    page.evaluate(() => dispatchEvent(new Event("online")))]);
  const readsOn = async () => {
    await set(page, { shows: "plain" });
    await says(page, CANNOT_SEE);
    await set(page, { shows: "double" });
    await saysNoMore(page, CANNOT_SEE);
    await sideBarSays(page, /^Reading/);
  };
  try {
    {
      await using newer = await Server.start(silent.address, { LEAFPEEK_READER_VERSION: version, LEAFPEEK_VERSION: "another" });
      front.port = Number(new URL(newer.address).port);
      await asks(204);
      await says(page, "A new version of LeafPeek is ready. Reload when it suits you.");
      await readsOn();
    }
    // That server has stopped now, and so does the way to the database.
    await silent.stop();
    await asks(502);
    await readsOn();
    for (const [hash, name] of [["#/settings", "Settings"], ["#/settings/debugger", "Settings"], ["#/plugin/debugger", "Debugger"], ["#/plugin/market_analyzer", "Market Analyzer"],
      ["#/plugin/progression_tracker", "Progression Tracker"], ["#/profile", "Profile"], ["#/", "Overview"]] as const) {
      await goTo(page, hash);
      await heading(page, name);
      await there(page, button(page, "Stop sharing"));
    }
    await showsTheLevel(page);
    expect(await page.evaluate(() => document.documentElement.dataset.same)).toBe("yes");
  } finally {
    front.port = port;
    await silent.start();
  }
}, 120_000);

it("the saved log holds how long the start took and what the reader wrote, and is sent nowhere", async () => {
  const page = await signedIn();
  await toReading(page);
  await pluginsStarted(page);
  await says(page, "It can hold names from the game. It is saved on your computer and sent nowhere.");
  front.asked.length = 0;
  const [file] = await Promise.all([page.waitForEvent("download"), press(page, "Save the log")]);
  expect(file.suggestedFilename()).toMatch(/^leafpeek-log-\d{4}-\d\d-\d\d-\d{6}\.txt$/);
  const lines = readFileSync(await file.path(), "utf8").split("\n");
  expect(lines[0]).toBe(await page.evaluate(() => navigator.userAgent));
  expect(lines[1]).toMatch(/^First values \d+\.\d s after the press; window chosen after \d+\.\d s, LeafPeek loaded after \d+\.\d s\.$/);
  expect(lines.filter((line) => /the plugin \w+ started|the game's picture is 2560×1440/.test(line))).toHaveLength(4); // the Debugger is off at first
  expect(front.asked).toEqual([]);
}, 120_000);
