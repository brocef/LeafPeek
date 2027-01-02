// By hand, on a computer with nothing else to do: what a large database of a plugin takes, in a browser with LeafPeek's whole reader and with Node as in `leafpeek run`: how long it opens, how long one visit to a shop takes to go over and how long
// the reader stands still for it, the memory, and the same on a processor that the browser slows down four times. The limits are those of the work item "The plugin kit has a database", spec, section 8.
//
//     npm ci, npm run build, npm run build:kit
//     caffeinate -i node tests/browser/measure/database.mjs               all, three runs of each. It says at its end how long it took
//     node tests/browser/measure/database.mjs --runs 1 --only 14          one run with one size, only to see that the script works
//     node tests/browser/measure/database.mjs --in Chromium,Node          some of Chromium, slowed, Firefox, WebKit, Node
//
// On a Mac that others work on, through the lock: lockf -k /tmp/mac-heavy-tests.lock caffeinate -i node tests/browser/measure/database.mjs
//
// It builds LeafPeek's reader and SQLite's program first. On Windows that needs LLVM (CONTRIBUTING.md, "Building the reader for web pages"), and there is no WebKit. No window opens. The browsers get new and empty profiles, and the data are
// made up. With Node the whole file is written anew each time: three runs write some 10 GB where the disk cannot share what two files have in common, as on Windows.
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { cpus, loadavg, release, tmpdir, totalmem } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { parseArgs } from "node:util";
import { manifestOf } from "@leafpeek/plugin-kit/running";
import * as browsers from "../../../tools/browser.mjs";
import { Stop, TREE } from "../../../tools/program-parts.mjs";
import { policyOf } from "../../../tools/reader-page.mjs";
import { madeDatabase, PAGE } from "../../made-database.mjs";
import { OTHERS, WHOLE_CHROMIUM, without } from "../other-browsers.mjs";
import { filesOf, givenOut, noLibrary, noReader, pageWith, reader, scripts } from "../page.mjs";
import { Asks } from "./devtools.mjs";
import { median, of100 } from "./gate-parts.mjs";
import { TABLES, visit } from "./visits.mjs";

const SIZES = [14, 120, 179], MB = 1_000_000, WAYS = ["Chromium", "slowed", "Firefox", "WebKit", "Node"];
const [VISITS, WITH_NODE] = [100, 10]; // with Node each is the whole file once more
const ANEW = 100; // MB: LeafPeek starts the plugin of a file as large as this anew after a change of every row, since SQLite then has as much beside it
const LIMITS = { open: 2000, over: 50, reader: 20, memory: 400 }, FINDING = { usual: 5000, slowed: 20_000 }; // the first three for 120 MB, on the Mac
const [QUIET, PATIENCE] = [4, 120_000]; // the load at which a run begins, and for how long it is waited for, in milliseconds
const LIMIT = 600; // seconds for one step of the page

const say = (line = "") => process.stdout.write(`${line}\n`), own = (name) => readFileSync(new URL(name, import.meta.url)), isWindows = process.platform === "win32";

/** `Math.around` has what a plugin does not get: a clock that is the same in the page, in all workers and in Node, and with Node the memory after it has cleared up: all that the system counts for it, also what it has given back and nobody else wanted yet, and what is in use of it. */
const IN_WORKER = `{ const { timeOrigin } = performance, now = performance.now.bind(performance); Math.around = { now: () => timeOrigin + now() }; }\n`;
const IN_NODE = `const { memoryUsage } = process, { timeOrigin } = performance, now = performance.now.bind(performance); Math.around = { now: () => timeOrigin + now(), memory: () => { gc(); const { rss, heapUsed, external } = memoryUsage(); return { plugin: rss, used: heapUsed + external }; } };`;

/** Opens the database while it starts, and does the rest at a click. Each visit waits until LeafPeek has the one before. */
const PLUGIN = `/* leafpeek-plugin
name: records
title: Made-up records
version: 1.0.0
kit: 1
reads: []
database: true
*/
const visit = ${visit};
export default async ({ database, draw, data, clicked }) => {
  const { now, memory = () => null } = Math.around, told = {};
  draw(() => [{ type: "row", pieces: [{ button: "Visits", id: "visits" }, { button: "Rows", id: "rows" }] }]);
  data(() => told);
  const from = now(), db = await database.open("records.sqlite3");
  [told.open, told.size, told.memory] = [now() - from, db.size, memory()];
  const does = {
    async visits() {
      db.run(${JSON.stringify(TABLES)});
      await db.saved();
      const all = [];
      for (let id = 1; id <= (memory() === null ? ${VISITS} : ${WITH_NODE}); id += 1) {
        const before = now();
        db.whole(() => visit(db.change, id));
        const from = now();
        await db.saved();
        all.push([from, now(), from - before]);
      }
      [told.visits, told.memory] = [all, memory()];
    },
    async rows() {
      const from = now();
      db.change("update offers set price = price + 1");
      const then = now();
      await db.saved();
      [told.rows, told.memory] = [{ change: then - from, over: now() - then }, memory()];
    },
  };
  clicked((id) => { does[id]().catch((error) => { told.failed = String(error?.stack ?? error); }); });
};
`;

