// A made-up worker of the reader in Chromium, under the policy that its file comes with: what it can load and run, and what it is refused.
// The real reader is first tried when there is one.
import { once } from "node:events";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { afterAll, beforeAll, expect, it } from "vitest";
import { MadeUpDiscord } from "../discord.ts";
import { makeVersion, WASM } from "../reader.ts";
import { startChromium } from "./chromium.ts";
import { Front, NAMES, NEIGHBOUR } from "./front.ts";

/** It tries each thing that it is told to, and answers what came of it and which rules of its policy the browser named. */
const WORKER = `
  const broken = [];
  addEventListener("securitypolicyviolation", ({ effectiveDirective, blockedURI }) => broken.push(effectiveDirective + " " + blockedURI));
  const tries = {
    fetch: (url) => fetch(url).then(({ status }) => status),
    import: (url) => import(url).then(({ word }) => word),
    importScripts: (url) => { importScripts(url); return self.said; },
    wasm: (url) => WebAssembly.instantiateStreaming(fetch(url)).then(({ instance }) => instance instanceof WebAssembly.Instance),
    eval: (code) => eval(code),
    socket: (url) => new Promise((resolve) => {
      const socket = new WebSocket(url);
      socket.onopen = () => resolve("open");
      socket.onerror = () => resolve("refused");
    }),
  };
  addEventListener("message", async ({ data }) => {
    const found = {};
    for (const [way, what] of data) found[way + " " + what] = await new Promise((resolve) => resolve(tries[way](what))).catch(() => "refused");
    postMessage({ found, broken });
  });`;

let folder: string;
beforeAll(() => {
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  for (const version of ["v1", "v2"]) {
    makeVersion(folder, version, { "worker.js": WORKER, "module.mjs": 'export { word } from "./word.mjs";', "word.mjs": `export const word = "of ${version}";`,
      "script.js": 'self.said = "said";', "code.wasm": WASM, "python.data": "x" });
  }
});
afterAll(() => rmSync(folder, { recursive: true, force: true }));

type Result = { found: Record<string, unknown>; broken: string[] };

/** Starts this version's worker on the page, lets it try these things, and ends it. */
const run = (page: Page, version: string, ...tries: [string, string][]) => page.evaluate(([version, tries]) => new Promise<Result>((resolve, reject) => {
  const worker = new Worker(`/reader/${version}/worker.js`);
  worker.onmessage = ({ data }) => { worker.terminate(); resolve(data); };
  worker.onerror = ({ message }) => reject(new Error(`the worker failed: ${message}`));
  worker.postMessage(tries);
}), [version, tries] as const);

it("a worker loads and runs its own version's files and nothing else, and a tighter policy reaches it at its next load", async () => {
  // Stands in Next.js's place: every address is a page.
  const pages = createServer((_, to) => to.writeHead(200, { "content-type": "text/html" }).end("<!doctype html>")).listen(0, "127.0.0.1");
  await once(pages, "listening");
  await using discord = await MadeUpDiscord.open();
  await using front = new Front({ next: (pages.address() as AddressInfo).port }, discord);
  front.reader = folder;
  const browser = await startChromium(NAMES, await front.open(), front.key);
  try {
    const page = await browser.newPage();
    await page.goto("https://play.example/");
    front.asked.length = 0;
    const good = [["fetch", "/reader/v1/python.data"], ["import", "/reader/v1/module.mjs"], ["importScripts", "/reader/v1/script.js"], ["wasm", "/reader/v1/code.wasm"]] as [string, string][];
    expect(await run(page, "v1", ...good)).toEqual({ broken: [], found: { "fetch /reader/v1/python.data": 200, "import /reader/v1/module.mjs": "of v1",
      "importScripts /reader/v1/script.js": "said", "wasm /reader/v1/code.wasm": true } });
    expect((await run(page, "v2", ["import", "/reader/v2/module.mjs"], ["fetch", "/reader/v1/python.data"])).found)
      .toEqual({ "import /reader/v2/module.mjs": "of v2", "fetch /reader/v1/python.data": "refused" });

    front.asked.length = 0;
    const bad = [["fetch", "/"], ["fetch", "/session/renew"], ["fetch", "/reader/v2/python.data"], ["fetch", `https://${NEIGHBOUR}/`], ["import", "/reader/v2/module.mjs"],
      ["importScripts", "/reader/v2/script.js"], ["wasm", "/reader/v2/code.wasm"], ["eval", "1"],
      ["socket", "wss://play.example/ws"], ["socket", "wss://play.example/reader/v1/ws"], ["socket", `wss://${NEIGHBOUR}/`]] as [string, string][];
    const { found, broken } = await run(page, "v1", ...bad);
    expect(new Set(Object.values(found))).toEqual(new Set(["refused"]));
    expect(Object.keys(found)).toHaveLength(bad.length);
    for (const socket of ["wss://play.example/ws", "wss://play.example/reader/v1/ws", `wss://${NEIGHBOUR}/`]) expect(broken).toContain(`connect-src ${socket}`);
    // An encoded slash passes the browser's policy, so it is refused by who answers.
    const encoded = ["/reader/v1/..%2f..%2fsession/renew", "/%72eader/v1/..%2f..%2fsession/renew"];
    expect((await run(page, "v1", ...encoded.map((url) => ["fetch", url] as [string, string]))).found).toEqual(Object.fromEntries(encoded.map((url) => [`fetch ${url}`, 404])));
    expect(front.asked.map(({ what }) => what).filter((what) => !encoded.includes(what.slice("GET ".length)))).toEqual(["GET /reader/v1/worker.js", "GET /reader/v1/worker.js"]);

    // The policy is tightened, and the version stays: the browser is told that it has the file already, and takes the new policy all the same.
    front.tighter = (policy) => policy.replace(/connect-src .*/, "connect-src 'none'");
    front.asked.length = 0;
    expect((await run(page, "v1", ...good)).found).toMatchObject({ "fetch /reader/v1/python.data": "refused", "import /reader/v1/module.mjs": "of v1", "wasm /reader/v1/code.wasm": "refused" });
    expect(front.asked.filter(({ what }) => what === "GET /reader/v1/worker.js").map(({ whole }) => /if-none-match/i.test(whole))).toEqual([true]);
  } finally {
    await browser.close();
    pages.close();
    pages.closeAllConnections();
  }
}, 60_000);
