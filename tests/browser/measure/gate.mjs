// Measures whether LeafPeek's own plugins, written in TypeScript and shut in, are fast and small enough: "the gate" of the plugin kit
// (docs/work/2026-12-29-leafpeek-s-own-plugins-…/spec/spec.md, section 11). CONTRIBUTING.md, "Measuring the gate", says how to run it.
//
//     node tests/browser/measure/gate.mjs                       the recordings of LeafPeek's data folder
//     node tests/browser/measure/gate.mjs --recordings FOLDER   others: a recording, or a folder of them. Can be given several times
//     node tests/browser/measure/gate.mjs --plugin debugger     another plugin than Party Quester, by the name of its file in plugins/built/, or of its folder in plugins/ where no player has it yet
//     node tests/browser/measure/gate.mjs --memory              the memory alone, which needs no quiet computer
//     node tests/browser/measure/gate.mjs --times               the times alone, without the long runs for the memory
//     node tests/browser/measure/gate.mjs --trial               about three minutes, only to see that the script works
//
// It plays recorded pictures through the whole reader in a browser with a window that lies behind another one: without the plugin, with it, and with four copies of it. Until step 4d the base of Party Quester was its version in Rust, which is gone. The numbers of 31 December 2026 in the work item are against that one, so those of today are a little higher. It opens a browser of its own with a new
// profile, and touches no other. The pictures go to that browser alone, and the answer holds numbers and nothing that was read.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from "node:fs";
import { cpus, homedir, loadavg, release, tmpdir, totalmem } from "node:os";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import * as browsers from "../../../tools/browser.mjs";
import { Stop, TREE } from "../../../tools/program-parts.mjs";
import { filesOf, givenOut, noLibrary, pageWith, reader } from "../page.mjs";
import { BEGINS, EMPTY, FAULTS, KINDS, LONG, added, asksFor, kindsOf, kindsOfItems, median, named, of100, ofManifest, perPicture, planted, withClock } from "./gate-parts.mjs";

const FOLDER = "reader/1-0/";
const WARM = 10; // the first pictures of a run, in which the reader chooses its way to the pixels and the plugins load. They count for the first drawing alone
const START = 8; // pictures of a run that is only for the first drawing
/** Pictures of a run that is only for the memory, and after how many each it is counted. In the first ones it is counted as it runs, and the browser clears up by itself every two or three minutes at 5 pictures a second. In the last `cleared` ones it is asked to clear up before each count. */
const SPAN = { many: 2100, cleared: 600, every: 60 }, SHORT_SPAN = { many: 180, cleared: 60, every: 20 };
const AGAIN = 3; // refused runs of a whole measurement that are done once more. One more than that ends it
const MB = 1024 * 1024;
/** Those of the spec. The memory for one plugin was 40 until 31 December 2026: measured were 40.7, of which an empty plugin already takes 34.7, and it does not go on growing. So the owner allowed 45.
 * Since 1 January 2027 both limits of the memory hold for what is left after the browser has cleared up, in a browser freshly started (the owner agreed). Before, they held for the memory as it runs. */
const LIMITS = { work: 2, view: 20, own: 5, memory1: 45, memory4: 120, first: 300 };
const VARIANTS = {
  base: { copies: 0, words: "without it" },
  again: { copies: 0, words: "without it, a second time" },
  one: { copies: 1, words: "the plugin" },
  four: { copies: 4, words: "four of it" },
  empty: { copies: 1, words: "an empty plugin in its place" }, // only for its memory
  long: { copies: 1, words: "the plugin after a long session" }, // the same, and only for one that has sessions
};

const say = (line = "") => process.stdout.write(`${line}\n`);
const number = (value, digits = 1) => (Number.isFinite(value) ? value.toFixed(digits) : "none");

/** The recordings in these folders, each as a list of its pictures in their order. */
function recordingsIn(folders) {
  const found = [];
  for (const folder of folders) {
    if (!statSync(folder, { throwIfNoEntry: false })?.isDirectory()) throw new Stop(`There is no folder ${folder}. Name a recording, or a folder with recordings, by --recordings.`);
    const own = existsSync(join(folder, "recording.jsonl")) ? [folder] : readdirSync(folder).sort().map((name) => join(folder, name)).filter((path) => existsSync(join(path, "recording.jsonl")));
    for (const one of own) {
      const lines = readFileSync(join(one, "recording.jsonl"), "utf8").split("\n").filter(Boolean).flatMap((line) => { try { return [JSON.parse(line)]; } catch { return []; } }); // the last line of a recording that broke off can be half
      const named = lines.flatMap(({ type, file }) => (type === "frame" && typeof file === "string" && file.endsWith(".png") ? [join(one, file)] : []));
      const pictures = named.filter((path) => existsSync(path));
      if (pictures.length > 0) found.push({ pictures, missing: named.length - pictures.length });
    }
  }
  if (found.length === 0) throw new Stop(`There is no recording with pictures in ${folders.join(", ")}. A recording is a folder with a recording.jsonl and its pictures (docs/recordings.md).`);
  return found.sort((one, other) => other.pictures.length - one.pictures.length);
}

