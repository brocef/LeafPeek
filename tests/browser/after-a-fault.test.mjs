// What follows when LeafPeek breaks off in the middle of a call in a browser, where such a fault ends the call at once and cleans nothing up (rust/web/src/page_exports.rs).
// The program is the very one that is given out. Nothing in it is made for these tests: it is broken from outside (tests/reader_page/breaks.mjs), at a moment at which it asks JavaScript for something. In Node it is broken at
// every such moment of a step, and in Chromium the whole reader runs in its worker, with the browser's own storage.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TREE } from "../../tools/program-parts.mjs";
import { BUILT, TESTS, filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, script, scripts } from "./page.mjs";
import { pixelsOf } from "../../tools/pixels.mjs";
import { rowsOf } from "./records.mjs";

const inNode = noLibrary() || noReader(), skip = inNode || noBrowser();
const LIMIT = 300; // seconds
const RESTARTED = JSON.parse(/RESTARTED = (".*");/.exec(readFileSync(join(TREE, "web/library/src/reader/broke.ts"), "utf8"))[1]);
const PLACE = /^LeafPeek broke at web\/src\/page_exports\.rs:\d+:\d+\.$/; // and not a word of what the program itself says of the fault
const SETTINGS = "settings/plugins/market_analyzer.yaml", SESSION = "plugin-data/progression_tracker/current.json", RECORDS = "plugin-data/market_analyzer/scans.sqlite3";

const send = (message) => ({ call: "send", given: [JSON.stringify(message)] });
const shows = (name, more) => ({ picture: `/${name}.png`, ...more });
/** The Progression Tracker hands over its session, as its worker does by its channel, which is the first. */
const writes = (session) => ({ call: "file_heard", given: [1, JSON.stringify({ type: "file", does: "write", name: "current.json", bytes: session.length }), session] });
const TRACKER = String(inNode ? "" : reader().files["own-progression_tracker.js"]);
const days = (value) => send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });
const SHARE = { call: "shared_from", given: ["Google Chrome 159 on MacIntel", "window"] }, HANDLE = { call: "handle" }, STEP = { call: "step" };
const BEFORE = [STEP, SHARE, ...Array(3).fill(shows("shop")), days(14), HANDLE, writes("the session"), shows("shop")];
// `most`: at about so many of the step's moments it is broken. `first` comes before the step
const STEPS = {
  "a picture": { step: [shows("more")], most: 8 },
  "a plugin's file": { step: [writes("the session, later")], most: 8 },
  "a setting": { step: [days(21), HANDLE], most: 16 },
  "a commit": { first: Array(8).fill(shows("shop", { later: 1000 })), step: [shows("shop", { later: 1000 })], most: 100 },
};
const AFTER = [SHARE, STEP, ...Array(3).fill(shows("shop"))];

/** Runs a script in a Node of its own, since it puts a made-up clock and console in the place of the real ones. Gives what it answers. */
async function inItsOwnNode(folder, name, what) {
  const [asked, answer] = ["what.json", "answer.json"].map((file) => join(folder, file)), said = [];
  writeFileSync(join(folder, "leafpeek.wasm"), reader().files["leafpeek.wasm"]);
  writeFileSync(asked, JSON.stringify({ wasm: join(folder, "leafpeek.wasm"), library: BUILT, ...what }));
  const node = spawn(process.execPath, [join(TESTS, "reader_page", name), asked, answer], { stdio: ["ignore", "pipe", "pipe"], timeout: LIMIT * 1000, killSignal: "SIGKILL" });
  for (const out of [node.stdout, node.stderr]) out.on("data", (part) => said.push(part));
  const code = await new Promise((settle) => { node.on("close", settle); });
  assert.equal(code, 0, Buffer.concat(said).toString());
  return JSON.parse(readFileSync(answer, "utf8"));
}

/** Writes a picture's pixels as a canvas would give them, and says where and how large. */
function raw(folder, name) {
  const { data, width, height } = pixelsOf(picture(`${name}.png`));
  writeFileSync(join(folder, name), data);
  return { file: join(folder, name), width, height };
}

const plugin = (view, name) => view.plugins.find((one) => one.name === name);
const isLog = (path) => path.startsWith("logs/");