/** Does this with a folder of its own, which goes again, and with what test files call `t`: what is asked for by it is done at the end, the last one first. */
async function apart(does) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-database-")), later = [];
  try {
    return await does(folder, { after: (one) => later.push(one) });
  } finally {
    for (const one of later.reverse()) await one();
    rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
  }
}

const debugged = (profile, address, { log }) => browsers.start(WHOLE_CHROMIUM.program, profile, address, { log, more: ["--remote-debugging-port=0"] });

/** The page itself may run SQLite's program, which it does where it is slowed down. All else is as LeafPeek's. */
const policies = (...given) => policyOf(...given)?.replace("script-src 'self';", "script-src 'self' 'wasm-unsafe-eval';") ?? null;

async function inBrowser(browser, size, laid, slowed) {
  const isChromium = browser.name === "Chromium", large = size >= ANEW;
  const what = (more) => JSON.stringify({ waits: isChromium, large, visits: VISITS, ...more });
  return apart(async (folder, t) => {
    const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), "database-worker.js": own("database-worker.js"), ...filesOf("lib/"), "records.js": PLUGIN, "plugins.json": '{"ours": ["records.js"], "files": []}' };
    its["plugin-database.js"] = `${IN_WORKER}${its["plugin-database.js"]}`;
    const page = await givenOut(t, { "index.html": pageWith("/page.js", '<body><script src="/tells.js"></script>'), "page.js": own("database-page.js"), laid, "what.json": what({ lays: !slowed, slowed }), ...filesOf("lib/"),
      "plugin-store.mjs": readFileSync(join(TREE, "tests", "plugin-store.mjs")), "visits.mjs": own("visits.mjs"), "plugin-store.wasm": its["plugin-store.wasm"],
      ...Object.fromEntries(Object.entries(its).map(([name, data]) => [`reader/1-0/${name}`, data])) }, { policies });
    const profile = join(folder, "profile"), start = browser.start(browser.program);
    if (!slowed) {
      const { where, what: why } = await page.visit(profile, () => page.get(LIMIT), { gently: true, start });
      if (where !== "/told") throw new Error(JSON.stringify(why));
      page.files["what.json"] = what({});
    }
    return page.visit(profile, async () => {
      const memory = {};
      let asks, session;
      try {
        for (;;) {
          const { where, what } = await page.get(LIMIT);
          if (where === "/told") return { ...what, memory };
          if (!isChromium) continue;
          if (!asks) {
            asks = await Asks.of(profile);
            const { targetId } = (await asks.ask("Target.getTargets")).targetInfos.find(({ type, url }) => type === "page" && url.startsWith(page.address));
            session = (await asks.ask("Target.attachToTarget", { targetId, flatten: true })).sessionId;
          }
          if (slowed) await asks.ask("Emulation.setCPUThrottlingRate", { rate: 4 }, session);
          else {
            await asks.clears();
            await asks.clearsPage(session);
            const { page: reads, plugins } = await asks.memory(session);
            if (plugins.shared) throw new Error("the plugin ran in the page's own process, so its memory cannot be told apart");
            memory[where.slice(1)] = { plugin: plugins.size, reader: reads.size };
          }
          await asks.ask("Runtime.evaluate", { expression: "go()" }, session);
        }
      } finally {
        asks?.close();
      }
    }, { start: isChromium ? debugged : start });
  });
}

