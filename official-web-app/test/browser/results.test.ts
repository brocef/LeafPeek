// Development mode of `npm run dev`: what a page hands over is saved on this computer by the real program (rust/keeper/), in the folder that was named, and nobody else can have anything saved.
import { spawnSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, expect, inject, it, onTestFinished } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { startDev, type Dev } from "../dev.ts";
import { whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { BESIDE, DEVELOPMENT_KEY, GOOD } from "../settings.ts";
import { startChromium } from "./chromium.ts";

const VERSION = "0.1.0-development-0123456789ab", FOR_PLAYERS = "0.1.0-0123456789ab";
const PATH = `/reader/${VERSION}/development-results`, HEADER = "x-leafpeek-development";
const skipped = whySkipped();
/** What cargo needs to find what was built before: the programs of these tests get no other variable of this computer. */
const OF_CARGO = Object.fromEntries(Object.entries(process.env).filter(([name]) => /^(CARGO_|RUSTUP_|USERPROFILE$|LOCALAPPDATA$|APPDATA$|TEMP$|TMP$)/i.test(name)));

let database: Database, home: string;
beforeAll(async () => {
  if (skipped) return;
  // Built before, since that can take minutes the first time
  expect(spawnSync(process.execPath, [fileURLToPath(new URL("../../../tools/build-keeper.mjs", import.meta.url))], { stdio: ["ignore", "ignore", "inherit"] }).status).toBe(0);
  database = await serverDatabase();
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
}, 900_000);
afterAll(async () => {
  await database?.[Symbol.asyncDispose]();
  if (home) rmSync(home, { recursive: true, force: true });
});

/** It, with a folder for LeafPeek's data that no other test has. The variable from outside names another one, which has to stay as it is. */
async function starts(...how: string[]): Promise<Dev & { data: string; outside: string }> {
  const folder = mkdtempSync(join(home, "one-")), [data, outside] = [join(folder, "data"), join(folder, "outside")] as const;
  mkdirSync(outside);
  const dev = await startDev({ ...OF_CARGO, LEAFPEEK_DATA: outside, LEAFPEEK_DATABASE: database.address, SUPABASE_URL: inject("auth"), SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, DISCORD_CLIENT_ID: BESIDE.DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET: BESIDE.DISCORD_CLIENT_SECRET },
    { [`reader/${VERSION}/worker.js`]: "the one for development", [`reader/${FOR_PLAYERS}/worker.js`]: "the one for players" }, ...how.map((one) => (one === "DATA" ? data : one)));
  return { ...dev, data, outside };
}

const PIXELS = Uint8Array.from({ length: 3 * 5 * 4 }, (_, n) => 7 * n);
/** A request as the page makes it (rust/keeper/src/speaks.rs). */
function requestOf(ask: object, more: object = {}, pixels = new Uint8Array()): Uint8Array<ArrayBuffer> {
  const head = new TextEncoder().encode(JSON.stringify({ ask: { type: "collect", ...ask }, ...more })), bytes = new Uint8Array(4 + head.length + pixels.length);
  new DataView(bytes.buffer).setUint32(0, head.length, true);
  bytes.set(head, 4);
  bytes.set(pixels, 4 + head.length);
  return bytes;
}
const TASKS = requestOf({ kind: "tasks" });
const REPORT = requestOf({ kind: "report", number: 5, about: "hover", readers: ["shop"] }, { picture: { width: 5, height: 4, time: 1, age: 0.2 }, readings: '{"pictures": "browser", "values": {}}' }, PIXELS);

async function secretOf(address: string): Promise<string> {
  return (await fetch(`${address}${PATH}`, { headers: { "sec-fetch-site": "same-origin" } })).text();
}
const posts = (address: string, secret: string, body: Uint8Array<ArrayBuffer>, more: Record<string, string> = {}) => fetch(`${address}${PATH}`, { method: "POST", headers: { origin: address, [HEADER]: secret, "x-leafpeek-request": randomUUID(), ...more }, body });
const answersOf = async (answer: Response) => (await answer.json()).answers as Record<string, unknown>[];

it.skipIf(skipped)("a report is saved in the folder that was named, by one program also after the route was loaded anew, and nothing of it is told", async () => {
  const { program, home: address, data, outside } = await starts("DATA");
  await using _program = program;
  expect(program.output).toContain(`Reports and captures are saved in ${data}.`);
  const secret = await secretOf(address);
  expect(secret).toMatch(/^[0-9a-f]{64}$/);
  const [tasks] = await answersOf(await posts(address, secret, TASKS));
  expect(tasks).toMatchObject({ type: "tasks", collects: true, pictures: "browser", missing: false });
  const [collected] = await answersOf(await posts(address, secret, REPORT));
  expect(collected).toMatchObject({ type: "collected", kind: "report", status: "saved", number: 5 });
  const [folder] = readdirSync(join(data, "reports"));
  expect(readdirSync(join(data, "reports", folder!)).sort()).toEqual(["frames", "readings.json", "recording.jsonl"]);
  expect(readFileSync(join(data, "tasks", "events.jsonl"), "utf8").trim().split("\n")).toHaveLength(1);

  // Next.js loads the route anew after a change of its file. A second program would be refused by the lock of the first, and say so
  const file = new URL("../../app/reader/[...path]/route.reader.ts", import.meta.url), text = readFileSync(file, "utf8");
  onTestFinished(() => writeFileSync(file, text));
  writeFileSync(file, text.replace('said(200, run.secret)', 'said(200, `anew ${run.secret}`)'));
  await expect.poll(() => secretOf(address)).toBe(`anew ${secret}`);
  expect((await answersOf(await posts(address, secret, TASKS)))[0]).toMatchObject({ collects: true });
  expect(await answersOf(await posts(address, secret, REPORT))).toMatchObject([{ status: "saved" }, { type: "tasks" }]);
  expect(readdirSync(join(data, "reports"))).toHaveLength(2);
  expect(readdirSync(outside)).toEqual([]);

  // As a browser sends a request again whose connection ended without an answer
  const twice = { "x-leafpeek-request": randomUUID() }, both = [await posts(address, secret, REPORT, twice), await posts(address, secret, REPORT, twice)];
  const [one, other] = await Promise.all(both.map((answer) => answer.text()));
  expect(other).toBe(one);
  expect(readdirSync(join(data, "reports"))).toHaveLength(3);

  expect((await posts(address, "of another run", REPORT)).status).toBe(403);
  expect((await posts(address, secret, REPORT, { "x-forwarded-for": "10.0.0.1" })).status).toBe(404);
  expect(readdirSync(join(data, "reports"))).toHaveLength(3);
  expect(program.output).toContain("outcome=saved");
  expect(program.output).not.toContain(secret);
}, 120_000);

it.skipIf(skipped)("a page of another port and a plugin's frame get no secret and have nothing saved, and our own page does", async () => {
  const { program, home: address, data } = await starts("DATA");
  await using _program = program;
  const elsewhere = createServer((_, to) => to.writeHead(200, { "content-type": "text/html" }).end("<!doctype html>")).listen(0, "localhost");
  onTestFinished(() => void elsewhere.close().closeAllConnections());
  await once(elsewhere, "listening");
  const secret = await secretOf(address), browser = await startChromium([], 9);
  try {
    /** Tries both, and tells what each gave: the text, or that the browser let nothing through. */
    const tries = `async ([address, header, secret, body]) => {
      const said = (asked) => asked.then(async (answer) => answer.status + " " + await answer.text(), () => "nothing");
      return [await said(fetch(address)), await said(fetch(address, { method: "POST", headers: { [header]: secret, "x-leafpeek-request": crypto.randomUUID() }, body: new Uint8Array(body) })), await said(fetch(address, { method: "POST", mode: "no-cors", body: new Uint8Array(body) }))];
    }`, given = [`${address}${PATH}`, HEADER, secret, [...REPORT]] as const;
    const page = await browser.newPage();
    await page.goto(`http://localhost:${(elsewhere.address() as AddressInfo).port}/`);
    expect(await page.evaluate(`(${tries})(${JSON.stringify(given)})`)).toEqual(["nothing", "nothing", expect.stringMatching(/^(0 |nothing)/)]);
    // As a plugin's frame has no origin of its own. Here it stands in that page, since ours lets in no frame but a plugin's
    const framed = page.waitForEvent("console", (said) => said.text().startsWith("["));
    await page.evaluate((code) => {
      const frame = document.createElement("iframe");
      frame.setAttribute("sandbox", "allow-scripts");
      frame.srcdoc = `<script>${code}</script>`;
      document.body.append(frame);
    }, `(${tries})(${JSON.stringify(given)}).then((said) => console.log(JSON.stringify(said)))`);
    expect(JSON.parse((await framed).text())).toEqual(["nothing", "nothing", expect.stringMatching(/^(0 |nothing)/)]);
    expect(existsSync(join(data, "reports"))).toBe(false);
    await page.goto(`${address}/sign-in`);
    const [got, saved] = await page.evaluate(`(${tries})(${JSON.stringify(given)})`) as string[];
    expect([got, saved!.slice(0, 4)]).toEqual([`200 ${secret}`, "200 "]);
    expect(readdirSync(join(data, "reports"))).toHaveLength(1);
  } finally {
    await browser.close();
  }
}, 120_000);

it.skipIf(skipped)("with --plain, or with another folder for the settings and none for the data, there is no development mode", async () => {
  for (const how of [["DATA", "--plain"], []]) {
    const { program, home: address, data, outside } = await starts(...how);
    await using _program = program;
    expect(program.output).toContain("Without development mode");
    expect((await fetch(`${address}${PATH}`, { headers: { "sec-fetch-site": "same-origin" } })).status).toBe(404);
    expect((await posts(address, "", REPORT)).status).toBe(404);
    expect(await (await fetch(`${address}/sign-in`)).text()).not.toContain(VERSION);
    expect([existsSync(data), readdirSync(outside)]).toEqual([false, []]);
  }
}, 120_000);

it.skipIf(skipped)("a site that was built has no such address, also when its environment says otherwise", async () => {
  await using server = await Server.start(database.address, { LEAFPEEK_RESULTS: JSON.stringify({ secret: "a secret", keeper: "none", data: home }) });
  const headers = { host: new URL(GOOD.LEAFPEEK_ADDRESS).host, origin: GOOD.LEAFPEEK_ADDRESS };
  /** What it says to both questions, and whether the secret is in it. */
  const says = async (path: string) => {
    const to = `${server.address}${path}`, more = { redirect: "manual" } as const;
    const answers = [await fetch(to, { ...more, headers: { ...headers, "sec-fetch-site": "same-origin" } }), await fetch(to, { ...more, method: "POST", headers: { ...headers, [HEADER]: "a secret", "x-leafpeek-request": randomUUID() }, body: REPORT })];
    return Promise.all(answers.map(async (answer) => [answer.status, answer.headers.get("location"), (await answer.text()).includes("a secret")]));
  };
  const said = await says(PATH);
  expect(said).toEqual(await says(`/reader/${VERSION}/nothing`)); // as to any address that it does not have
  for (const [status, , holds] of said) expect([status === 200, holds]).toEqual([false, false]);
}, 60_000);

/** Has the program that saves started, and gives the site. Its output is open for as long as that program runs, which writes there too: `program.ended` waits for both. */
async function saves(): Promise<Dev> {
  const dev = await starts("DATA");
  expect((await answersOf(await posts(dev.home, await secretOf(dev.home), TASKS)))[0]).toMatchObject({ collects: true });
  return dev;
}

it.skipIf(skipped || process.platform !== "win32")("on Windows, where a closed window ends the site by force, the program that saves ends with it", async () => {
  const { program } = await saves();
  program.signal("SIGKILL");
  await program.ended;
}, 120_000);

it.skipIf(skipped || process.platform === "win32")("Ctrl+C ends the site and the program that saves, which gets it too", async () => {
  const { program } = await saves();
  // A terminal sends it to all programs in it; here each of them gets it by its number
  const all = spawnSync("ps", ["-axo", "pid=,ppid="], { encoding: "utf8" }).stdout.trim().split("\n").map((line) => line.trim().split(/\s+/).map(Number) as [number, number]);
  const below = (pid: number): number[] => [pid, ...all.filter(([, parent]) => parent === pid).flatMap(([its]) => below(its))];
  for (const pid of below(program.pid).reverse()) process.kill(pid, "SIGINT");
  expect(await program.ended).toBe(0);
}, 120_000);
