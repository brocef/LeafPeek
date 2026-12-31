// For the tests in a real browser: gives a page's files out on this computer, starts a browser without a window at them, and waits for what the page tells. When no answer comes it says how far things had come: which visit
// it was, the last step that the page told and when, whether the browser still ran, and the end of what the browser itself wrote. A browser that ends, and an error in the page that nobody catches, fail the test at once.
//
//     const page = await givenOut(t, files);
//     await page.visit(join(folder, "profile"), async () => {
//       const { where, what } = await page.get();
//     });
//
// The page answers with a POST of JSON to any address; "/failed" is for an error that it caught itself. A page that has `<script src="/tells.js"></script>` before its own script can call `step("what it does next")`, and its
// uncaught errors are heard (tests/reader_page/tells.js).
import assert from "node:assert/strict";
import { closeSync, mkdtempSync, openSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { lacksClang, make } from "../../tools/build-reader.mjs";
import * as browsers from "../../tools/browser.mjs";
import { Stop, TREE } from "../../tools/program-parts.mjs";
import { filesIn, listening, serverOf } from "../../tools/reader-page.mjs";

export const TESTS = fileURLToPath(new URL("..", import.meta.url)), BUILT = join(TREE, "web", "library", "dist");
const TELLS = readFileSync(join(TESTS, "reader_page", "tells.js"), "utf8");
const LIMIT = 120; // seconds for one word of the page. The first waits for the browser; only a failing test takes that long
const TO_END = 20; // seconds for a browser that was asked to end
const BEFORE = 10; // steps that are named besides the last one
const END = 2000; // characters of what the browser wrote

/** Why a test in a browser is skipped, or false. On Windows Edge is always there, so there it is no reason. */
export function noBrowser() {
  if (browsers.program()) return false;
  const why = "there is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.";
  if (process.platform === "win32") throw new Error(why);
  return why;
}

/** Why a test that needs the built library is skipped, or false. */
export const noLibrary = () => (Object.keys(filesOf("lib/")).length ? false : "the library is not built: npm ci, then npm run build");

/** Why a test that needs the reader is skipped, or false: cargo builds it, and clang the SQLite in it. */
export function noReader() {
  try {
    reader();
  } catch (error) {
    if (error instanceof Stop && error.message.includes("which needs cargo")) return error.message;
    if (error instanceof Stop && lacksClang(error.message)) return "there is no clang on this computer, which builds SQLite for the reader: the reader's tests in a browser did not run";
    throw error;
  }
  return false;
}

let made;
/** The version of the reader for web pages, and its files, built once for each file of tests. */
export const reader = () => (made ??= make());
let tried;
/** The same with one function more, `page_tried`, which changes a file as LeafPeek does while it runs. */
export const triedReader = () => (tried ??= make(TREE, ["tried"]));

/** What the test's own folders hold: a script of tests/reader_page/, or a made-up picture. */
export const script = (name) => readFileSync(join(TESTS, "reader_page", name));
export const picture = (name) => readFileSync(join(TESTS, "browser", "pictures", name));
export const scripts = (...names) => Object.fromEntries(names.map((name) => [name, script(name)]));
export const pageWith = (address, before = "") => `<!doctype html>${before}<script type="module" src="${address}"></script>`;

/** The scripts of the built library, or of one of its folders, by the address that they get. */
export function filesOf(address, folder = BUILT) {
  try {
    return Object.fromEntries(Object.entries(filesIn(folder)).filter(([name]) => name.endsWith(".js")).map(([name, data]) => [`${address}${name}`, data]));
  } catch (error) {
    if (error.code === "ENOENT") return {};
    throw error;
  }
}

const LATER = new WeakMap();

/** Does this after the test, the last one that was asked for first: so a browser ends before its folder is removed and before its server closes. Node's own `t.after` begins with the first. All are done, also when one fails. */
export function afterwards(t, does) {
  if (LATER.has(t)) {
    if (LATER.get(t) === null) throw new Error("the test has been cleaned up already, so this would never be done");
    return void LATER.get(t).push(does);
  }
  const all = [does], wrong = [];
  LATER.set(t, all);
  t.after(async () => {
    while (all.length) {
      try {
        await all.pop()();
      } catch (error) {
        wrong.push(error);
      }
    }
    LATER.set(t, null);
    if (wrong.length) throw wrong.length === 1 ? wrong[0] : new AggregateError(wrong, wrong.map(({ message }) => message).join("\n"));
  });
}

/** A new folder, which goes with the test. The test fails where it cannot be removed, since something that the test started then still uses it. */
export function folderFor(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-browser-"));
  afterwards(t, () => rmSync(folder, { recursive: true, force: true }));
  return folder;
}

/** What comes from elsewhere, in its order, for one who waits. */
export class Told {
  #waiting = [];
  #heard = null;

  put(what) {
    this.#waiting.push(what);
    this.#heard?.();
  }

  /** The next one. After so many seconds without one `late()` says what is wrong. */
  async next(seconds = LIMIT, late = () => `nothing was told within ${seconds} seconds`) {
    if (!this.#waiting.length) {
      let timer;
      const came = await new Promise((settle) => {
        this.#heard = () => settle(true);
        timer = setTimeout(() => settle(false), seconds * 1000);
      });
      clearTimeout(timer);
      this.#heard = null;
      if (!came) throw new Error(late());
    }
    return this.#waiting.shift();
  }
}

/** All that a request brings, or null when the browser ended in the middle of it. */
export async function bodyOf(asked) {
  const parts = [];
  try {
    for await (const part of asked) parts.push(part);
  } catch {
    return null;
  }
  return Buffer.concat(parts);
}

export const answered = (answer, status, body = "", headers = {}) => answer.writeHead(status, { ...headers, "Content-Length": Buffer.byteLength(body) }).end(body);

/** Ends a server with all that is open there. */
export const closed = (server) => new Promise((settle) => {
  server.close(settle);
  server.closeAllConnections();
});

/** What this promise gives, or an error that names it when it gives nothing within `TO_END` seconds. */
export async function within(promise, what) {
  let timer;
  try {
    return await Promise.race([promise, new Promise((_, fail) => { timer = setTimeout(() => fail(new Error(`${what} did not come within ${TO_END} seconds`)), TO_END * 1000); })]);
  } finally {
    clearTimeout(timer);
  }
}

/** Waits until a browser and all that it started have ended, for at most `TO_END` seconds. Says whether they have. */
export const hasEnded = (browser) => within(browser.gone.then(() => true), "the browser's end").catch(() => false);

/** Kills a browser, and fails where it or something that it started is still there after `TO_END` seconds. */
export async function killed(browser) {
  browser.kill("SIGKILL");
  if (await hasEnded(browser)) return;
  const left = browsers.leftOf(browser), which = left && ` Of what it started there still runs: ${left.join(", ") || "nothing"}.`;
  assert.fail(`the browser, or something that it started, had not ended ${TO_END} seconds after it was killed.${which ?? ""}`);
}

class Page {
  #files; #said; #steps; #visit = 0; #browser = null; #how = null; #log = null; #began = 0;

  constructor(files, server, port, said, steps, secure) {
    this.server = server;
    this.address = `${secure ? "https" : "http"}://127.0.0.1:${port}/`;
    this.files = files;
    [this.#files, this.#said, this.#steps] = [files, said, steps];
  }

  /** A browser with the page while `does` runs, which is killed at the end, or `gently` asked to end. What it writes goes into `log`, or else into browser-<number of the visit>.log beside the profile.
   * @param start starts another browser than Chromium */
  async visit(profile, does, { log, gently = false, start = (...given) => browsers.start(browsers.program(), ...given) } = {}) {
    const number = (this.#visit += 1);
    this.#files["tells.js"] = `const VISIT = ${number};\n${TELLS}`;
    this.#log = log ?? join(dirname(profile), `browser-${number}.log`);
    const writes = openSync(this.#log, "w");
    this.#began = performance.now();
    let browser;
    try {
      browser = start(profile, this.address, { log: writes });
    } finally {
      closeSync(writes);
    }
    [this.#browser, this.#how] = [browser, null];
    void browser.ended.then((how) => {
      if (this.#browser === browser) this.#how = how;
      this.#said.put({ kind: "ended", visit: number });
    });
    let hung = false;
    try {
      return await does(browser);
    } finally {
      if (gently) {
        browser.kill();
        hung = !(await hasEnded(browser));
      }
      await killed(browser);
      if (hung) assert.fail(`Visit ${number}: the browser did not end within ${TO_END} seconds after it was asked to`);
    }
  }

  /** The page's next answer: the address that it went to, and what it holds. Fails the test when none comes within so many seconds. */
  async get(seconds = LIMIT) {
    const end = performance.now() + seconds * 1000;
    for (;;) {
      const { kind, where, what, visit } = await this.#said.next(Math.max(0, end - performance.now()) / 1000, () => this.#failure(`the page gave no answer within ${seconds} seconds.`));
      if (kind === "answer") {
        if (where === "/failed") throw new Error(this.#failure(`the page failed: ${what}`));
        return { where, what };
      }
      if (visit === this.#visit) throw new Error(this.#failure(kind === "ended" ? "the browser ended before the page's answer." : `nobody in the page caught this: ${what}`)); // and not a late word of the visit before
    }
  }

  #failure(why) {
    const since = (at) => ((at - this.#began) / 1000).toFixed(1), lines = [`Visit ${this.#visit}: ${why}`];
    const steps = this.#steps.filter(({ visit }) => visit === this.#visit).sort((one, other) => one.number - other.number), last = steps.at(-1);
    if (last) {
      lines.push(`Its last step: ${last.what} (number ${last.number}, ${since(last.at)} s after the browser's start)`);
      if (steps.length > 1) lines.push("Before it:", ...steps.slice(-1 - BEFORE, -1).map(({ at, what }) => `  ${since(at)} s ${what}`));
    } else {
      lines.push("It told no step.");
    }
    lines.push(this.#how === null ? `The browser: still ran, ${since(performance.now())} s after its start` : `The browser: ended with ${this.#how}`);
    const wrote = readFileSync(this.#log, "utf8").trim();
    lines.push(wrote ? `The end of what it wrote, from ${basename(this.#log)}:\n${wrote.slice(-END)}` : "It wrote nothing.");
    return lines.join("\n");
  }
}

/** Gives these files out on this computer, at one address for all visits, since what a browser keeps belongs to it. A file that is changed in `files` is given out changed.
 * @param how what `serverOf` takes besides: `secure`, a certificate and its key (certificate.mjs) for a page at https, and `policies` */
export async function givenOut(t, files, how = {}) {
  const said = new Told(), steps = [];
  const server = serverOf(files, async (asked, answer) => {
    const body = await bodyOf(asked);
    if (body === null) return;
    const what = JSON.parse(body.toString("utf8"));
    if (asked.url === "/step") steps.push({ ...what, at: performance.now() });
    else if (asked.url === "/uncaught") said.put({ kind: "uncaught", ...what });
    else said.put({ kind: "answer", where: asked.url, what }); // before the answer, so that nothing that was confirmed is missed
    answered(answer, 204);
  }, how);
  const port = await listening(server);
  afterwards(t, () => closed(server));
  return new Page(files, server, port, said, steps, how.secure);
}

/** What the script on the page told in one visit, given out with these files. */
export async function played(t, files, folder, seconds = LIMIT, how = {}) {
  const page = await givenOut(t, files);
  const { where, what } = await page.visit(join(folder, "profile"), () => page.get(seconds), { gently: true, ...how });
  assert.equal(where, "/told", JSON.stringify(what));
  return what;
}