/** The plugin's program as LeafPeek starts it, with its file in a folder on the disk. */
async function withNode(size, laid) {
  return apart(async (folder) => {
    const file = join(folder, "records.js"), data = join(folder, "data"), log = [];
    writeFileSync(file, PLUGIN);
    mkdirSync(data);
    writeFileSync(join(data, "records.sqlite3"), laid);
    const given = { file, events: [], reads: [], local_settings: [], database: true, room_for_databases: 180 * MB, tables: [], tables_folder: folder, manifest: createHash("sha256").update(manifestOf(PLUGIN)).digest("hex") };
    const child = spawn(process.execPath, ["--expose-gc", `--import=data:text/javascript,${encodeURIComponent(IN_NODE)}`, join(TREE, "web", "plugin-kit", "built", "node.mjs"), JSON.stringify(given)], { stdio: "pipe", timeout: LIMIT * 1000, killSignal: "SIGKILL", windowsHide: true });
    const closes = once(child, "close");
    createInterface({ input: child.stderr }).on("line", (line) => log.push(line));
    const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator](), says = (message) => child.stdin.write(`${JSON.stringify(message)}\n`);
    /** Asks for a drawing after another until the plugin says this. Each waits for the one before. */
    const until = async (is) => {
      for (;;) {
        says({ type: "state", time: 0, picture_time: 0, new_picture_time: 0, values: {}, areas: {}, scale: 1, text_size: 1, unread: [] });
        const { value, done } = await lines.next(), its = done ? null : JSON.parse(value).data;
        if (done || its?.failed || (its === null && log.length > 0)) throw new Error(`with Node: ${its?.failed ?? log.join("\n")}`);
        if (its && is(its)) return its;
      }
    };
    try {
      says({ type: "hello", protocol: 1, leafpeek: "0.5.0", data_folder: data, settings: {} });
      const opened = await until(({ open }) => open !== undefined);
      says({ type: "click", id: "visits" });
      const visited = await until(({ visits }) => visits !== undefined);
      says({ type: "click", id: "rows" });
      const changed = await until(({ rows }) => rows !== undefined);
      says({ type: "goodbye" });
      if ((await closes)[0] !== 0) throw new Error(`with Node, at its end: ${log.join("\n")}`);
      return { open: opened.open, rows: changed.rows, again: null, visits: visited.visits.map(([from, to, change]) => ({ change, over: to - from, reader: [] })),
        memory: Object.fromEntries([["opened", opened], ["visited", visited], ["changed", changed]].map(([name, { memory }]) => [name, { plugin: memory.plugin / 1024 / 1024, used: memory.used / 1024 / 1024 }])) };
    } finally {
      child.kill("SIGKILL");
      await closes;
    }
  });
}

/** Waits until the computer has little to do. Nothing tells of it, so it is looked at every five seconds. */
async function quiet(patience) {
  for (const end = performance.now() + patience; !isWindows && loadavg()[0] >= QUIET && performance.now() < end;) await new Promise((settle) => { setTimeout(settle, 5000); });
  return isWindows ? null : loadavg()[0];
}

/** The smallest and the largest of the runs. */
function span(values, digits = 0) {
  const [least, most] = [Math.min(...values), Math.max(...values)].map((value) => value.toFixed(digits));
  return least === most ? least : `${least} to ${most}`;
}

const sum = (list) => list.reduce((all, one) => all + one, 0);
/** What is written down of the runs of one way with one size: [words, its values, a limit for 120 MB, or for the memory with any size, a limit above which it is a finding with any size]. */
function rows(way, runs) {
  if (way === "slowed") return [["opening, ms", runs.map(({ open }) => open), undefined, FINDING.slowed], ["the look for one visit with its bytes, ms, middle", runs.map(({ looks }) => median(looks))], ["the same, 95 of 100", runs.map(({ looks }) => of100(looks, 95))]];
  const of = (many, what) => runs.map(({ visits }) => of100(visits.map(what), many)), last = way === "Node" ? ["longest", 100] : ["95 of 100", 95];
  const all = [["opening, ms", runs.map(({ open }) => open), LIMITS.open, FINDING.usual], ["one visit's own changes, ms, middle", of(50, ({ change }) => change)],
    [`one visit ${way === "Node" ? "written to the disk" : "handed over"}, ms, middle`, of(50, ({ over }) => over)], [`the same, ${last[0]}`, of(last[1], ({ over }) => over), way === "Node" ? undefined : LIMITS.over]];
  if (way !== "Node") all.push(["the reader stands still for it at a time, ms, 95 of 100", of(95, ({ reader }) => Math.max(...reader)), LIMITS.reader], ["the same, all its steps together, 95 of 100", of(95, ({ reader }) => sum(reader)), LIMITS.reader]);
  if (way !== "Node") all.push(["the reader's longest pause meanwhile, while no picture comes, ms", runs.map(({ held }) => held)]);
  all.push(["every row changed, ms", runs.map(({ rows }) => rows.change)], [way === "Node" ? "written to the disk, ms" : "handed over, ms", runs.map(({ rows }) => rows.over)]);
  if (runs[0].again !== null) all.push(["opening after its new start, ms", runs.map(({ again }) => again), undefined, FINDING.usual]);
  for (const [name, words] of [["opened", "opened"], ["visited", "after the visits"], ["changed", "after a change of every row"], ["anew", "after its new start"]]) {
    if (!runs[0].memory[name]) continue;
    all.push([`memory, MB: the plugin, ${words}`, runs.map(({ memory }) => memory[name].plugin), name === "opened" || name === "visited" ? LIMITS.memory : undefined]);
    if (way === "Node") all.push([`memory, MB: of it in use, ${words}`, runs.map(({ memory }) => memory[name].used)]);
    else all.push([`memory, MB: the page with the reader, ${words}`, runs.map(({ memory }) => memory[name].reader)]);
  }
  return all;
}

