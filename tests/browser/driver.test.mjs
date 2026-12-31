// What starts a browser for the other tests here (tools/browser.mjs, page.mjs), and the server of the small page (tools/reader-page.mjs).
import assert from "node:assert/strict";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { get } from "node:http";
import { createServer } from "node:net";
import { dirname, join, relative } from "node:path";
import { test } from "node:test";
import { Failed, leftOf, playwrightS, program, tied } from "../../tools/browser.mjs";
import { Stop } from "../../tools/program-parts.mjs";
import { everything, listening, put, serverOf } from "../../tools/reader-page.mjs";
import { afterwards, closed, folderFor, givenOut, hasEnded, noBrowser, pageWith, within } from "./page.mjs";

test("Playwright's newest browser without a window comes first", (t) => {
  const folder = folderFor(t), env = { PLAYWRIGHT_BROWSERS_PATH: folder };
  const wanted = ["chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell", "chromium_headless_shell-987/chrome-headless-shell-win64/chrome-headless-shell.exe",
    "chromium-1300/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing", "chromium-1255/chrome-linux/chrome"];
  for (const name of [...wanted, "firefox-1572/firefox/firefox", "chromium-1255/chrome-linux/chrome_crashpad_handler"]) {
    mkdirSync(dirname(join(folder, name)), { recursive: true });
    writeFileSync(join(folder, name), "");
  }
  assert.deepEqual(playwrightS(env).map((path) => relative(folder, path).replaceAll("\\", "/")), wanted);
  assert.equal(program(env), join(folder, wanted[0]));
});

test("a Chromium that is named is taken, and an error when it is not there", (t) => {
  const file = join(folderFor(t), "chrome");
  assert.throws(() => program({ LEAFPEEK_CHROMIUM: file }), (error) => error instanceof Failed && error.message.includes("which does not exist"));
  writeFileSync(file, "");
  assert.equal(program({ LEAFPEEK_CHROMIUM: file }), file);
});

/** Node stands in for a browser. */
const standsIn = (script) => (profile, address, { log }) => tied(process.execPath, ["-e", script], log);