/** What must hold after each fault: the files are those from before the step or after it, and LeafPeek goes on with the player's data. */
function goesOn(told) {
  assert.deepEqual(Object.keys(told), Object.keys(STEPS));
  const changes = { "a picture": [], "a plugin's file": [SESSION], "a setting": [SETTINGS], "a commit": [RECORDS] }, rows = new Map();
  const records = (content) => {
    if (!rows.has(content)) rows.set(content, JSON.stringify(rowsOf(Buffer.from(content, "base64"))));
    return rows.get(content);
  };
  for (const [name, { before, after, faults }] of Object.entries(told)) {
    assert.deepEqual(Object.keys(after).filter((path) => !isLog(path) && after[path] !== before[path]), changes[name], name);
    assert.ok(faults.filter(({ fault }) => fault).length >= Math.min(faults.length / 2, 8), name);
    const states = new Set();
    for (const { how, at, name: asked, fault, again, files, same, view, problems, lines } of faults) {
      const where = `${name}, ${how} at ${at} (${asked})`;
      if (how === "panic") {
        assert.equal(fault?.kind, "Broke", where);
        assert.match(fault.words, PLACE, where);
      } else if (fault) { // where nothing more needed the stack it went on
        assert.deepEqual(fault, { kind: "Broke", words: "LeafPeek broke (memory access out of bounds)." }, where);
      }
      assert.deepEqual(again, fault, where); // the reason stays the reason
      for (const [path, content] of Object.entries(files)) {
        if (isLog(path) || /\.(tmp|new)$/.test(path)) continue; // the last two: whole, and nobody reads them
        if (path === RECORDS) {
          states.add(content === after[RECORDS]);
          assert.ok([before, after].some((its) => records(its[RECORDS]) === records(content)), where);
        } else {
          assert.ok(content === before[path] || content === after[path], `${where}: ${path}`);
        }
      }
      assert.ok(Object.keys(before).every((path) => isLog(path) || path in files) && same, where);
      assert.equal(view.values.level.value, 41, where);
      assert.deepEqual(problems, [], where);
      const kept = Buffer.from(files[SETTINGS], "base64").toString();
      assert.ok(kept.includes(`lookback_days: ${plugin(view, "market_analyzer").settings.lookback_days}\n`) && (kept.includes("lookback_days: 14\n") || name === "a setting"), where);
      assert.ok(SESSION in files, where);
      assert.deepEqual(lines.filter((line) => / (ERROR|WARNING) /.test(line)), [], where);
    }
    if (name === "a commit") assert.deepEqual([...states].sort(), [false, true]); // broken before the file was replaced, and after
  }
}

test("in Node, whenever it breaks, its files are whole and it goes on with them", { skip: inNode }, async (t) => {
  const folder = folderFor(t), pictures = Object.fromEntries(["shop", "more"].map((name) => [`/${name}.png`, raw(folder, name)]));
  goesOn(await inItsOwnNode(folder, "broken-node.mjs", { pictures, before: BEFORE, steps: STEPS, after: AFTER, hows: ["panic", "stack"], plugin: TRACKER }));
});

