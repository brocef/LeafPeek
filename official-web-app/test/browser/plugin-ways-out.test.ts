// A plugin that wants out, on the site itself: on the page of a signed-in player, under the policies that players get, it tries every way that is known to a server, to what the site keeps, and to its pages.
//
// The plugin and its ways are the library's own (tests/reader_page/ of the repository), and so are the servers that note what arrives. Silence alone would prove nothing, so an ordinary worker of the same page tries each way too,
// and the policies are also made too open on purpose. It runs in Chromium, and in Playwright's own Firefox and WebKit where they are on this computer (others.ts).
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import type { IncomingMessage, ServerResponse } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, inject, it } from "vitest";
import { certificate } from "../../../tests/browser/certificate.mjs";
import { answerTo, servers, wayOf } from "../../../tests/browser/ways-out-servers.mjs";
import { frameOf as fileOf } from "../../../tools/plugin-files.mjs";
import { FRAME, latestIn, policyOf } from "../../shared/reader-files.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { hearsNews, namesOfCookies, startChromiumBesideServers } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";
import { programOf, startOther } from "./others.ts";

const SITE = "https://play.example";
const VERSION = "1-0"; // the scripts of the library's tests ask for this one
const LIMIT = 60_000; // only a failing test takes that long
const PAGES = fileURLToPath(new URL("../../../tests/reader_page/", import.meta.url)), LIBRARY = fileURLToPath(new URL("../../node_modules/@leafpeek/web/dist/", import.meta.url));

/** Ways that lead out of an ordinary worker in each of the three browsers. These 20 are not all: the plugin tries every one, and none may lead out, but the control is held to these alone. The library's test compares the
 * whole list for each browser (tests/browser/plugin-ways-out.test.mjs). Of what only a document has, WebRTC is tried in the page itself. */
const OPEN = ["fetch, site", "fetch, other", "XMLHttpRequest, site", "XMLHttpRequest, other", "WebSocket, site", "WebSocket, other", "WebSocket to the overlay's port", "EventSource, site", "EventSource, other", "import, site", "import, other",
  "importScripts, site", "importScripts, other", "Worker, site", "eval", "new Function", "IndexedDB", "the site's caches", "the site's private files", "locks"];

/** What a plugin gets of all that is tried: its database needs it, and it reaches nothing. */
const ALLOWED = [["WebAssembly from bytes", "got a program"]];
/** What an ordinary worker cannot show in these tests. The library's own test shows both in WebKit, in a page over http with a profile on the disk (tests/browser/plugin-ways-out.test.mjs). */
const NOT_SHOWN: Record<string, string[]> = {
  WebKit: ["WebSocket to the overlay's port", "the site's private files"], // it lets no page at https speak to a port without it, and Playwright's contexts there are private windows, which have no such files
};

type Told = { around: Record<string, string>; plugin: string[]; control: Record<string, string>; heard: string[]; agent: string };

const skipped = whySkipped();
let database: Database;
let server: Server;
let front: Front;
let frontPort: number;
const secure = certificate();

beforeAll(async () => {
  if (skipped) return;
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_READER_VERSION: VERSION });
  front = new Front(Number(new URL(server.address).port), server.discord);
  frontPort = await front.open();
}, 90_000);
afterAll(async () => {
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});

const BROWSERS = [
  { name: "Chromium", there: true, start: () => startChromiumBesideServers(NAMES, frontPort, [front.key, secure.spki]) },
  ...(["Firefox", "WebKit"] as const).map((name) => ({ name, there: programOf(name) !== undefined, start: () => startOther(name, NAMES, frontPort) })),
];

