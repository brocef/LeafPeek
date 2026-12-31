// A run by hand: a page of one version and an overlay of another, joined over the real connection. The browser has no window, and the overlay a made-up canvas, so nothing is seen on the screen and nothing is asked.
//
// Usage, for two working copies PAGE and OVERLAY, of which one is at the tag v0.4.0:
//   1. In PAGE: npm ci && npm run build
//   2. In OVERLAY, in rust/leafpeek/tests/overlay.rs, and not to be committed: give `Shared` the window of step R's pictures, without a title bar. `frame` becomes the same rectangle as `screen`, and
//      `backing_scale` gives `std::env::var("BY_HAND_SCALE").ok()?.parse().ok()`. Then: cargo test --locked -p leafpeek --test overlay --no-run
//   3. node joined.mjs <this working copy> <PAGE> <the program of 2> <messages> <scale: 1 or 2> <out.json>
// `messages` has a line {"view": ...} for each view, all with pictures of 1366 × 768 times the scale: those of tests/from_0_4_0/views.jsonl.gz for a page of 0.4.0. `out.json` gets the words that were drawn at the end of
// each view's 1.5 seconds. Do it for both pairs and for 0.4.0 with itself, and compare the files. The words in drawings.jsonl.gz can stand in other cards, since those views followed one another at another pace.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [here, tree, overlay, messages, scale, out] = process.argv.slice(2);
const { program, start } = await import(pathToFileURL(join(here, "tools", "browser.mjs")).href), { listening, typeOf } = await import(pathToFileURL(join(here, "tools", "reader-page.mjs")).href);
const views = readFileSync(messages, "utf8").trim().split("\n").map((line) => JSON.stringify(JSON.parse(line).view));
let page = readFileSync(join(tree, "tests", "overlay_link", "page.html"), "utf8");
for (const [from, to] of [["const { port, view } =", "let { port, view } ="], ["link[next]();", 'if (next.startsWith("{")) { view = JSON.parse(next); link.look(); } else link[next]();']]) {
  if (page.split(from).length !== 2) throw new Error(`the page has another form: ${from}`);
  page = page.replace(from, () => to);
}
const folder = mkdtempSync(join(tmpdir(), "joined-")), todo = [], waiting = [];
const puts = (what) => (waiting.length ? waiting.shift()(what) : todo.push(what));
let port = 0;
const server = createServer(async (asked, answer) => {
  const gives = (body, name) => answer.writeHead(200, { "Content-Type": typeOf(name), "Cache-Control": "no-store" }).end(body);
  if (asked.method === "POST") return void asked.resume().on("end", () => answer.end());
  if (asked.url === "/") return void gives(page, "page.html");
  if (asked.url === "/given.json") return void gives(`{"port": ${port}, "view": ${views[0]}}`, "given.json");
  if (asked.url === "/next") return void gives(await (todo.length ? todo.shift() : new Promise((done) => waiting.push(done))), "next.txt");
  const file = join(tree, "web", "library", "dist", asked.url.replace("/library/", ""));
  return void (existsSync(file) ? gives(readFileSync(file), file) : answer.writeHead(404).end());
});
const free = createServer();
port = await listening(free);
await new Promise((done) => free.close(done));
const address = `http://127.0.0.1:${await listening(server)}`;
mkdirSync(join(folder, "leafpeek"));
const env = { ...process.env, BY_HAND_SCALE: scale, LEAFPEEK_PLAYED_FOLDER: join(folder, "leafpeek"), LEAFPEEK_PLAYED_PAGE: address, LEAFPEEK_PLAYED_PORT: String(port) };
const played = spawn(overlay, ["--ignored", "--exact", "played_by_lines", "--nocapture"], { stdio: ["pipe", "pipe", "inherit"], env });
let left = "", drawn = "", opens;
const joinAt = new Promise((done) => { opens = done; });
played.stdout.setEncoding("utf8").on("data", (text) => {
  const lines = (left + text).split("\n");
  left = lines.pop();
  for (const line of lines) {
    const [, what, more] = /\|(\w+) (.*)$/.exec(line) ?? [];
    if (what === "drawn") drawn = JSON.parse(more);
    const found = what === "says" && /\S+\/#\/overlay\/\S+/.exec(JSON.parse(more));
    if (found) opens(found[0]);
  }
});
const browser = start(program(), join(folder, "profile"), await joinAt), found = [];
for (const view of views) {
  puts(view);
  const again = setInterval(() => puts(view), 500); // a new look at the same picture
  await new Promise((done) => setTimeout(done, 1500));
  clearInterval(again);
  todo.length = 0;
  found.push(drawn);
}
writeFileSync(out, JSON.stringify(found, null, 1));
played.stdin.write("stop\n");
const code = await new Promise((done) => played.once("close", done));
browser.kill();
await new Promise((done) => browser.once("close", done));
const log = readFileSync(join(folder, "leafpeek", "logs", "overlay.log"), "utf8").split("\n").filter((line) => /WARN|ERROR/.test(line));
console.log(`${found.length} views; the overlay ended with ${code}; what its log complains of: ${JSON.stringify(log)}`);
rmSync(folder, { recursive: true, force: true });
process.exit(0);
