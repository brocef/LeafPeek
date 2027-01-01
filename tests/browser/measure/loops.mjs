// By hand, on a Mac: how long an endless loop in WebAssembly or JavaScript goes on after the frame of its plugin was removed, by the use of the processor. The numbers stand in the work item "The plugin kit has a database".
//
//     lockf -k /tmp/mac-heavy-tests.lock node tests/browser/measure/loops.mjs [--in=WebAssembly|JavaScript] [--only=2,9] [--rounds=1] [--then=tab|reload|all|anew] [Chromium] [Firefox] [WebKit]
//
// The frame is LeafPeek's own, and a worker in it makes a second one, as the guard makes the plugin's. For WebAssembly its policy allows that; for JavaScript it is the product's, unchanged. A second frame with a worker that rests stays, as other
// plugins do: a browser may run both in one process, and then it cannot end the loop by ending that process. Of each browser up to four loops run side by side, each in a browser of its own, and that three times.
//
// With `--then` the frame is removed, and 5 seconds later the tab is closed, or the page loaded anew, or all frames are removed, or that and a new one is made at once, as when LeafPeek's reader starts anew. The time then counts from there.
//
// It looks at programs that it started, and ends no others: each browser's own number, those whose parent is known, and those with this measurement's own folder in their command. WebKit's helpers are started by the system and have no
// such parent, so WebKit runs from a copy in that folder. A second small program ends them all once this one is gone, in whatever way that was.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { cpus, loadavg, tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as pause } from "node:timers/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import { FRAME, framePolicy, pluginFiles } from "../../../tools/plugin-files.mjs";
import { start } from "../../../tools/browser.mjs";
import { listening } from "../../../tools/reader-page.mjs";
import { OTHERS, WHOLE_CHROMIUM } from "../other-browsers.mjs";

const LONGEST = 60, LIMIT = 45; // seconds after the frame is gone, and those that the spec allows
const EVERY = 250; // milliseconds between two looks. Nothing tells of the end of a loop, so the processor's time has to be asked for
const QUIET = 3; // seconds without a busy program after which a loop counts as ended
const BUSY = 0.5; // of one core, for one program
const AT_ONCE = 4; // loops side by side
const BEFORE_THEN = 5; // seconds between the frame's end and what `--then` names
const TO_BEGIN = 30; // seconds until a browser has the page and its loop runs

// The programs

/** All that run: number, parent, when it began, seconds of the processor, command. */
function running() {
  const { stdout, status } = spawnSync("/bin/ps", ["-Awwo", "pid=,ppid=,lstart=,time=,command="], { encoding: "utf8", env: { LC_ALL: "C" }, maxBuffer: 1e8 });
  if (status !== 0) throw new Error("ps did not answer");
  return stdout.split("\n").map((line) => /^\s*(\d+)\s+(\d+)\s+(\w+ +\w+ +\d+ [\d:]+ \d+)\s+(?:(\d+):)?(\d+):([\d.]+)\s+(.*)$/.exec(line)).filter(Boolean)
    .map(([, pid, parent, began, hours, minutes, seconds, command]) => ({ pid: Number(pid), parent: Number(parent), id: `${pid} ${began}`, used: 3600 * Number(hours ?? 0) + 60 * Number(minutes) + Number(seconds), command }));
}

/** Those among them that belong to a browser of ours. `known` holds each by its number and when it began, since a number can be another program's later. */
function ours(known, mark) {
  const all = running(), found = new Map(all.filter(({ id, command }) => known.has(id) || command.includes(mark)).map((one) => [one.pid, one]));
  for (let before = -1; before !== found.size;) {
    before = found.size;
    for (const one of all) if (found.has(one.parent)) found.set(one.pid, one);
  }
  for (const { id } of found.values()) known.add(id);
  return [...found.values()];
}

/** Ends them all. Gives back those that are still there after 10 seconds. */
async function end(known, mark) {
  for (let tries = 0; ; tries += 1) {
    const left = ours(known, mark);
    if (left.length === 0 || tries === 100) return left;
    for (const { pid } of left) {
      try {
        process.kill(pid, "SIGKILL");
      } catch (error) {
        if (error.code !== "ESRCH") throw error; // it has just ended
      }
    }
    await pause(100);
  }
}