test("a browser that ends is told at once, with what it wrote", async (t) => {
  const page = await givenOut(t, {});
  await assert.rejects(page.visit(join(folderFor(t), "profile"), () => page.get(), { start: standsIn('console.error("a made-up reason"); process.exit(3)') }),
    /Visit 1: the browser ended before the page's answer\.\nIt told no step\.\nThe browser: ended with 3\n[^]*a made-up reason/);
});

test("a browser that says nothing fails after the limit, and is ended", async (t) => {
  const page = await givenOut(t, {});
  let browser;
  await assert.rejects(page.visit(join(folderFor(t), "profile"), (its) => { browser = its; return page.get(0.2); }, { start: standsIn("setInterval(() => {}, 1000)") }), /the page gave no answer within 0\.2 seconds\.[^]*still ran/);
  assert.equal(await browser.ended, "SIGKILL");
});

test("a browser is gone only when what it started has ended too", async (t) => {
  // It starts a program that lives until this test closes its line, as a browser's helper does that saves for a moment longer
  let line, socket, gone = false;
  const joined = new Promise((settle) => { line = settle; }), server = createServer((one) => { socket = one.on("error", () => {}); line(); }), port = await listening(server);
  afterwards(t, async () => {
    socket?.destroy(); // else a failure would wait here for the program's end
    await within(new Promise((settle) => { server.close(settle); }), "the server's end");
  });
  const helper = `require("node:net").connect(${port}, "127.0.0.1").on("close", () => process.exit()).on("error", () => {}).resume()`;
  const browser = tied(process.execPath, ["-e", `require("node:child_process").spawn(process.execPath, ["-e", ${JSON.stringify(helper)}], { detached: true, stdio: ["ignore", "inherit", "ignore"] }); setInterval(() => {}, 1000)`]);
  afterwards(t, () => browser.kill("SIGKILL"));
  await within(joined, "the program that it starts");
  void browser.gone.then(() => { gone = true; });
  browser.kill("SIGKILL");
  assert.equal(await within(browser.ended, "its end"), "SIGKILL");
  assert.ok(!gone && !socket.closed);
  if (process.platform === "win32") assert.match(leftOf(browser).join(), /^node\.exe \d+$/); // which `killed` tells
  else assert.equal(leftOf(browser), null);
  socket.destroy();
  assert.ok(await hasEnded(browser));
});

test("what a test has to clean up is done from the last to the first, and all of it, also when one fails", async () => {
  const done = [], cleans = [], t = { after: (does) => cleans.push(does) }, fails = (name) => () => { done.push(name); throw new Error(name); };
  afterwards(t, () => done.push("server"));
  afterwards(t, fails("folder"));
  afterwards(t, async () => done.push("browser"));
  assert.equal(cleans.length, 1);
  await assert.rejects(cleans[0](), /^Error: folder$/);
  assert.deepEqual(done, ["browser", "folder", "server"]);
  assert.throws(() => afterwards(t, () => {}), /has been cleaned up already/);
});

test("an error that nobody in the page catches is told at once, with the last step", { skip: noBrowser() }, async (t) => {
  const page = await givenOut(t, { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": 'await step("a made-up step"); throw new Error("a made-up error");' });
  await assert.rejects(page.visit(join(folderFor(t), "profile"), () => page.get()), /nobody in the page caught this: Error: a made-up error[^]*Its last step: a made-up step \(number 1/);
});

const asked = (port, path, headers = {}) => new Promise((settle, fail) => {
  get({ host: "127.0.0.1", port, path, headers }, (answer) => {
    answer.resume();
    answer.on("end", () => settle({ status: answer.statusCode, policy: answer.headers["content-security-policy"], kept: answer.headers["cache-control"] }));
  }).on("error", fail);
});

test("the small page's server gives out its files to its own address alone, each with its policy", async (t) => {
  const page = folderFor(t);
  assert.throws(() => everything(page, "1-0", {}), (error) => error instanceof Stop && error.message.includes("npm run build:reader-page"));
  writeFileSync(join(page, "index.html"), "a page");
  const files = everything(page, "1-0", { "worker.js": Buffer.from("w"), "leafpeek.wasm": Buffer.from("p") });
  assert.deepEqual(Object.keys(files).sort(), ["index.html", "reader.json", "reader/1-0/leafpeek.wasm", "reader/1-0/worker.js"]);
  const server = serverOf(files), port = await listening(server);
  afterwards(t, () => closed(server));
  const only = `http://127.0.0.1:${port}/reader/1-0/`.replace("http://", "");
  const [start, worker, wasm] = [await asked(port, "/"), await asked(port, "/reader/1-0/worker.js"), await asked(port, "/reader/1-0/leafpeek.wasm")];
  assert.ok(start.status === 200 && start.policy.includes("frame-ancestors 'none'") && start.kept === "no-store");
  assert.deepEqual(worker, { status: 200, policy: `default-src 'none'; script-src ${only} 'wasm-unsafe-eval'; connect-src ${only}`, kept: "no-store" });
  assert.match(wasm.kept, /immutable/);
  assert.equal((await asked(port, "/", { host: "example.invalid" })).status, 403);
  for (const path of ["/reader/1-0/", "/constructor", "/../package.json", "/index.html?x"]) assert.equal((await asked(port, path)).status, 404, path);
});

test("the small page's files are written into a new folder alone", (t) => {
  const folder = folderFor(t), files = { "index.html": "a page", "reader/1-0/worker.js": "w" };
  put(files, join(folder, "new"));
  assert.equal(readFileSync(join(folder, "new", "reader", "1-0", "worker.js"), "utf8"), "w");
  assert.throws(() => put(files, join(folder, "new")), (error) => error instanceof Stop && error.message.includes("is not empty"));
});