async function main() {
  const { values } = parseArgs({ options: { runs: { type: "string", default: "3" }, only: { type: "string" }, in: { type: "string" } } });
  const many = Number(values.runs), sizes = SIZES.filter((size) => !values.only || values.only.split(",").includes(String(size))), ways = WAYS.filter((way) => !values.in || values.in.split(",").includes(way));
  if (!Number.isSafeInteger(many) || many < 1 || sizes.length === 0 || ways.length === 0) throw new Stop(`--runs takes a number, --only some of ${SIZES.join(", ")}, and --in some of ${WAYS.join(", ")}.`);
  const why = noLibrary() || noReader();
  if (why) throw new Stop(why);
  const byName = { Chromium: WHOLE_CHROMIUM, slowed: WHOLE_CHROMIUM, ...Object.fromEntries(OTHERS.map((one) => [one.name, one])) }, began = performance.now();
  say(`${cpus()[0].model.trim()}, ${cpus().length} cores, ${Math.round(totalmem() / 1024 ** 3)} GB, ${process.platform} ${release()}, Node ${process.versions.node}, ${new Date().toISOString()}. ${WHOLE_CHROMIUM.program ?? ""}`);
  const made = new Map(sizes.map((size) => [size, madeDatabase(Math.round((size * MB) / PAGE))])), found = new Map(), loads = [];
  for (let run = 1; run <= many; run += 1) {
    for (const way of ways) {
      const not = way === "Node" ? false : without(byName[way]);
      if (not) { if (run === 1) say(`Left out: ${way}. ${not}`); continue; }
      for (const size of sizes) {
        const load = await quiet(many === 1 ? 0 : PATIENCE), its = way === "Node" ? await withNode(size, made.get(size)) : await inBrowser(byName[way], size, made.get(size), way === "slowed");
        if (its.visits?.some(({ reader }) => way !== "Node" && reader.length === 0)) throw new Error(`${way}, ${size} MB: of a hand-over the reader did nothing that was seen, so its clock is wrong`);
        loads.push(load);
        found.set(`${way} ${size}`, [...(found.get(`${way} ${size}`) ?? []), its]);
        say(`run ${run}, ${way}, ${size} MB: opened in ${its.open.toFixed(0)} ms${load === null ? "" : `, load before it ${load.toFixed(1)}${load >= QUIET ? " (NOT QUIET)" : ""}`}`);
      }
    }
  }
  const missed = [];
  for (const way of ways) {
    const all = sizes.filter((size) => found.has(`${way} ${size}`)).map((size) => [size, rows(way, found.get(`${way} ${size}`))]);
    if (all.length === 0) continue;
    say(`\n${way === "slowed" ? "Chromium, slowed down four times, SQLite's part alone, in the page" : way}\n\n| | ${all.map(([size]) => `${size} MB`).join(" | ")} |\n|---|${all.map(() => "---|").join("")}`);
    for (const words of new Set(all.flatMap(([, its]) => its.map(([words]) => words)))) {
      say(`| ${words} | ${all.map(([size, its]) => {
        const [, values, limit, finding] = its.find(([one]) => one === words) ?? [];
        if (!values) return "";
        const most = Math.max(...values), over = ((size === 120 || limit === LIMITS.memory) && limit !== undefined && most > limit && limit) || (finding !== undefined && most > finding && finding);
        if (over) missed.push(`${way}, ${size} MB: ${words}: ${most.toFixed(1)}, and the limit is ${over}`);
        return `${span(values, most < 100 ? 1 : 0)}${over ? " **(above)**" : ""}`;
      }).join(" | ")} |`);
    }
  }
  say(`\n${missed.length === 0 ? "Every limit that was looked at is held." : `NOT HELD:\n${missed.join("\n")}`}`);
  say(`${many} run${many === 1 ? "" : "s"} each, in ${((performance.now() - began) / 60_000).toFixed(1)} minutes.${isWindows ? "" : ` Load before a run: ${span(loads, 1)}; now ${loadavg()[0].toFixed(1)}.`}`);
}

try {
  await main();
} catch (error) {
  if (!(error instanceof Stop) && !error.code?.startsWith("ERR_PARSE_ARGS")) throw error;
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
}