/** The second program: is told of each browser on its standard input, and begins when that closes. */
async function watches() {
  for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(signal, () => undefined);
  const known = new Set();
  let folder = null;
  for await (const line of createInterface({ input: process.stdin })) {
    const told = JSON.parse(line);
    if (told.folder) folder = told.folder;
    else known.add(told.id);
  }
  if (folder === null) return;
  const left = await end(known, basename(folder));
  rmSync(folder, { recursive: true, force: true, maxRetries: 5 });
  process.stdout.on("error", () => undefined); // nobody may be there to read it
  if (left.length) process.stdout.write(`still there: ${left.map(({ pid, command }) => `${pid} ${command}`).join("; ")}\n`);
}

// The loops in WebAssembly

const number = (value) => { // as WebAssembly writes a whole number with a sign
  const bytes = [];
  for (;;) {
    const low = value & 0x7f;
    value >>= 7;
    if ((value === 0 && !(low & 0x40)) || (value === -1 && low & 0x40)) return [...bytes, low];
    bytes.push(low | 0x80);
  }
};
const size = (value) => (value < 0x80 ? [value] : [(value & 0x7f) | 0x80, ...size(value >>> 7)]);
const part = (kind, bytes) => [kind, ...size(bytes.length), ...bytes];
/** A program with one function, `run`, and 512 MB. */
function program(code) {
  const body = [1, 1, 0x7f, ...code, 0x0b]; // one variable, a whole number
  return [0, 0x61, 0x73, 0x6d, 1, 0, 0, 0, ...part(1, [1, 0x60, 0, 0]), ...part(3, [1, 0]), ...part(5, [1, 0, ...size(8192)]), ...part(7, [1, 3, 0x72, 0x75, 0x6e, 0, 0]), ...part(10, [1, ...size(body.length), ...body])];
}
const endless = (code) => [0x03, 0x40, ...code, 0x0c, 0, 0x0b];
const FILL = [0x41, 0, 0x41, 1, 0x41, ...number(0x20000000), 0xfc, 0x0b, 0]; // all 512 MB
const WEB_ASSEMBLY = {
  "a plain loop": program(endless([])),
  "writes to memory": program(endless([0x20, 0, 0x20, 0, 0x36, 2, 0, 0x20, 0, 0x41, 4, 0x6a, 0x41, ...number(0x1ffffffc), 0x71, 0x21, 0])),
  "long memory.fill, in a loop": program(endless(FILL)),
  // No loop, and so no place at which a browser looks whether it is to stop: each takes some 10 to 20 ms
  "long memory.fill, 20,000 in a row": program(Array(20_000).fill(FILL).flat()),
};

// The loops in JavaScript: what is made before, and what then goes on. Only what the language itself has, which every plugin keeps (web/plugin-kit/src/shut-in/take-away.ts)

const HALF_A_GB = "const a = new Uint8Array(2 ** 29);", NUMBERS = "const a = Array.from({ length: 3e7 }, (_, at) => (at * 7919) % 30000001);";
const JAVASCRIPT = {
  "Uint8Array.fill of 512 MB, in a loop": [HALF_A_GB, "for (;;) a.fill(1);"],
  "Uint8Array.fill of 512 MB, 20,000 in a row": [HALF_A_GB, "a.fill(1);".repeat(20_000)],
  "copyWithin of 512 MB, in a loop": [HALF_A_GB, "for (;;) a.copyWithin(0, 1);"],
  "copyWithin of 512 MB, 20,000 in a row": [HALF_A_GB, "a.copyWithin(0, 1);".repeat(20_000)],
  "Array.sort of 30 million numbers, in a loop": [NUMBERS, "for (;;) a.slice().sort();"],
  "Array.join of 30 million numbers, in a loop": [NUMBERS, "for (;;) a.join();"],
  "a regular expression that goes back for ever": ['const a = "a".repeat(60) + "b";', "/^(a+)+$/.test(a);"],
  "JSON.stringify of 30 million numbers, in a loop": [NUMBERS, "for (;;) JSON.stringify(a);"],
  // One call alone. The text has the end of what is looked for at every place, and its beginning at none
  "indexOf of 1 million letters in 268 million, once": ['const a = "a".repeat(2 ** 28), b = "b" + "a".repeat(1e6);', "a.indexOf(b);"],
  "Float64Array.sort of 512 MB, in a loop": ["const a = new Float64Array(2 ** 26).map((_, at) => (at * 7919) % 67108859);", "for (;;) a.slice().sort();"],
  "Array.lastIndexOf on what says it is 2^53 - 1 long, once": ["const a = { length: 2 ** 53 - 1 };", "Array.prototype.lastIndexOf.call(a, 1);"],
};

