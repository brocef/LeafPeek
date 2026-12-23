// Starts Playwright's own Chromium without a window, with nothing but Node: a page served from this computer, and CDP over Node's WebSocket.
import { spawn } from "node:child_process"; import { createServer } from "node:http"; import { mkdtempSync, rmSync, readdirSync } from "node:fs"; import { tmpdir, homedir, loadavg } from "node:os"; import { join } from "node:path";
const base = join(homedir(), "Library/Caches/ms-playwright/chromium-1255");
export function program() { if (process.env.BROWSER) return process.env.BROWSER; // a browser's program, such as Edge's on Windows
  const f = readdirSync(base, { recursive: true }).find(p => /MacOS\/(Google Chrome for Testing|Chromium)$/.test(p) && !/Framework/.test(p)); return join(base, f); }
export async function chromium(handler, flags = []) {
  const server = createServer(handler); await new Promise(r => server.listen(0, "127.0.0.1", r)); const port = server.address().port;
  const profile = mkdtempSync(join(tmpdir(), "p6b-"));
  const child = spawn(program(), ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1", ...flags, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  const address = await new Promise((ok, no) => { let t = ""; child.stderr.on("data", d => { t += d; const m = t.match(/DevTools listening on (ws:\S+)/); if (m) ok(m[1]); }); child.on("exit", () => no(new Error(t))); });
  const ws = new WebSocket(address); await new Promise(r => ws.onopen = r); let n = 0; const waits = new Map(), hears = [];
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { const w = waits.get(m.id); waits.delete(m.id); m.error ? w[1](new Error(JSON.stringify(m.error))) : w[0](m.result); } else hears.forEach(h => h(m)); };
  const send = (method, params = {}, sessionId) => new Promise((a, b) => { waits.set(++n, [a, b]); ws.send(JSON.stringify({ id: n, method, params, sessionId })); });
  const page = async (path = "/") => { const { targetId } = await send("Target.createTarget", { url: `http://localhost:${port}${path}` }); const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true }); await send("Runtime.enable", {}, sessionId);
    const run = async (expression, userGesture = false) => { const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture }, sessionId); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
    await run("new Promise(r => document.readyState === 'complete' ? r() : addEventListener('load', r))"); return { run, targetId, sessionId, send: (m, p) => send(m, p, sessionId) }; };
  const end = async () => { try { await send("Browser.close"); } catch {} child.kill(); await new Promise(r => child.exitCode !== null || child.signalCode ? r() : child.on("exit", r)); server.closeAllConnections(); server.close(); rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); };
  return { page, end, port, send, hears };
}
export const load = () => loadavg().map(x => x.toFixed(1)).join(" ");
