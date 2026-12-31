// By hand: what a page hears of a plugin's frame in each browser, when it runs and when something refuses it. The numbers stand in docs/browser-reader.md, "When a plugin goes wrong".
//
//     npm run build
//     node tests/browser/measure/frame-starts.mjs
//
// The page makes a frame as frames.ts does, for each case five times one after the other, and writes down when the frame's `load` came, its "ready", and the browser's word that a policy was broken. The frames come from a second
// small server, since each has something else wrong with it. In Chromium the browser is also told to refuse a request by itself, as it does for an extension that blocks it (net::ERR_BLOCKED_BY_CLIENT).
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { test } from "node:test";
import { FRAME, framePolicy, pluginFiles } from "../../../tools/plugin-files.mjs";
import { listening } from "../../../tools/reader-page.mjs";
import * as browsers from "../../../tools/browser.mjs";
import { CHROMIUM, OTHERS, without } from "../other-browsers.mjs";
import { afterwards, closed, folderFor, givenOut, pageWith } from "../page.mjs";

const TIMES = 5, LONGEST = 5000; // milliseconds for one frame
const file = pluginFiles()[FRAME], POLICY = framePolicy(file).replace("frame-ancestors 'self'", "frame-ancestors *"); // the page is at another port here
const html = (headers) => (answer) => answer.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", ...headers }).end(file);
const CASES = {
  "runs": html({ "Content-Security-Policy": POLICY }),
  "runs, and its file takes 2 seconds": (answer) => setTimeout(() => CASES.runs(answer), 2000), // it is the server that is slow: nothing waits for this but the frame
  "refused by the page's policy": () => undefined, // the page never asks for it
  "refused by its own policy": html({ "Content-Security-Policy": POLICY.replace("frame-ancestors *", "frame-ancestors 'none'") }),
  "refused by X-Frame-Options": html({ "Content-Security-Policy": POLICY.replace("frame-ancestors *; ", ""), "X-Frame-Options": "DENY" }),
  "its script refused by its policy": html({ "Content-Security-Policy": "default-src 'none'; sandbox allow-scripts" }),
  "no such file": (answer) => answer.writeHead(404, { "Content-Type": "text/plain" }).end("There is no such file."),
  "the connection breaks": (answer) => answer.destroy(),
  "the server never answers": () => undefined,
  "refused by the browser itself": html({ "Content-Security-Policy": POLICY }),
};

const PAGE = `const { waits, cases, host, times, longest } = await (await fetch("/cases.json")).json(), told = {};
if (waits) { // for the browser to be told what it refuses
  const goesOn = new Promise((settle) => { globalThis.goOn = settle; });
  await fetch("/waits", { method: "POST", body: "{}" });
  await goesOn;
}
for (const [number, name] of cases.entries()) {
  told[name] = [];
  for (let n = 0; n < times; n += 1) {
    const from = performance.now(), seen = {}, over = new AbortController(), { signal } = over, since = () => Math.round(10 * (performance.now() - from)) / 10;
    const frame = document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts");
    frame.hidden = true;
    frame.src = host + "/" + number + "/${FRAME}";
    await new Promise((settle) => {
      const late = setTimeout(settle, longest);
      const both = () => { if (seen.load !== undefined && (seen.ready !== undefined || !name.startsWith("runs"))) { clearTimeout(late); setTimeout(settle, 200); } }; // a little longer, for a word that comes after
      const hears = ({ source, data }) => { if (source === frame.contentWindow && data === "ready") { seen.ready ??= since(); both(); } };
      addEventListener("message", hears, { signal });
      frame.addEventListener("load", () => { seen.load ??= since(); both(); });
      frame.addEventListener("error", () => { seen.error ??= since(); });
      document.addEventListener("securitypolicyviolation", ({ effectiveDirective }) => { seen[effectiveDirective] ??= since(); }, { signal });
      document.body.append(frame);
    });
    over.abort();
    frame.remove();
    told[name].push(seen);
  }
}
await fetch("/told", { method: "POST", body: JSON.stringify(told) });`;

/** Tells a Chromium to refuse each request for this address, before the page begins with its cases. */
async function refuses(profile, address, pattern) {
  const [port, path] = readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n"), socket = new WebSocket(`ws://127.0.0.1:${port}${path}`), asked = new Map();
  await new Promise((settle, fail) => { socket.onopen = settle; socket.onerror = fail; });
  let last = 0;
  socket.onmessage = ({ data }) => { const { id, result, error } = JSON.parse(data); if (error) throw new Error(error.message); if (id === undefined) refused(JSON.parse(data)); else asked.get(id)?.(result); };
  const asks = (method, params, sessionId) => new Promise((settle) => { asked.set((last += 1), settle); socket.send(JSON.stringify({ id: last, method, params, sessionId })); });
  const refused = ({ method, params, sessionId }) => { if (method === "Fetch.requestPaused") void asks("Fetch.failRequest", { requestId: params.requestId, errorReason: "BlockedByClient" }, sessionId); };
  const { targetInfos } = await asks("Target.getTargets", {}), { targetId } = targetInfos.find(({ type, url }) => type === "page" && url.startsWith(address));
  const { sessionId } = await asks("Target.attachToTarget", { targetId, flatten: true });
  await asks("Fetch.enable", { patterns: [{ urlPattern: pattern }] }, sessionId);
  await asks("Runtime.evaluate", { expression: "goOn()" }, sessionId);
  return socket;
}

for (const browser of [CHROMIUM, ...OTHERS]) {
  test(`in ${browser.name}`, { skip: without(browser) }, async (t) => {
    const names = Object.keys(CASES).filter((name) => browser === CHROMIUM || name !== "refused by the browser itself"), numbers = new Map(names.map((name, number) => [name, number]));
    const frames = createServer((asked, answer) => CASES[names[Number(asked.url.split("/")[1])]](answer));
    const port = await listening(frames), host = `http://127.0.0.1:${port}`;
    afterwards(t, () => closed(frames));
    const files = { "index.html": pageWith("/page.js", "<body>"), "page.js": PAGE, "cases.json": JSON.stringify({ waits: browser === CHROMIUM, cases: names, host, times: TIMES, longest: LONGEST }) };
    const allowed = names.filter((name) => name !== "refused by the page's policy").map((name) => `${host}/${numbers.get(name)}/`).join(" ");
    const page = await givenOut(t, files, { policies: (address) => (address.endsWith(".html") ? `default-src 'self'; frame-src ${allowed}` : null) });
    const profile = join(folderFor(t), "profile"), start = browser === CHROMIUM
      ? (its, address, { log }) => browsers.start(browser.program, its, address, { log, more: ["--remote-debugging-port=0"] }) : browser.start(browser.program);
    const told = await page.visit(profile, async () => {
      const socket = browser === CHROMIUM ? (await page.get(), await refuses(profile, page.address, `*/${numbers.get("refused by the browser itself")}/*`)) : null;
      const { what } = await page.get(300);
      socket?.close();
      return what;
    }, { start });
    for (const [name, all] of Object.entries(told)) t.diagnostic(`${name}: ${all.map((seen) => JSON.stringify(seen)).join("  ")}`);
  });
}