// The page

const inJavaScript = ([before, does]) => `${before} postMessage("begins"); ${does} postMessage("has come to its end");`;
const plugin = (loop) => (typeof loop?.[0] === "string" ? inJavaScript(loop) : inWebAssembly(loop));
const inWebAssembly = (bytes) => (bytes ? `WebAssembly.instantiate(new Uint8Array([${bytes}])).then(({ instance }) => { postMessage("begins"); instance.exports.run(); postMessage("has come to its end"); }, (error) => postMessage(String(error)));` : 'postMessage("begins");');
const guard = (bytes) => `onmessage = ({ ports: [port] }) => {
  const worker = new Worker(URL.createObjectURL(new Blob([${JSON.stringify(plugin(bytes))}])));
  worker.onmessage = ({ data }) => port.postMessage(data);
  worker.onerror = ({ message }) => port.postMessage(message);
};`;
const PAGE = `const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
const makes = (guard) => new Promise((settle) => {
  const frame = document.createElement("iframe"), { port1, port2 } = new MessageChannel();
  frame.setAttribute("sandbox", "allow-scripts");
  frame.hidden = true;
  frame.src = "/${FRAME}";
  port1.onmessage = ({ data }) => settle([frame, data]);
  addEventListener("message", ({ source, data }) => { if (source === frame.contentWindow && data === "ready") source.postMessage({ guard, plugin: null }, "*", [port2]); });
  document.body.append(frame);
});
const [rests, loops] = await (await fetch("/guards.json")).json();
const [resting, beside] = await makes(rests), [frame, said] = await makes(loops);
await tell("/begins", { beside, said, browser: navigator.userAgent }); // answered once the loop is to end
frame.remove();
await tell("/removed", null);
const then = await (await tell("/then", null)).text(); // answered when it is to happen, if at all
if (then === "tab") close();
if (then === "reload") location.reload();
if (then === "all" || then === "anew") resting.remove();
if (then === "anew") await makes(rests);`;
// Only a tab that a page opened can be closed by a page. The one that stays is a file, so of another site, as a player's other tabs are: Firefox keeps a program for each site, and ends it with its last tab
const opens = (address) => `<!doctype html><body><script>open("${address}tab", "", "noopener");</script>`;