/** So many pictures of the longest recordings, a stretch in one piece of each: what a plugin does depends on what came before. */
function chosen(recordings, most, many) {
  const own = recordings.slice(0, many), each = Math.floor(most / own.length);
  return own.map(({ pictures }) => { const from = Math.floor(Math.max(0, pictures.length - each) / 2); return pictures.slice(from, from + each); });
}

/** Starts a browser with a window, whose DevTools this script can ask. */
const withWindow = (program) => (profile, address, { log }) => browsers.tied(program, [
  `--user-data-dir=${profile}`, "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-default-apps",
  "--use-mock-keychain", "--password-store=basic", "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--window-position=80,80", "--window-size=1000,700", "--enable-logging=stderr", address], log);

/** Asks the browser by its own port for DevTools, which listens on this computer alone. */
class Asks {
  #socket; #last = 0; #open = new Map(); #hears = new Set();

  static async of(profile, seconds = 30) {
    const file = join(profile, "DevToolsActivePort"), end = performance.now() + seconds * 1000;
    for (;;) {
      const [port, path] = existsSync(file) ? readFileSync(file, "utf8").split("\n") : [];
      if (path) {
        const its = new Asks();
        its.#socket = new WebSocket(`ws://127.0.0.1:${port}${path}`);
        await new Promise((settle, fail) => { its.#socket.onopen = settle; its.#socket.onerror = () => fail(new Error("the browser's DevTools gave no connection")); });
        its.#socket.onmessage = ({ data }) => its.#hear(JSON.parse(data));
        return its;
      }
      if (performance.now() > end) throw new Error(`the browser did not say within ${seconds} seconds where its DevTools are`);
      await new Promise((settle) => setTimeout(settle, 50)); // the browser writes a file, and nothing tells of it
    }
  }

  #hear({ id, result, error, method, params }) {
    if (method) return this.#hears.forEach((one) => one(method, params));
    const { settle, fail } = this.#open.get(id);
    this.#open.delete(id);
    if (error) fail(new Error(error.message));
    else settle(result);
  }

  ask(method, params = {}, sessionId) {
    const id = (this.#last += 1);
    return new Promise((settle, fail) => { this.#open.set(id, { settle, fail }); this.#socket.send(JSON.stringify({ id, method, params, ...(sessionId && { sessionId }) })); });
  }

  /** Has the browser clear up the JavaScript of each plugin's frame and of the workers in it, the guard and the plugin. Else a count tells mostly how long ago it last did so by itself. */
  async clears() {
    const workers = [], hear = (method, params) => { if (method === "Target.attachedToTarget" && params.targetInfo.type === "worker") workers.push(params.sessionId); };
    const findsIts = (session) => this.ask("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: false, flatten: true }, session);
    this.#hears.add(hear);
    const frames = [];
    for (const { type, url, targetId } of (await this.ask("Target.getTargets")).targetInfos) {
      if (type !== "iframe" || !url.endsWith("/plugin-frame.html")) continue;
      const { sessionId } = await this.ask("Target.attachToTarget", { targetId, flatten: true });
      frames.push(sessionId);
      await findsIts(sessionId);
    }
    for (let at = 0; at < workers.length; at += 1) await findsIts(workers[at]); // a worker in a worker is found by it, so the list grows meanwhile
    this.#hears.delete(hear);
    if (frames.length === 0 || workers.length < 2 * frames.length) throw new Error(`the browser showed ${workers.length} workers in ${frames.length} plugins' frames, and each has two: what was not cleared up would be counted`);
    for (const session of [...frames, ...workers]) await this.ask("HeapProfiler.collectGarbage", {}, session);
    for (const sessionId of frames) await this.ask("Target.detachFromTarget", { sessionId });
  }

  /** The memory of the page's process and of that in which the plugins run, as the browser's own Task Manager counts it: what each has for itself alone. */
  async memory(session) {
    const events = [];
    let over;
    const done = new Promise((settle) => (over = settle));
    const hear = (method, params) => { if (method === "Tracing.dataCollected") events.push(...params.value); else if (method === "Tracing.tracingComplete") over(); };
    this.#hears.add(hear);
    await this.ask("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["disabled-by-default-memory-infra", "blink.user_timing"], excludedCategories: ["*"], memoryDumpConfig: { triggers: [] } } });
    const { success } = await this.ask("Tracing.requestMemoryDump", { levelOfDetail: "detailed" });
    // The browser does not say which process is whose. So the page and each plugin's frame leave a mark, after the memory was counted
    const mark = (name, session) => this.ask("Runtime.evaluate", { expression: `performance.mark("${name}")` }, session);
    await mark("gate-page", session);
    for (const { type, url, targetId } of (await this.ask("Target.getTargets")).targetInfos) {
      if (type !== "iframe" || !url.endsWith("/plugin-frame.html")) continue;
      const { sessionId } = await this.ask("Target.attachToTarget", { targetId, flatten: true });
      await mark("gate-plugins", sessionId);
      await this.ask("Target.detachFromTarget", { sessionId });
    }
    // One more than there are plugins: a guard was started beside a silent one, and is in the numbers (web/library/src/reader/plugins/watch.ts)
    const { result: { value: frames } } = await this.ask("Runtime.evaluate", { expression: 'document.querySelectorAll("iframe").length', returnByValue: true }, session);
    await this.ask("Tracing.end");
    await done;
    this.#hears.delete(hear);
    if (!success) throw new Error("the browser did not say how much memory it uses");
    const marked = (mark) => new Set(events.filter(({ name }) => name === mark).map(({ pid }) => pid)), [page, plugins] = [marked("gate-page"), marked("gate-plugins")];
    const own = (of) => {
      let sum = 0;
      const parts = {};
      for (const { pid, args } of events) {
        if (!of.has(pid) || !args?.dumps) continue;
        sum += parseInt(args.dumps.process_totals?.private_footprint_bytes ?? "0", 16);
        for (const [name, { attrs }] of Object.entries(args.dumps.allocators ?? {})) {
          const part = ["malloc", "v8", "blink_gc", "partition_alloc"].find((one) => one === name);
          if (part && attrs?.size) parts[part] = (parts[part] ?? 0) + parseInt(attrs.size.value, 16) / MB;
        }
      }
      return { size: sum / MB, parts, processes: of.size, shared: [...of].some((pid) => of === plugins && page.has(pid)) };
    };
    return { page: own(page), plugins: own(plugins), frames };
  }
}

const row = ([limit, words, unit, value]) => ({ limit, words, unit, value, most: LIMITS[limit], holds: value <= LIMITS[limit] }); // a number that is missing holds nothing

/** The memory over a run. A count at one moment says little: it goes up with each picture and falls when the browser clears up. So the limit holds for the middle of all counts. */
function overTime(runs) {
  if (runs.length === 0) return { rows: [] };
  const of = (variant, cleared = true) => runs.find((run) => run.variant === variant)?.counts.filter((one) => one.cleared === cleared).map(({ plugins }) => plugins.size);
  const memory = (limit, words, variant) => ({ ...row([limit, words, "MB", median(of(variant))]), runs: median(of(variant, false)) }), all = ["empty", "one", "four", "long"];
  return {
    rows: [memory("memory1", "Memory for one plugin with the item table, after the browser has cleared up", "one"), memory("memory4", "The same for four plugins, with their guards", "four"),
      ...(of("long") ? [memory("memory1", `The same for one plugin after a long session, in which ${LONG.many} things of ${LONG.kinds} kinds were picked up`, "long")] : [])],
    counts: Object.fromEntries(all.map((variant) => [variant, of(variant)])), asItRuns: Object.fromEntries(all.map((variant) => [variant, of(variant, false)])),
    ownLong: runs.filter(({ variant }) => variant === "long").flatMap((run) => run.plugins.flat().filter(({ kind }) => kind === "state").map(({ took }) => took)),
  };
}

/** The numbers of the gate beside the memory, each with its limit. */
function counted(runs, starts, title) {
  const of = (variant) => runs.filter((run) => run.variant === variant), later = (run) => ({ ...run, looks: run.looks.filter((look) => look.number >= WARM) });
  const [base, again, one, four] = ["base", "again", "one", "four"].map((variant) => of(variant).map(later));
  const work = (look) => look.work, view = (look) => look.whole - look.began, reading = (look) => look.kinds.reading?.took ?? 0;
  const states = (some) => some.flatMap((run) => run.plugins.flat().filter(({ kind }) => kind === "state" || kind === "now"));
  const first = (variant) => starts.filter((run) => run.variant === variant).map((run) => run.firstView - run.began); // from these alone: in the others plugins can run beside
  const bases = first("base"), atTheEnd = (some) => median(some.map((run) => run.memory.plugins.size));
  const more = (some, what) => of100(added(some, base, what), 95);
  const rows = [
    ["work", "Added to the reader's own work for each picture, one plugin", "ms at 95 of 100", more(one, work)],
    ["work", "The same with four", "ms at 95 of 100", more(four, work)],
    ["view", "From the picture to the finished view, more than without it, one plugin", "ms at 95 of 100", more(one, view)],
    ["view", "The same with four", "ms at 95 of 100", more(four, view)],
    ["own", `${title}'s own time for each state, alone`, "ms at 95 of 100", of100(states(one).map(({ took }) => took), 95)],
    ["own", "The same beside three others", "ms at 95 of 100", of100(states(four).map(({ took }) => took), 95)],
    ["first", "Reading to the first drawing, more than without them, with four plugins", "ms, medians", median(first("four")) - median(bases)],
  ].map(row);
  const least = (list) => Math.min(...list), best = Object.fromEntries([["one", one], ["four", four], ["again", again]].map(([name, some]) => [name, of100(added(some, base, work, least), 95)]));
  const noise = { work: more(again, work), view: more(again, view) };
  for (const one of rows) if (!one.holds && one.value - noise[one.limit] <= one.most) one.verdict = "cannot be told";
  const spread = (list) => [50, 95, 99].map((many) => number(of100(list, many), 2)).join(" / ");
  const table = [["Without it", base], ["Without it, a second time", again], [title, one], ["Four of it", four]].map(([words, some]) => ({ words, work: spread([...perPicture(some, work).values()]), view: spread([...perPicture(some, view).values()]), read: spread([...perPicture(some, reading).values()]), rest: spread([...perPicture(some, (look) => look.work - reading(look)).values()]),
    late: some.flatMap((run) => run.looks).filter((look) => look.views > 1).length, page: number(median(some.map((run) => run.memory.page.size)), 0) }));
  const own = (part) => states(one).reduce((sum, state) => sum + state[part], 0) / states(one).length, all = states(one);
  const inside = { took: spread(all.map(({ took }) => took)), reads: own("reads"), writes: own("writes"), letters: own("letters"), answer: own("answer"), states: all.length, open: all.filter(({ open }) => open).length };
  const kinds = { base: kindsOf(base, base), one: kindsOf(one, base), four: kindsOf(four, base) };
  const times = { base: bases, one: first("one"), four: first("four") };
  return { rows, table, kinds, noise, best, inside, times, once: { one: atTheEnd(one), four: atTheEnd(four) }, parts: { one: one[0].memory.plugins, four: four[0].memory.plugins } };
}

function computer() {
  const [{ model }] = cpus();
  return `${model.trim()}, ${cpus().length} cores, ${Math.round(totalmem() / MB / 1024)} GB, ${{ darwin: "macOS", win32: "Windows" }[process.platform] ?? process.platform} (${release()})`;
}

function told({ rows, counts, asItRuns, ownLong, table, kinds, noise, best, inside, times, once, parts }, { browser, date, load, notes, title, beside }) {
  say(`\n${date}. ${browser}. ${computer()}.`);
  if (load) say(`Load average before and after: ${load}.`);
  notes.forEach((note) => say(note));
  say("\n| | Limit | Measured | |\n|---|---|---|---|");
  for (const { words, unit, value, most, holds, verdict, runs } of rows) say(`| ${words} | ${most} ${unit} | ${number(value, 2)}${runs === undefined ? "" : ` (${number(runs, 2)} as it runs)`} | ${holds ? "holds" : `**${verdict ?? "does not hold"}**`} |`);
  const over = (list) => `the middle ${number(median(list))}, the least ${number(Math.min(...list))}, **the highest ${number(Math.max(...list))}**, of ${list.length} counts (${list.map((one) => number(one, 0)).join(", ")})`;
  if (counts) {
    say("\nThe memory is that of the plugins' process, counted at even distances over one run for each row, in a browser freshly started. The limits hold for the middle after the browser was asked to clear up. Since 1 January 2027 it is counted so, and before it was counted as it runs: what lies between the two is garbage, which a player's computer really gives until the browser clears up by itself, every two or three minutes.\n\n| MB | After clearing up | As it runs |\n|---|---|---|");
    for (const [variant, words] of Object.entries({ one: "one plugin", four: "four", long: "one after a long session", empty: "an empty plugin without a table" })) if (counts[variant]) say(`| ${words} | ${over(counts[variant])} | ${over(asItRuns[variant])} |`);
  }
  if (counts?.long) say(`After that long session the plugin's own time for a state was ${number(median(ownLong), 2)} ms in the middle and ${number(of100(ownLong, 95), 2)} at 95 of 100.`);
  if (!table) return;
  if (!beside) say(`Counted once at the end of each of the other runs, as this script did before it counted over a run: one plugin ${number(once.one, 2)} MB, four ${number(once.four, 2)}, each the middle of all rounds.`);
  say(`\nLeafPeek without it against itself, which shows how exact the first two are: ${number(noise.work, 2)} ms and ${number(noise.view, 2)} ms. A number that is above its limit by no more than that cannot be told from it: more rounds are needed, or a quieter computer.`);
  say(`Of each picture's own work the quickest round in place of the middle one, which leaves out what interrupted it: one plugin ${number(best.one, 2)} ms more, four ${number(best.four, 2)}, LeafPeek without it against itself ${number(best.again, 2)}.`);
  say("\nFor each picture, in ms: the middle, 95 and 99 of 100.\n\n| | The reader's own work | Of it the reading of the picture | The rest, such as messages with plugins | From the picture to the finished view | Views that came a second time | The page's process |\n|---|---|---|---|---|---|---|");
  for (const { words, work, read, rest, view, late, page } of table) say(`| ${words} | ${work} | ${read} | ${rest} | ${view} | ${late} | ${page} MB |`);
  say("\nWhat the reader's own work consists of, in ms for each picture in the mean, and how often. \"Added\" is how much more than without it. The slowest are the twentieth of the pictures to which the most was added, from where the numbers at 95 of 100 above come." +
    `\n\n| | Without it | ${title} | Added | Added in the slowest | Four of it | Added | Added in the slowest |\n|---|---|---|---|---|---|---|---|`);
  const often = ({ took, calls }) => `${number(took, 2)} (${number(calls)} times)`, more = ({ added, most }) => `${number(added, 2)} | ${number(most, 2)}`;
  Object.values(KINDS).forEach((words, at) => say(`| ${words} | ${often(kinds.base[at])} | ${often(kinds.one[at])} | ${more(kinds.one[at])} | ${often(kinds.four[at])} | ${more(kinds.four[at])} |`));
  say(`\n${title}'s worker, for each of ${inside.states} states: ${inside.took} ms. In the mean ${number(inside.reads, 2)} ms are for reading the state (${Math.round(inside.letters / 1000)} KB) and ${number(inside.writes, 2)} ms for writing the drawing (${number(inside.answer / 1000)} KB). ` +
    `The inventory was in ${inside.open} of the states${inside.open === 0 ? ", **so these pictures say little about ${title}: choose a recording with an open inventory**" : ""}.`);
  const list = ({ size, parts, processes }) => `${number(size)} MB in ${processes} ${processes === 1 ? "process" : "processes"} (${Object.entries(parts).map(([name, part]) => `${name} ${number(part)}`).join(", ")})`;
  if (!beside) say(`Where the plugins' memory lies at the end of the first such run of each: ${title} ${list(parts.one)}, four of it ${list(parts.four)}.`);
  say(`From the reader's start to the first view of a picture with every drawing, the middle: without it ${number(median(times.base), 0)} ms of ${times.base.length} starts, with it ${number(median(times.one), 0)} of ${times.one.length}, four ${number(median(times.four), 0)} of ${times.four.length}.`);
}

async function main() {
  const { values } = parseArgs({ options: { recordings: { type: "string", multiple: true }, trial: { type: "boolean" }, memory: { type: "boolean" }, times: { type: "boolean" }, plugin: { type: "string" }, rounds: { type: "string" }, pictures: { type: "string" }, plant: { type: "string" }, json: { type: "boolean" }, "per-second": { type: "string" } } });
  const whole = (name, usual, least) => {
    const found = values[name] === undefined ? usual : Number(values[name]);
    if (!Number.isInteger(found) || found < least) throw new Stop(`--${name} takes a whole number from ${least} on.`);
    return found;
  };
  if (values.plant !== undefined && !Object.hasOwn(FAULTS, values.plant)) throw new Stop(`--plant takes one of ${Object.keys(FAULTS).join(", ")}.`);
  if (values.memory && values.times) throw new Stop("--memory and --times are each the one without the other: leave out both for the whole measurement.");
  const rounds = whole("rounds", values.trial ? 1 : 5, 1), most = whole("pictures", values.trial ? 40 : 240, 2 * WARM), extra = values.trial ? 2 : 9, pace = whole("per-second", 5, 1);
  if (pace > 5) throw new Stop("--per-second takes at most 5, as LeafPeek does in a browser.");
  const turn = 1 / pace + 0.005; // seconds from picture to picture (gate-worker.js)
  const asked = values.plugin ?? "party_quester", isWaiting = /^\w+$/.test(asked) && existsSync(join(TREE, "plugins", asked, "plugin.waiting.yaml"));
  if (!/^\w+$/.test(asked) || !(isWaiting || existsSync(join(TREE, "plugins", "built", `${asked}.js`)))) throw new Stop("--plugin takes the name of a file in plugins/built/, such as party_quester, or of a folder in plugins/ with a plugin.waiting.yaml.");
  const data = process.env.LEAFPEEK_DATA || join(homedir(), "LeafPeekData"), folders = (values.recordings ?? [join(data, "recordings")]).map((folder) => resolve(folder));
  const recordings = recordingsIn(folders), parts = chosen(recordings, most, 4), pictures = parts.flat();
  if (pictures.length < 2 * WARM) throw new Stop(`These recordings have ${pictures.length} pictures, and at least ${2 * WARM} are needed.`);
  const program = browsers.program(process.env, true);
  if (!program) throw new Stop("There is no Chrome, Edge or Chromium with a window on this computer. LEAFPEEK_CHROMIUM can name one.");
  if (noLibrary()) throw new Stop(noLibrary());
  say("Builds the reader, which can take some minutes the first time.");
  const { files: made } = reader();

  const cleanings = [], t = { after: (what) => cleanings.unshift(what), diagnostic: say };
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-gate-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 20, retryDelay: 200 }));
  if (isWaiting) {
    const { status, stderr } = spawnSync(process.execPath, [join(TREE, "plugins", "scripts", "build.mjs"), "--waiting", asked, "--into", folder], { encoding: "utf8" });
    if (status !== 0) throw new Stop(`The plugin could not be built: ${stderr}`);
  }
  const plugin = readFileSync(join(isWaiting ? folder : join(TREE, "plugins", "built"), `${asked}.js`), "utf8"), { name, title } = ofManifest(plugin), begins = BEGINS[name] ?? null, asking = begins ? asksFor(plugin) : [];
  const aLongOne = begins && { many: LONG.many, kinds: kindsOfItems(JSON.parse(readFileSync(join(TREE, "leafpeek", "tables", "items.json"), "utf8"))) };
  const files = { "index.html": pageWith("/gate-page.js", '<title>LeafPeek is measured</title><body><script src="/tells.js"></script>'), "cover.html": "<!doctype html><title>This window lies in front, as the game does</title>",
    "gate-page.js": readFileSync(join(import.meta.dirname, "gate-page.js")), ...filesOf("lib/") };
  for (const [name, bytes] of Object.entries({ ...made, ...filesOf("lib/"), "gate-worker.js": readFileSync(join(import.meta.dirname, "gate-worker.js")), "plugin-kit.js": withClock(made["plugin-kit.js"].toString("utf8")) })) files[FOLDER + name] = bytes;
  for (const at of [1, 2, 3, 4]) files[`${FOLDER}plugin-${at}.js`] = named(planted(plugin, values.plant), at);
  files[`${FOLDER}empty.js`] = EMPTY;
  for (const one of asking) files[`${FOLDER}${one.name}.js`] = one.file;
  pictures.forEach((path, at) => Object.defineProperty(files, `${FOLDER}pictures/${at}.png`, { enumerable: true, get: () => readFileSync(path) })); // read when it is asked for: all of them would fill the memory

  const order = ["base", "again", "one", "four"], span = values.trial ? SHORT_SPAN : SPAN, plan = (values.times ? [] : ["empty", "one", "four", ...(begins ? ["long"] : [])]).map((variant) => ({ variant, ...span }));
  // In turns, and each round begins with another one, so that a change in the computer's load meets all alike
  if (!values.memory) for (let round = 0; round < rounds; round += 1) for (let at = 0; at < order.length; at += 1) plan.push({ variant: order[(at + round) % order.length], many: pictures.length });
  if (!values.memory) for (let round = 0; round < extra; round += 1) for (const variant of ["base", "one", "four"]) plan.push({ variant, many: START });
  const seconds = plan.reduce((sum, { many }) => sum + many * turn + 2.5, 10);
  const missing = recordings.reduce((sum, one) => sum + one.missing, 0);
  say(`${pictures.length} pictures of ${parts.length} recording${parts.length === 1 ? "" : "s"} (${parts.map((one) => one.length).join(", ")}), ${values.memory ? "the memory alone" : `${rounds} round${rounds === 1 ? "" : "s"}`}, ${plan.length} runs. That takes about ${seconds < 90 ? `${Math.round(seconds)} seconds` : `${Math.ceil(seconds / 60)} minutes`}.`);
  if (missing > 0) say(`${missing} pictures that the recordings name are not there, and are left out.`);
  say("Two windows open, one in front of the other. Leave them as they are, and the computer alone.");
  if (values.plant) say(`A fault is planted: ${values.plant}.`);

  const loads = () => (process.platform === "win32" ? "" : loadavg()[0].toFixed(1)), before = loads(), runs = [], refused = [];
  let browser;
  try {
    const page = await givenOut(t, files);
    const real = pageWith("/gate-page.js", '<title>LeafPeek is measured</title><body><script src="/tells.js"></script>');
    /** In a new browser with a new profile: the runs from where the last one ended up to this one. */
    const measuresUpTo = async (last) => {
      const profile = join(folder, `profile-${last}`);
      files["index.html"] = "<!doctype html><title>LeafPeek is measured</title>"; // nothing runs before the other window lies in front
      await page.visit(profile, () => measures(profile, last), { start: withWindow(program) });
    };
    const measures = async (profile, last) => {
      const asks = await Asks.of(profile);
      browser = (await asks.ask("Browser.getVersion")).product.replace("/", " ");
      const its = async () => (await asks.ask("Target.getTargets")).targetInfos.find(({ type, url }) => type === "page" && url.startsWith(page.address));
      let target;
      for (const end = performance.now() + 30_000; !(target = await its());) {
        if (performance.now() > end) throw new Error("the browser did not open the page");
        await new Promise((settle) => setTimeout(settle, 50));
      }
      const { bounds } = await asks.ask("Browser.getWindowForTarget", { targetId: target.targetId });
      const cover = await asks.ask("Target.createTarget", { url: `${page.address}cover.html`, newWindow: true }), front = await asks.ask("Browser.getWindowForTarget", cover);
      const { left, top, width, height } = bounds;
      await asks.ask("Browser.setWindowBounds", { windowId: front.windowId, bounds: { left: left - 20, top: top - 20, width: width + 40, height: height + 40 } });
      const { sessionId } = await asks.ask("Target.attachToTarget", { targetId: target.targetId, flatten: true });
      const { result } = await asks.ask("Runtime.evaluate", { awaitPromise: true, returnByValue: true,
        expression: 'new Promise((settle) => { const look = () => document.hidden && settle(true); document.addEventListener("visibilitychange", look); setTimeout(settle, 10000, false); look(); })' }, sessionId);
      if (!result.value) throw new Stop("The browser does not notice that its window lies behind another one. Is the screen on, and nothing in the way? Nothing was measured.");

      files["index.html"] = real;
      while (runs.length < last) {
        const at = runs.length, { variant, many, every, cleared } = plan[at], { copies } = VARIANTS[variant], list = Array.from({ length: copies }, (_, one) => one + 1);
        const beside = every || many === START ? [] : asking.map((one) => one.name), all = copies + beside.length, its = variant === "empty" ? ["empty.js"] : list.map((one) => `plugin-${one}.js`);
        files[`${FOLDER}run.json`] = files["run.json"] = JSON.stringify({ pace, warm: WARM, begins: copies > 0 && variant !== "empty" ? begins : null, long: variant === "long" ? aLongOne : null, beside, plugins: [...beside.map((one) => `${one}.js`), ...its], names: variant === "empty" ? ["empty"] : list.map((one) => `${name}_${one}`),
          pictures: Array.from({ length: many }, (_, one) => `pictures/${one % pictures.length}.png`) });
        await asks.ask("Page.navigate", { url: `${page.address}index.html` }, sessionId);
        const counts = [], from = performance.now();
        for (let after = every; after < many; after += every) {
          await new Promise((settle) => setTimeout(settle, from + after * turn * 1000 - performance.now())); // so far into the run
          const isCleared = after > many - cleared;
          if (isCleared) await asks.clears();
          counts.push({ ...await asks.memory(sessionId), cleared: isCleared });
        }
        const { where, what } = await page.get(many * turn * 3 + 60);
        if (where !== "/told") throw new Error(`the page told ${where}`);
        const unfinished = many > START ? what.looks.filter((look) => look.number >= WARM && (look.whole === null || look.waits)).length : 0;
        const wrong = [what.looks.length !== many && `${what.looks.length} of ${many} pictures were looked at`, what.seen && "the window came to the front", unfinished > 0 && `${unfinished} of the pictures had no whole view when the next one came, or long after the last one`, what.started > all && "a plugin was ended and started again",
          what.alone > 0 && "a plugin's guard was silent for so long that another one was started beside it", what.alone === 0 && what.frames !== all && `${what.frames} of ${all} plugins ran at the end`,
          what.firstView === null && "not every plugin drew", many > START && what.goesOn !== null && what.goesOn !== copies && `a session went on in ${what.goesOn} of ${copies} plugins at the end`, ...what.problems].filter(Boolean);
        const memory = many > START && wrong.length === 0 ? await asks.memory(sessionId) : null;
        if (memory && !every) counts.push(memory);
        const other = counts.find(({ frames }) => frames !== all);
        if (all && counts.some(({ plugins }) => plugins.processes === 0)) wrong.push("the browser did not say each time in which process the plugins run, so a count would be 0");
        if (other) wrong.push(`while its memory was counted, the page had ${other.frames} frames for ${all} plugins`);
        if (wrong.length > 0) {
          refused.push(`run ${at + 1} (${VARIANTS[variant].words}): ${wrong.join("; ")}`);
          say(`Does not count: ${refused.at(-1)}.`);
          if (refused.length > AGAIN) throw new Stop(`${refused.length} runs did not count, and at most ${AGAIN} are done again. Nothing was measured.`);
          continue;
        }
        runs.push({ variant, many, memory, counts: every ? counts : null, ...what });
        say(`${at + 1} of ${plan.length}: ${VARIANTS[variant].words}${every ? ", for its memory" : ""}`);
      }
    };
    // Each run for the memory has a browser of its own: after one with four plugins, in the same process, a single one was counted 14 MB higher
    for (const last of new Set([...plan.flatMap(({ every }, at) => (every ? [at + 1] : [])), plan.length])) await measuresUpTo(last);
  } finally {
    for (const what of cleanings) await what();
  }

  const all = runs.filter(({ many, counts }) => many > START && !counts), long = runs.filter(({ counts }) => counts), { rows, counts, asItRuns, ownLong } = overTime(long), times = values.memory ? { rows: [] } : counted(all, runs.filter(({ many }) => many === START), title);
  const found = { ...times, rows: [...times.rows, ...rows], counts, asItRuns, ownLong }, ways = [...new Set((values.memory ? long : all).map((run) => run.ways.join(", ")))];
  const notes = [`In every run that counts the window lay behind another one all the time. ${pace} pictures a second: ${parts.map((one, at) => `recording ${at + 1} with ${one.length}`).join(", ")}; ${values.memory ? "the memory alone" : `${rounds} round${rounds === 1 ? "" : "s"}`}. For the memory ${span.many} pictures one after the other, those again and again.`,
    ways.length > 1 ? `**The runs did not get the pixels in the same way (${ways.join(" / ")}), so the reader's work cannot be compared well.**` : `Pixels: ${ways[0]}.`,
    refused.length === 0 ? "No run was refused." : `**${refused.length} ${refused.length === 1 ? "run was" : "runs were"} refused and done once more:** ${refused.join(" / ")}. If the reason is slowness, the numbers below look better than what was seen.`,
    ...(runs.some((run) => run.memory?.plugins.shared) ? ["**The plugins ran in the page's own process, so their memory cannot be told apart.**"] : []), ...(!values.memory && process.platform !== "win32" && Math.max(...loadavg().slice(0, 2)) > (2 / 3) * cpus().length ? ["**The computer was busy with other work, so these numbers are only a first look.**"] : []), ...(begins && !values.memory ? [`In every run for the times, also in those without it, ${asking.length} plugins that do nothing ask for what ${title} reads (${asking.map((one) => /^reads: (.+)$/m.exec(one.file)[1]).join(" and ")}), so that the reading itself does not count. Not in those that count the start or the memory. Numbers without this sentence had another base.`] : []), ...(values.trial ? ["**A trial: these numbers decide nothing.**"] : [])];
  told(found, { browser, date: new Date().toISOString().slice(0, 10), load: before && `${before} and ${loads()}, on ${cpus().length} cores`, notes, title, beside: begins !== null });
  if (values.json) say(`\n${JSON.stringify({ ...found, refused })}`);
  const broken = found.rows.filter(({ holds }) => !holds);
  say(`\n${broken.length === 0 ? "All limits hold." : `${broken.length} of ${found.rows.length} do not hold, or cannot be told.`}`);
  if (broken.length > 0) process.exitCode = 1;
}

try {
  await main();
} catch (error) {
  // Whatever ended it, nothing was measured: 1 would say that a limit does not hold
  const known = error instanceof Stop || error instanceof browsers.Failed || error.code?.startsWith?.("ERR_PARSE_ARGS");
  process.stderr.write(`${known ? error.message : error.stack ?? error}\n`);
  process.exitCode = 2;
}
