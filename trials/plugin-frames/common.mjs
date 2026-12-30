// Starts a whole Chromium without a window, a server on 127.0.0.1 that has the site's kind of policy, and a watch over the memory of the browser's processes.
import http from "node:http";
import { spawn, execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { globSync, mkdtempSync, readFileSync, existsSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";

const PROFILES = process.env.TRIAL_FOLDER ?? tmpdir();
const PROGRAM = globSync(homedir() + "/Library/Caches/ms-playwright/chromium-1255/*/*.app/Contents/MacOS/*").at(-1);
const here = (name) => readFileSync(join(import.meta.dirname, name), "utf8");
const SCRIPT = `addEventListener("message",({source,data,ports})=>{if(source!==parent)return;const worker=new Worker(URL.createObjectURL(new Blob([data.guard])));worker.postMessage({kit:data.kit,plugin:data.plugin,limits:data.limits},[ports[0]])},{once:true});parent.postMessage("ready","*")`;
const FRAME = `default-src 'none'; script-src 'sha256-${createHash("sha256").update(SCRIPT).digest("base64")}' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts`;
const page = (at) => `default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; frame-src ${at}/plugin-frame.html`;

export const pause = (ms) => new Promise((go) => setTimeout(go, ms));
export const text = (command, args) => new Promise((ok) => execFile(command, args, { maxBuffer: 1e8 }, (error, out) => ok(out)));

/** All processes below `top`, with their memory in MB. */
const family = async (top) => {
  const all = (await text("ps", ["-axo", "pid=,ppid=,rss="])).trim().split("\n").map((line) => line.trim().split(/\s+/).map(Number));
  const found = new Map(), look = (pid) => { for (const [child, parent, rss] of all) if (parent === pid && !found.has(child)) { found.set(child, rss / 1024); look(child); } };
  look(top);
  const own = all.find(([pid]) => pid === top);
  if (own) found.set(top, own[2] / 1024);
  return found;
};

/** @param heap MB of JavaScript memory for each worker
 * @param most MB for all of the browser's processes together; above it the browser is ended */
export async function open({ heap = 200, most = 12000, watch = 250, args = [] } = {}) {
  const events = [], listeners = new Set(), queue = [];
  let next = null, at;
  const hand = () => { if (next && queue.length) { next.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify(queue.splice(0))); next = null; } };
  const server = http.createServer((ask, answer) => {
    const send = (type, body, more = {}) => answer.writeHead(200, { "content-type": type, "cache-control": "no-store", ...more }).end(body);
    if (ask.url === "/") return send("text/html", "<!doctype html><title>trial</title><body><script src=/page.js></script>", { "content-security-policy": page(at), "cross-origin-opener-policy": "same-origin" });
    if (ask.url === "/plugin-frame.html") return send("text/html", `<!doctype html><script>${SCRIPT}</script>`, { "content-security-policy": FRAME });
    if (["/page.js", "/reader.js", "/guard.js", "/kit.js"].includes(ask.url)) return send("text/javascript", here(ask.url.slice(1)));
    if (ask.url === "/other") return send("text/html", "<!doctype html><title>another tab</title>another tab");
    if (ask.url === "/next") { next = answer; return hand(); }
    if (ask.url === "/say") {
      let body = "";
      return ask.on("data", (part) => (body += part)).on("end", () => { answer.writeHead(204).end(); const event = JSON.parse(body); events.push(event); for (const listener of [...listeners]) listener(event); });
    }
    answer.writeHead(404).end();
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  at = `http://127.0.0.1:${server.address().port}`;
  const profile = mkdtempSync(join(PROFILES, "profile-"));
  const browser = spawn(PROGRAM, ["--headless=new", `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--use-mock-keychain", "--password-store=basic",
    "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-breakpad", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1",
    "--disable-features=SpareRendererForSitePerProcess", `--js-flags=--max-old-space-size=${heap}`, ...args, at], { stdio: "ignore" });
  const gone = new Promise((ok) => browser.on("exit", ok));
  process.on("exit", () => { if (browser.exitCode === null) browser.kill("SIGKILL"); }); // also when the trial itself breaks
  const port = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 200 && !existsSync(port); i++) await pause(50);
  await pause(100);
  const [number, path] = readFileSync(port, "utf8").split("\n"), socket = new WebSocket(`ws://127.0.0.1:${number}${path}`);
  await new Promise((ok, no) => { socket.onopen = ok; socket.onerror = no; });
  let id = 0; const asked = new Map();
  socket.onmessage = ({ data }) => { const { id, result, error } = JSON.parse(data); asked.get(id)?.(result ?? { error }); asked.delete(id); };
  const cdp = (method, params = {}) => new Promise((ok) => { asked.set(++id, ok); socket.send(JSON.stringify({ id, method, params })); });

  const peaks = new Map(); let tooMuch = false, known = new Set([browser.pid]);
  const watching = setInterval(async () => {
    const now = await family(browser.pid); let sum = 0;
    for (const [pid, mb] of now) { known.add(pid); sum += mb; peaks.set(pid, Math.max(peaks.get(pid) ?? 0, mb)); }
    if (sum > most && !tooMuch) { tooMuch = true; console.log(`more than ${most} MB: the browser is ended`); browser.kill("SIGKILL"); }
  }, watch);

  const trial = {
    events, cdp, at, peaks, main: browser.pid,
    get tooMuch() { return tooMuch; },
    do: (what, how = {}) => { queue.push([what, how]); hand(); },
    /** Resolves with the first event from now on (or from index `from`) that fits, or null after `limit` ms. */
    wait: (fits, limit, from = events.length) => new Promise((ok) => {
      const old = events.slice(from).find(fits); if (old) return ok(old);
      const listener = (event) => { if (fits(event)) done(event); }, late = setTimeout(() => done(null), limit);
      const done = (event) => { listeners.delete(listener); clearTimeout(late); ok(event); };
      listeners.add(listener);
    }),
    report: async (limit = 10000) => { const name = Math.random(), answer = trial.wait((e) => e.report === name, limit); trial.do("report", { id: name }); return answer; },
    renderers: async () => (await cdp("SystemInfo.getProcessInfo")).processInfo.filter((p) => p.type === "renderer").map((p) => p.id),
    family: () => family(browser.pid),
    signal: (pids, how) => { for (const pid of pids) try { process.kill(pid, how); } catch {} },
    close: async () => {
      clearInterval(watching);
      const pids = new Set([...known, ...(await family(browser.pid)).keys()]);
      socket.close();
      browser.kill("SIGTERM");
      await Promise.race([gone, pause(5000)]);
      const table = await text("ps", ["-axo", "pid=,command="]); // only processes that still belong to this profile or this program are ended
      for (const line of table.split("\n")) { const pid = parseInt(line); if (pids.has(pid) && line.includes("Google Chrome for Testing")) trial.signal([pid], "SIGKILL"); }
      server.closeAllConnections(); server.close();
      rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
    },
  };
  await trial.wait((e) => e.page, 10000, 0);
  // The browser has other renderers too. The page's is the one that uses the processor while the reader is held up; the plugins' are those that come later.
  const used = async () => new Map((await cdp("SystemInfo.getProcessInfo")).processInfo.filter((p) => p.type === "renderer").map((p) => [p.id, p.cpuTime]));
  await pause(300);
  const before = await used();
  trial.do("block", { ms: 1000 });
  await trial.report();
  trial.pageProcess = [...await used()].map(([pid, time]) => [pid, time - (before.get(pid) ?? 0)]).sort((a, b) => b[1] - a[1])[0][0];
  const first = new Set([...before.keys(), trial.pageProcess]);
  trial.pluginsNow = async () => (await trial.renderers()).filter((pid) => !first.has(pid));
  trial.do("clear");
  return trial;
}

export const GOOD = `export default (kit) => { kit.state = () => kit.draw("a row"); }`;
/** Starts `names` as ours, and waits until each has drawn. */
export async function ours(trial, names = ["a", "b", "c", "d"], code = GOOD) {
  const from = trial.events.length;
  for (const name of names) trial.do("start", { name, code });
  for (const name of names) if (!await trial.wait((e) => e.drew === name, 15000, from)) throw new Error(name + " never drew");
}
export const load = async () => (await text("uptime", [])).split("averages:")[1].trim();