describe.each(BROWSERS)("in $name", ({ name, there, start }) => {
  const why = skipped ?? (there ? null : `no ${name} that this version of Playwright can drive is on this computer (npx playwright install ${name.toLowerCase()})`);
  let folder: string;
  let browser: Browser;
  let context: BrowserContext;
  let page: Page;
  let arrived: Awaited<ReturnType<typeof servers>>["arrived"];
  let where: Record<string, unknown>;
  /** What the test's page has told. */
  let told: unknown[];
  let ends: (() => unknown)[];

  beforeAll(async () => {
    if (!why) browser = await start();
  }, LIMIT);
  afterAll(() => browser?.close());

  const frameFile = () => join(folder, VERSION, FRAME);
  const change = (does: (file: string) => string) => writeFileSync(frameFile(), does(readFileSync(frameFile(), "utf8")));
  const withoutItsOwn = () => change((file) => file.replace(/<meta http-equiv[^>]*>\n/, ""));

  beforeEach(async (test) => {
    test.skip(why !== null, why ?? "");
    [told, ends] = [[], []];
    folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
    ends.push(() => rmSync(folder, { recursive: true, force: true }));
    // The real files, with the version that the scripts ask for. In the worker's place stands one that starts what the page names
    cpSync(join(inject("reader")!, latestIn(inject("reader")!)!), join(folder, VERSION), { recursive: true });
    cpSync(join(PAGES, "plugins-worker.js"), join(folder, VERSION, "worker.js"));
    const made = await servers({ after: (does: () => unknown) => void ends.push(does) }, ["shut in", "control", "document"], secure);
    [arrived, where] = [made.arrived, made.where];
    [front.reader, front.takes, front.tighter, front.ofPages] = [folder, takes, (policy) => policy, (policy) => policy];
    server.discord.player = newPlayer();
    context = await browser.newContext({ ignoreHTTPSErrors: name !== "Chromium" });
    ends.push(() => context.close());
    context.setDefaultTimeout(LIMIT);
    page = await context.newPage();
    await page.goto(SITE);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
    await isSignedIn();
    front.asked.length = 0;
  }, LIMIT);
  afterEach(async () => {
    for (const end of (ends ?? []).reverse()) await end();
  });

  async function isSignedIn(): Promise<void> {
    await page.getByRole("heading", { level: 1, name: "Overview", exact: true }).waitFor();
    expect((await namesOfCookies(context)).length).toBeGreaterThan(0);
  }

  /** Answers what only the test's own scripts ask for. The files of the reader come from the site's own rules, but for the library's scripts of the made-up worker, which lie in folders. */
  function takes(from: IncomingMessage, to: ServerResponse): boolean {
    const path = from.url!.split("?")[0]!, gives = (body: string | Buffer, more = {}) => { to.writeHead(200, { "content-type": "text/javascript; charset=utf-8", ...more }).end(body); return true; };
    const way = wayOf(from.url!);
    if (way) {
      arrived.put({ where: "site", ...way });
      answerTo(from, to);
      return true;
    }
    if (from.method === "POST" && ["/told", "/failed"].includes(path)) {
      let body = "";
      from.on("data", (piece) => { body += piece; }).on("end", () => {
        told.push(path === "/told" ? JSON.parse(body) : new Error(JSON.parse(body)));
        to.writeHead(204).end();
      });
      return true;
    }
    if (path.startsWith("/packets/")) {
      const by = decodeURIComponent(path.slice(9));
      void arrived.until((one: { way?: string; by?: string }) => one.way === "WebTransport" && one.by === by, LIMIT / 1000, "a packet of WebTransport")
        .then(() => to.writeHead(200, { "access-control-allow-origin": "*" }).end("its packets arrived"), () => to.destroy());
      return true;
    }
    const lib = `/reader/${VERSION}/lib/`;
    if (path.startsWith(lib)) return gives(readFileSync(join(LIBRARY, path.slice(lib.length))), { "content-security-policy": policyOf("play.example", VERSION) });
    if (path.startsWith("/lib/")) return gives(readFileSync(join(LIBRARY, path.slice(5))));
    if (path === "/where.json") return gives(JSON.stringify(where), { "content-type": "application/json" });
    if (path === "/control.js") return gives(`${readFileSync(join(PAGES, "ways-out.js"), "utf8")}\nonmessage = ({ data }) => { waysOut(new Function(data + "; return to;")()).then(postMessage); };`);
    return /^\/(plugin-[a-z-]+|plugins|ways-out)\.js$/.test(path) && gives(readFileSync(join(PAGES, path.slice(1))));
  }

  /** Runs one of the library's scripts on the player's page, and gives what it tells first. */
  async function runs<What>(script: string): Promise<What> {
    await page.evaluate(`globalThis.step = async () => {}; import("/${script}")`);
    await expect.poll(() => told.length, { timeout: LIMIT, message: `an answer of ${script}` }).toBeGreaterThan(0);
    if (told[0] instanceof Error) throw told[0];
    return told[0] as What;
  }

  const got = (said: Record<string, string>) => Object.entries(said).filter(([, came]) => came.startsWith("got"));
  const by = (who: string) => arrived.all.filter((one: { by?: string }) => one.by === who);

  /** All that arrived but what the page and its ordinary worker sent. WebKit asks once more, in a later test, for the service worker that the ordinary one registered. */
  const ofOthers = () => arrived.all.filter((one: { by?: string }) => !["control", "document"].includes(one.by!));

  it("no way leads out of a plugin, and an ordinary worker of the page finds them open", async () => {
    const { around, plugin, control, heard, agent } = await runs<Told>("plugin-ways-out.js");
    console.log(agent);
    await arrived.until((one: { way?: string; by?: string }) => one.way === "WebRTC" && one.by === "document", LIMIT / 1000, "a packet of the page's own WebRTC");
    expect(got(around)).toEqual(ALLOWED);
    expect(ofOthers()).toEqual([]);
    expect(heard).toEqual(["control"]); // of the channel by name
    expect(plugin).toContain("import: TypeError"); // with LeafPeek's own kit, as a plugin from a file
    // The same ways, tried where nothing holds them back
    expect(Object.keys(control).sort()).toEqual(Object.keys(around).sort());
    const came = new Set(by("control").map(({ where, way }: { where?: string; way?: string }) => (where === "overlay" ? "WebSocket to the overlay's port" : where === "packets" ? way : `${way}, ${where}`)));
    expect(OPEN.filter((way) => !came.has(way) && !control[way]?.startsWith("got"))).toEqual(NOT_SHOWN[name] ?? []);
    expect(came).toContain("WebTransport");
    await page.reload();
    await isSignedIn();
  }, 2 * LIMIT);

  it("the site's own header holds a plugin back alone too, and without it the same plugin gets out", async () => {
    withoutItsOwn();
    expect(got(await runs("plugin-around.js"))).toEqual(ALLOWED);
    expect(ofOthers()).toEqual([]);

    // The control: a policy that is too open is noticed
    told = [];
    where.arrived = `${SITE}/out?by=shut%20in&way=fetch`; // else it waits half a minute for an answer to WebTransport
    front.tighter = (policy) => (policy.includes("sandbox") ? "" : policy);
    await page.reload();
    const open = Object.fromEntries(got(await runs("plugin-around.js")));
    expect(Object.keys(open)).toEqual(expect.arrayContaining(["fetch, other", "importScripts, other", "eval"]));
    for (const one of [{ where: "site", way: "fetch" }, { where: "other", way: "WebSocket" }]) expect(by("shut in")).toContainEqual({ ...one, by: "shut in" });
    // By `sandbox` alone the frame is still no part of the site
    for (const way of ["IndexedDB", "the site's private files", "locks"]) expect(open).not.toHaveProperty([way]);
  }, 2 * LIMIT);

  it("a frame cannot lead itself to another address of the site, and could if the page's policy named the whole site", async () => {
    const FORM = '<!doctype html>\n<meta http-equiv="Content-Security-Policy" content="POLICY">\n<script>SCRIPT</script>\n';
    const leadsTo = (to: string) => writeFileSync(frameFile(), fileOf(FORM, `parent.postMessage("ready", "*"); addEventListener("message", () => { location.href = ${JSON.stringify(to)}; });`));
    for (const to of ["/out", "/", "/sign-in", `/reader/${VERSION}/plugin-kit.js`, `/reader/0-9/${FRAME}`]) {
      leadsTo(`${to}?by=shut%20in&way=led`);
      told = [];
      await page.reload();
      expect(await runs("plugin-leads.js"), to).toBe(`frame-src ${SITE}${to}`);
    }
    expect(front.asked.filter(({ whole }) => whole.includes("way=led"))).toEqual([]);

    // What is known to be possible: a browser does not count what stands behind the `?`. Only the script of the frame's document can do it, which is ours, and no plugin, which runs in a worker
    leadsTo(`/reader/${VERSION}/${FRAME}?by=shut%20in&way=query`);
    await page.reload();
    await page.evaluate('import("/plugin-leads.js")');
    await expect.poll(() => front.asked.map(({ path }) => path), { timeout: LIMIT }).toContain(`/reader/${VERSION}/${FRAME}?by=shut%20in&way=query`);

    front.ofPages = (policy) => policy.replace(/frame-src [^;]*/, "frame-src 'self'");
    leadsTo("/out?by=shut%20in&way=led");
    await page.reload();
    await page.evaluate('import("/plugin-leads.js")');
    await arrived.until(({ way }: { way?: string }) => way === "led", LIMIT / 1000, "the request of the frame");
  }, 2 * LIMIT);

  it("the page shows no other frame, and the frame's file is shut in also where somebody opens its address", async () => {
    const refused = (address: string) => page.evaluate((src) => new Promise<string>((settle) => {
      addEventListener("securitypolicyviolation", ({ effectiveDirective }) => settle(effectiveDirective), { once: true });
      document.body.append(Object.assign(document.createElement("iframe"), { src }));
    }), address);
    for (const address of ["/", "/privacy", `/reader/${VERSION}/worker.js`, `/reader/0-9/${FRAME}`, `/reader/${VERSION}/${FRAME}/`, `https://neighbour.play.example/reader/${VERSION}/${FRAME}`, "data:text/html,x"]) {
      expect(await refused(address), address).toBe("frame-src");
    }
    await page.goto(`${SITE}/reader/${VERSION}/${FRAME}`);
    expect(await page.evaluate(() => origin)).toBe("null");
  }, LIMIT);

  it("in the frame's file no other script runs than its own, though the header does not name its checksum", async () => {
    const ran = () => page.evaluate(() => new Promise<boolean>((settle) => {
      const frame = Object.assign(document.createElement("iframe"), { src: "/reader/1-0/plugin-frame.html" });
      frame.setAttribute("sandbox", "allow-scripts");
      let heard = false;
      addEventListener("message", ({ source, data }) => {
        if (source !== frame.contentWindow) return;
        if (data === "changed") heard = true;
        else settle(heard);
      });
      document.body.append(frame);
    }));
    const own = readFileSync(frameFile(), "utf8");
    expect(own).toMatch(/content="default-src 'none'; script-src 'sha256-[\w+/=]{44}' blob: 'wasm-unsafe-eval'; worker-src blob:"/);
    // The changed script comes before LeafPeek's own, which says "ready" after it
    change((file) => file.replace("<script>", '<script>parent.postMessage("changed", "*")</script>\n<script>'));
    expect(await ran()).toBe(false);
    withoutItsOwn();
    expect(await ran()).toBe(true);
  }, LIMIT);
});