/** One browser with one loop. How many seconds the loop went on after the frame was gone, 0 when the first look found it ended, or null when it had not ended in `LONGEST`. */
async function measured(browser, loop, { folder, mark, known, told }, name, then) {
  const widened = (text) => (typeof loop[0] === "string" ? text : text.replace(" blob:;", " blob: 'wasm-unsafe-eval';"));
  const frame = pluginFiles()[FRAME], policy = framePolicy(frame), allowed = widened(policy);
  if (allowed === policy && typeof loop[0] !== "string") throw new Error("the frame's policy has another form than this expects");
  // The policy stands in the file too
  const file = widened(String(frame)), heard = {}, came = Object.fromEntries(["begins", "removed", "then"].map((what) => [what, new Promise((settle) => { heard[what] = settle; })]));
  const answers = (answer, kind, text, more = {}) => answer.writeHead(200, { "Content-Type": kind, "Cache-Control": "no-store", ...more }).end(text);
  let loads = 0;
  const server = createServer(async (asked, answer) => {
    if (asked.url === `/${FRAME}`) return answers(answer, "text/html; charset=utf-8", file, { "Content-Security-Policy": allowed });
    if (asked.url === "/guards.json") return answers(answer, "application/json", JSON.stringify([guard(null), guard((loads += 1) === 1 ? loop : null)]));
    if (asked.url === "/page.js") return answers(answer, "text/javascript", PAGE);
    if (asked.method !== "POST") return answers(answer, "text/html; charset=utf-8", '<!doctype html><body><script type="module" src="/page.js"></script>');
    let text = "";
    for await (const some of asked) text += some;
    heard[asked.url.slice(1)]?.({ what: JSON.parse(text), goOn: (more = "") => answers(answer, "text/plain", more) });
  });
  const address = `http://127.0.0.1:${await listening(server)}/`, its = new Set();
  const profile = join(folder, name), first = then === "tab" ? pathToFileURL(join(folder, `${name}.html`)).href : address;
  if (then === "tab") writeFileSync(join(folder, `${name}.html`), opens(address));
  if (then === "tab" && browser.name === "Firefox") {
    mkdirSync(profile, { recursive: true });
    writeFileSync(join(profile, "prefs.js"), 'user_pref("dom.disable_open_during_load", false);\nuser_pref("dom.allow_scripts_to_close_windows", true);\n');
  }
  const child = then === "tab" && browser.name === "Chromium" ? start(browser.program, profile, first, { more: ["--disable-popup-blocking"] }) : browser.start(browser.program)(profile, first, {});
  try {
    const own = running().find(({ pid }) => pid === child.pid);
    if (!own) throw new Error("the browser did not start");
    its.add(own.id);
    told({ id: own.id });
    const before = new Map(), mine = `${mark}/${name}`;
    let at = performance.now(), busy = 0;
    /** The core that the busiest of its programs used since the last look. */
    const looks = async () => {
      await pause(EVERY);
      // Each WebKit has a copy of its own, and the others are told apart by their parents
      const now = performance.now(), all = ours(its, mine), seconds = (now - at) / 1000;
      for (const { id } of all) if (!known.has(id)) (known.add(id), told({ id }));
      busy = Math.max(0, ...all.map(({ id, used }) => (before.has(id) ? (used - before.get(id)) / seconds : 0)));
      for (const { id, used } of all) before.set(id, used);
      at = now;
      return all.length;
    };
    const late = pause(TO_BEGIN * 1000, null, { ref: false }).then(() => { throw new Error(`the page did not answer within ${TO_BEGIN} seconds`); });
    const { what: { beside, said, browser: agent }, goOn } = await Promise.race([came.begins, late]);
    if (beside !== "begins" || said !== "begins") throw new Error(`the loop did not begin: ${beside}, ${said}`);
    // It has to run before its end says anything: for a second in a row
    const until = performance.now() + TO_BEGIN * 1000;
    for (let inARow = 0; inARow < 4;) {
      await looks();
      inARow = busy >= BUSY ? inARow + 1 : 0;
      if (performance.now() > until) throw new Error("the loop used no processor");
    }
    const programs = before.size;
    goOn();
    const { goOn: asksOn } = await Promise.race([came.removed, pause(TO_BEGIN * 1000, null, { ref: false }).then(() => { throw new Error("the page did not remove the frame"); })]);
    let gone = performance.now();
    asksOn();
    if (then) {
      const { goOn: now } = await Promise.race([came.then, pause(TO_BEGIN * 1000, null, { ref: false }).then(() => { throw new Error("the page does not ask what comes then"); })]);
      while (performance.now() - gone < BEFORE_THEN * 1000) await looks();
      if (busy < BUSY) throw new Error("the loop had ended before");
      now(then);
      gone = performance.now();
    }
    const since = () => (at - gone) / 1000;
    let last = 0, there = programs;
    while (since() < LONGEST && since() - last < QUIET) {
      there = await looks();
      if (busy >= BUSY) last = since();
    }
    return { seconds: since() - last < QUIET ? null : last, there, agent };
  } finally {
    const left = await end(its, `${mark}/${name}`);
    server.closeAllConnections();
    server.close();
    if (left.length) throw new Error(`${left.length} of the browser's programs could not be ended`);
  }
}