/** What a page with this script gets: the reader's files with the test's own workers beside them, and the library. */
function filesOfAPage(own, more) {
  const inside = { ...reader().files, ...scripts("breaks.mjs", "broken.mjs", "whole-files.mjs", "broken-worker.js", "breaking-worker.js"), ...filesOf("lib/") };
  return { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": own, ...filesOf("lib/"), ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])), ...more };
}

const IN_A_WORKER = `const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const what = await (await fetch("/what.json")).json(), pictures = Object.fromEntries(await Promise.all(what.pictures.map(async (name) => [name, await (await fetch(name)).blob()])));
const worker = new Worker("/reader/1-0/broken-worker.js", { type: "module" });
worker.onmessage = ({ data }) => (data.told ? tell("/told", data.told) : tell("/failed", data.failed));
worker.postMessage({ ...what, pictures });
`;

test("in Chromium, whenever it breaks, its files are whole and it goes on with them", { skip }, async (t) => {
  const what = { pictures: ["/shop.png", "/more.png"], before: BEFORE, steps: STEPS, after: AFTER, hows: ["panic"], plugin: TRACKER };
  goesOn(await played(t, filesOfAPage(IN_A_WORKER, { "shop.png": picture("shop.png"), "more.png": picture("more.png"), "what.json": JSON.stringify(what) }), folderFor(t), LIMIT));
});

test("a page's reader starts again by itself, and ends with a last save when it breaks each time", { skip }, async (t) => {
  const { lines, ...seen } = await played(t, filesOfAPage(script("broken.js"), { ...scripts("reader-that-breaks.js"), "picture.png": picture("shop.png") }), folderFor(t), LIMIT);
  const broke = lines.filter((line) => line.includes("LeafPeek broke"));
  assert.equal(broke.length, 2);
  for (const line of broke) assert.match(line.replace(/^Error: /, ""), PLACE);
  assert.doesNotMatch(lines.join("\n") + JSON.stringify(seen), /panicked|borrow/); // the words of the fault itself, which could hold what was read
  assert.deepEqual(seen.answer, { taken: true }); // it broke when it did what was clicked
  const going = { stage: "ready", sharing: true, restarted: true, keeping: "on", state: "connected", notices: [{ text: RESTARTED, tone: "warning" }], days: 14 };
  assert.deepEqual([seen.picture, seen.click], [going, going]);
  assert.deepEqual([seen.finished, seen.after], [[null, "ended", 14], 14]);
  const { why, ...failed } = seen.failed;
  assert.match(why, PLACE);
  assert.match(seen.over, PLACE);
  assert.deepEqual(failed, { stage: "failed", faults: 4, days: 21 }); // three new starts, and then no more
  assert.deepEqual([seen.save, seen.saveOfAFile], [{ ...going, days: 21 }, { ...going, days: 28 }]); // it breaks over a save as over anything else
  assert.deepEqual(seen.atItsEnd, { told: true, stage: "ready", held: false, days: 28, faults: 3 }); // the player is told, what was written is saved, and another tab can go on
  assert.deepEqual(seen.afterwards, [null, "ended"]);
});

test("a reader that looks at what is kept starts again by itself, and the other plugins are held back in that one too", { skip }, async (t) => {
  const { before, after, refused, finished } = await played(t, filesOfAPage(script("looking.js"), scripts("reader-that-breaks.js")), folderFor(t), LIMIT);
  const looks = { stage: "ready", restarted: false, state: "not_shared", notices: [], plugins: [["debugger", false, false, false], ["market_analyzer", true, true, true], ["party_quester", false, true, false], ["progression_tracker", false, true, false]] };
  assert.deepEqual([before, after], [looks, { ...looks, restarted: true, notices: [{ text: RESTARTED, tone: "warning" }] }]);
  const why = { taken: false, reason: "Progression Tracker does not run while no game is shared, so nothing of it can be changed now" };
  assert.deepEqual([refused, finished], [[why, why], [null, "ended"]]);
});

test("in Node its files can be read wherever the browser gives it no more memory", { skip: inNode }, async (t) => {
  const kept = [["plugin-data/market_analyzer/large.bin", 3_000_000], ...Array.from({ length: 1500 }, (_, number) => [`plugin-data/a_plugin/${number}.json`, 300])]; // nearly as many files as are kept
  const windows = Array.from({ length: 63 }, (_, n) => 250 + 20 * n), steps = ["picture", "setting", "file", "walk"], folder = folderFor(t);
  const told = await inItsOwnNode(folder, "full.mjs", { picture: raw(folder, "shop"), files: kept, windows, rooms: [700], steps, plugin: TRACKER });
  for (const name of ["windows", "full"]) {
    const broke = told[name].filter(({ fault }) => fault);
    // How many are tried hangs on how the files happen to fill the memory, so it changes with the program: 96 to 100 with files. Some 40 in 100 of those break
    assert.ok(told[name].length >= 60 && broke.length >= told[name].length / 3, `${name}: ${broke.length} of ${told[name].length}`);
    assert.deepEqual([...new Set(broke.map(({ fault }) => fault))], ["Broke: LeafPeek broke (unreachable)."]);
    assert.deepEqual(broke.filter(({ lost, count }) => lost || count <= kept.length), []);
    if (name === "windows") assert.deepEqual(broke.filter(({ anew }) => anew), []); // where the files themselves leave room for LeafPeek, it goes on with them
  }
  assert.deepEqual([...new Set(told.full.filter(({ fault }) => fault).map(({ step }) => step))].sort(), [...steps].sort());
});

test("in Node, when it breaks between two pieces of a file, the old file is whole in it and in the next program", { skip: inNode }, async (t) => {
  const told = await inItsOwnNode(folderFor(t), "between-pieces.mjs", {}), whole = (is) => ({ files: [["plugin-data/a_plugin/large.bin", 1_500_000]], is });
  assert.deepEqual(told, { fault: "Broke", broken: whole("old"), after: whole("old"), goesOn: "Error", again: whole("new") });
});

test("in Chromium, when it breaks between two pieces of a file, both copies have the old file after the next save, byte for byte", { skip }, async (t) => {
  const own = `const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const worker = new Worker("/reader/1-0/between-pieces-worker.js", { type: "module" });
worker.onmessage = ({ data }) => (data.told ? tell("/told", data.told) : tell("/failed", data.failed));`;
  const inside = Object.fromEntries(Object.entries(scripts("between-pieces-worker.js", "visits.js", "counted.js")).map(([name, data]) => [`reader/1-0/${name}`, data]));
  const twice = (large, small) => Array(2).fill({ holds: { "plugin-data/a_plugin/large.bin": large, "settings/core.yaml": small }, beside: [] });
  const told = await played(t, filesOfAPage(own, inside), folderFor(t));
  assert.deepEqual(told, { before: twice("old", "before"), fault: "Broke", pieces: 3, after: twice("old", "after"), again: twice("next", "after") });
});
