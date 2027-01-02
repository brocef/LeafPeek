// What tools/reader-page.mjs gives out, with made-up files in place of the built page and the reader. The page itself is tried in tests/browser/reader.test.mjs.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { request } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { Stop } from "../../tools/program-parts.mjs";
import { everything, filesIn, listening, put, serverOf } from "../../tools/reader-page.mjs";

const FRAME = `<!doctype html><script>made up</script>`, READER = { "plugin-frame.html": Buffer.from(FRAME), "worker.js": Buffer.from("worker"), "leafpeek.wasm": Buffer.from([0, 97, 115, 109]), "licences.txt": Buffer.from("© text"), "packages.json": Buffer.from("{}") };

function made(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-reader-page-"));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  mkdirSync(join(folder, "page", "assets"), { recursive: true });
  writeFileSync(join(folder, "page", "index.html"), "<!doctype html>");
  writeFileSync(join(folder, "page", "assets", "index-1.js"), "1");
  return { folder, files: everything(join(folder, "page"), "1-0", READER) };
}

/** Asks for one address exactly as it is written, which `fetch` would tidy first. */
const asked = (port, path, { method = "GET", host = `127.0.0.1:${port}` } = {}) => new Promise((settle, fail) => {
  const asks = request({ host: "127.0.0.1", port, path, method, headers: { host } }, (answer) => {
    const parts = [];
    answer.on("data", (part) => parts.push(part)).on("end", () => settle({ status: answer.statusCode, headers: answer.headers, body: Buffer.concat(parts).toString() }));
  });
  asks.on("error", fail).end();
});

async function served(t) {
  const server = serverOf(made(t).files), port = await listening(server);
  t.after(() => server.close());
  return { port, ask: (path, options) => asked(port, path, options) };
}

test("it gives out the page, the reader's files and which worker to start", async (t) => {
  const { ask } = await served(t), page = await ask("/");
  assert.deepEqual([page.status, page.headers["content-type"], page.body], [200, "text/html; charset=utf-8", "<!doctype html>"]);
  for (const part of ["default-src 'none'", "frame-ancestors 'none'"]) assert.ok(page.headers["content-security-policy"].includes(part), part);
  assert.deepEqual(JSON.parse((await ask("/reader.json")).body), { worker: "reader/1-0/worker.js" });
  assert.match((await ask("/assets/index-1.js")).headers["content-type"], /^text\/javascript/);
  assert.equal((await ask("/reader/1-0/leafpeek.wasm")).headers["content-type"], "application/wasm");
});

test("the licences and the list of parts are shown and not downloaded", async (t) => {
  const { ask } = await served(t), licences = await ask("/reader/1-0/licences.txt");
  assert.deepEqual([licences.headers["content-type"], licences.body], ["text/plain; charset=utf-8", "© text"]);
  assert.equal((await ask("/reader/1-0/packages.json")).headers["content-type"], "application/json");
});

test("the worker may load only what lies beside it", async (t) => {
  const { port, ask } = await served(t), only = `127.0.0.1:${port}/reader/1-0/`;
  assert.equal((await ask("/reader/1-0/worker.js")).headers["content-security-policy"], `default-src 'none'; script-src ${only} 'wasm-unsafe-eval'; connect-src ${only}`);
});

test("the frame of a plugin has one policy, its own, and the page may show that frame and no other address", async (t) => {
  const { port, ask } = await served(t), frame = await ask("/reader/1-0/plugin-frame.html");
  const sum = createHash("sha256").update("made up").digest("base64");
  assert.equal(frame.headers["content-security-policy"], `default-src 'none'; script-src 'sha256-${sum}' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts`);
  assert.deepEqual([frame.headers["content-type"], frame.headers["cache-control"]], ["text/html; charset=utf-8", "no-store"]);
  const page = (await ask("/")).headers["content-security-policy"];
  assert.ok(page.endsWith(`; frame-src 127.0.0.1:${port}/reader/1-0/plugin-frame.html`), page);
});

test("browsers keep only what never changes under its address", async (t) => {
  const { ask } = await served(t);
  for (const [path, kept] of [["/", false], ["/reader.json", false], ["/reader/1-0/worker.js", false], ["/reader/1-0/leafpeek.wasm", true]])
    assert.equal((await ask(path)).headers["cache-control"].includes("immutable"), kept, path);
});

test("no other address gives anything, and nothing is taken", async (t) => {
  const { ask } = await served(t);
  for (const path of ["/other", "/../package.json", "/reader/1-0/", "/assets/../index.html", "/index.html?a=1", "/constructor"]) assert.equal((await ask(path)).status, 404, path);
  for (const method of ["POST", "PUT", "DELETE"]) assert.equal((await ask("/", { method })).status, 501, method);
});

test("a site that reaches it by another name gets nothing", async (t) => {
  const { ask } = await served(t), answer = await ask("/", { host: "somewhere.example" });
  assert.equal(answer.status, 403);
  assert.ok(!answer.body.includes("<!doctype"));
});

test("everything can be written into a new folder and over no other", (t) => {
  const { folder, files } = made(t), site = join(folder, "site");
  put(files, site);
  assert.deepEqual(filesIn(site), Object.fromEntries(Object.keys(files).sort().map((name) => [name, files[name]])));
  assert.throws(() => put(files, site), (error) => error instanceof Stop && /is not empty/.test(error.message));
});

test("a page that is not built is told before anything is built", (t) => {
  const { folder } = made(t);
  assert.throws(() => everything(join(folder, "nowhere"), "1-0", {}), (error) => error instanceof Stop && /npm run build:reader-page/.test(error.message));
});

test("an option that is wrong ends the command in one line", () => {
  const done = spawnSync(process.execPath, [fileURLToPath(new URL("../../tools/reader-page.mjs", import.meta.url)), "--port", "70000"], { encoding: "utf8" });
  assert.deepEqual([done.status, done.stdout, done.stderr], [1, "", '--port takes a number up to 65535, and not "70000".\n']);
});