async function measures(words) {
  const options = Object.fromEntries(words.filter((word) => word.startsWith("--")).map((word) => word.slice(2).split("="))), wanted = words.filter((word) => !word.startsWith("--")), { then } = options;
  const rounds = Number(options.rounds ?? 3), only = options.only?.split(",").map(Number), every = { WebAssembly: WEB_ASSEMBLY, JavaScript: JAVASCRIPT }[options.in ?? "WebAssembly"];
  if (!every || !(rounds > 0) || !["tab", "reload", "all", "anew", undefined].includes(then)) throw new Error("the words at the top of this file are the ones it knows");
  const loops = Object.entries(every).filter((_, at) => !only || only.includes(at + 1));
  if (process.platform !== "darwin") throw new Error("this runs on a Mac alone: it asks its ps for hundredths of a second");
  const second = spawn(process.execPath, [fileURLToPath(import.meta.url), "--watches"], { detached: true, stdio: ["pipe", "pipe", "inherit"] }), told = (what) => second.stdin.write(`${JSON.stringify(what)}\n`);
  let left = "";
  second.stdout.on("data", (some) => { left += some; });
  const over = new Promise((settle) => { second.once("exit", settle); });
  const folder = realpathSync(mkdtempSync(join(tmpdir(), "leafpeek-loops-"))), with_ = { folder, mark: basename(folder), known: new Set(), told };
  told({ folder });
  const load = () => loadavg().map((one) => one.toFixed(1)).join(" ");
  try {
    console.log(`${new Date().toISOString().slice(0, 10)}, ${cpus()[0].model}, ${cpus().length} cores, macOS ${spawnSync("/usr/bin/sw_vers", ["-productVersion"], { encoding: "utf8" }).stdout.trim()}, load ${load()}`);
    // The whole Chromium, which is what players have, and not the small one that never has a window
    const all = [WHOLE_CHROMIUM, ...OTHERS].filter(({ name }) => wanted.length === 0 || wanted.includes(name));
    for (const browser of all) {
      if (!browser.program) throw new Error(`there is no ${browser.name} on this computer`);
      const found = new Map(loops.map(([name]) => [name, []]));
      let agent = "";
      for (let round = 1; round <= rounds; round += 1) {
        for (let first = 0; first < loops.length; first += AT_ONCE) await Promise.all(loops.slice(first, first + AT_ONCE).map(async ([name, loop], at) => {
          const run = `${browser.name.replace(/\W+/g, "-")}-${round}-${first + at}`;
          let its = browser;
          if (browser.name === "WebKit") {
            const whole = browser.program.slice(0, browser.program.indexOf("/Playwright.app/")), copy = join(folder, `${run}-program`);
            if (spawnSync("/bin/cp", ["-Rc", whole, copy]).status !== 0) throw new Error("WebKit could not be copied"); // -c: the same blocks of the disk, so it takes no room
            its = { ...browser, program: join(copy, browser.program.slice(whole.length)) };
          }
          const { seconds, there, agent: said, error } = await measured(its, loop, with_, run, then).catch((error) => ({ error }));
          if (error) return void found.get(name).push(`not measured: ${error.message}`);
          agent = said;
          found.get(name).push(`${seconds === null ? `more than ${LONGEST}` : seconds === 0 ? "under 0.3" : seconds.toFixed(1)} s (${there} programs left)`);
          if (seconds === null || seconds > LIMIT) found.get(name).missed = true;
        }));
      }
      console.log(`\n${browser.name}, ${basename(dirname(browser.program.replace(/\/(chrome-|firefox\/|Playwright).*$/, "/x")))}: ${agent}`);
      for (const [name, times] of found) console.log(`  ${name}: ${times.join(", ")}${times.missed ? `   ABOVE ${LIMIT} s` : ""}`);
      console.log(`  load afterwards ${load()}`);
    }
  } finally {
    second.stdin.end();
    await over;
    if (left) console.log(left);
  }
}

if (process.argv[2] === "--watches") await watches();
else await measures(process.argv.slice(2));
