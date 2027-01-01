// LeafPeek's reader for a page does what the one in Python did: the same pictures and the same clicks, by the same made-up clock, in a real browser (tests/reader_page/both-worker.js). Every view, answer, line of the console and
// file is compared, after each step, with what Python answered in Chromium, which version 0.3 wrote into python.json.gz. LeafPeek's own plugins that are files are run by the kit in the same worker.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { gunzipSync } from "node:zlib";
import { OTHERS } from "./other-browsers.mjs";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, scripts, TESTS } from "./page.mjs";
import { rowsOf } from "./records.mjs";

const KIT = filesOf("kit/", join(TESTS, "..", "web", "plugin-kit", "dist"));
const skip = noBrowser() || noLibrary() || noReader() || (Object.keys(KIT).length ? false : "the plugin kit is not built: npm ci, then npm run build:kit");
const LIMIT = 300; // seconds for one browser
const BOOK = JSON.parse(gunzipSync(readFileSync(join(TESTS, "browser", "python.json.gz"))));
const PICTURES = ["shop", "npc", "channels", "description", "more", "windows", "nothing", "huge", "small"].map((name) => `${name}.png`);

/** What each step gave, for each run. Everything lies in one folder, since the worker may load nothing from elsewhere. */
function playedBy(t, runs, how) {
  const inside = { ...reader().files, ...KIT, ...scripts("both-worker.js", "whole-files.mjs"), ...filesOf("lib/") }; // rust.js looks beside the worker's own file
  return played(t, {
    "index.html": pageWith("/both.js"), ...scripts("both.js"), ...Object.fromEntries(PICTURES.map((name) => [name, picture(name)])),
    "what.json": JSON.stringify({ worker: "/reader/1-0/both-worker.js", runs }), ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])),
  }, folderFor(t), LIMIT, how);
}

/** What Rust reads and Python did not, in the order in which it names them, and the tables of the shops that are kept without a seller's name. */
const PANELS_SINCE = ["to_sell", "dragged_item", "character_info"], TABLES_SINCE = ["unnamed", "unnamed_rows"];
/** The one of them that is read in these pictures too, where the inventory stands beside a shop: its area, and its line in the list of what is read now, are left out. */
const READ_SINCE = "dragged_item";
/** Words that are others since version 0.3, on purpose. The Market Analyzer shows more in two of its groups (docs/bundled-plugins.md), and keeps a shop's prices without its seller too. */
const SINCE = new Map([
  ["Each row's price and what the item sold for; in your own shop also what shops ask for it.", "Each row's price and what the item sold for; in your shop also what others ask and an NPC shop pays, and at \"To sell\"."],
  ["In others' shops, the last price you listed that item for in your own shop, and how long ago.", "In others' shops and beside the window \"To sell\", the last price you listed that item for, and how long ago."],
  ["Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name.",
    "Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name or the shop's title."],
  ["The most pictures read each second (up to 8 while you pick a channel, except in a browser). Without a choice: 4, or 2 when a browser reads the game. More shows changes sooner; fewer misses messages.",
    "The most pictures read each second. -1 reads as many as the computer can, and a higher number uses more of the processor. Without a choice: 10, or 2 in a browser, where 5 is the most."],
]);
/** What settings/core.yaml says above the pictures a second. Rust takes up to 20, or no limit, and Python took 5. */
const ANOTHER_PACE = /^# The most pictures read each second.*\n/gm;

/** A log or a settings file without LeafPeek's version and what it runs on, which the first line names, and without what is otherwise on purpose. */
const plainText = (text) => text.replace(/\bLeafPeek \d+\.\d+\.\d+(-dev)?/g, "LeafPeek").replace(/(LeafPeek started), (with Python \S+ on \S+ \(\w+\)|on a web page)$/gm, "$1")
  .replaceAll(PANELS_SINCE.map((panel) => `, ${panel}`).join(""), "").replace(ANOTHER_PACE, "");

/** A view without what is otherwise on purpose: the new panels and what one of them reads, the version of the description of what can be drawn and where each plugin comes from, which Python did not say, how long one that runs shut in takes, as Python had none, and the range of the pictures a second, which goes up to 20 or to no limit in Rust. Any other range stays as it is, and so is a difference. */
function plainView({ elements, ...view }) {
  assert.ok(elements === undefined || elements === 1, `a view of version ${elements}`);
  const plugins = view.plugins.map(({ from, takes, ...plugin }) => {
    assert.ok(takes === undefined || (elements && ["debugger", "party_quester", "progression_tracker"].includes(plugin.name) && Number.isInteger(takes) && takes > 0), `${plugin.name} takes ${takes} ms`);
    assert.equal(from, elements && "leafpeek", `${plugin.name} comes from ${from}`);
    return plugin;
  });
  const core = view.declarations.core.map(({ no_limit, ...one }) => (one.name === "pictures_per_second" && one.maximum === 20 && no_limit === -1 ? { ...one, maximum: 5 } : { ...one, ...(no_limit === undefined ? {} : { no_limit }) }));
  const { [READ_SINCE]: _, ...areas } = view.areas ?? {};
  return { ...view, ...(view.areas && { areas }), ...(view.now && { now: view.now.filter(({ panel }) => panel !== READ_SINCE) }), plugins, declarations: { ...view.declarations, core }, not_needed: view.not_needed.filter((panel) => !PANELS_SINCE.includes(panel)) };
}

/** The steps at which Rust's Debugger draws more than Python's did. Both have had the same picture, but Python's Debugger had not yet drawn all of it. */
const DRAWS_MORE = { first: [47], second: [7] };
/** As a text, with the fields of each object in the order of their names: the plugin kit writes them in another one. */
const sorted = (one) => JSON.stringify(one, (_, value) => (isPlain(value) ? Object.fromEntries(Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1))) : value));
/** Rust's step with Python's drawing of the Debugger, once all of that is found in Rust's own, in the same order, and more besides. */
function withoutMore(python, rust) {
  const [its, own] = [python, rust].map(({ answer }) => answer.view.plugins.find(({ name }) => name === "debugger"));
  for (const part of ["shapes", "panel"]) {
    const drawn = own[part].map(sorted), before = its[part].map(sorted);
    assert.ok(before.length > 0 && drawn.length > before.length, `the Debugger's ${part}: Python ${before.length}, Rust ${drawn.length}`);
    assert.deepEqual(drawn.filter((one) => before.includes(one)), before);
  }
  const plugins = rust.answer.view.plugins.map((plugin) => (plugin === own ? { ...own, shapes: its.shapes, panel: its.panel } : plugin));
  return { ...rust, answer: { ...rust.answer, view: { ...rust.answer.view, plugins } } };
}

/** The Progression Tracker's own files: a session on each line. It writes them without the blanks that Python put between the values, so they are smaller, and what stands in them is looked at once they have ended. */
const SESSIONS = /^plugin-data\/progression_tracker\/.*\.jsonl?$/;

/** A step without what must differ. */
function plain({ answer, lines, files }) {
  let its = typeof answer === "string" && /^[{[n"]/.test(answer) ? JSON.parse(answer) : answer;
  if (its?.failed) its = { ...its, failed: its.failed.replace(/^ValueError: /, "") }; // a call at the wrong time: only the worker's own console gets it, and Python names the kind of error first
  if (typeof its?.view === "string") its = { ...its, view: plainView(JSON.parse(its.view)) };
  if (typeof its === "string") its = its.replace(REFUSED_SINCE, REFUSED);
  return { answer: its, lines: lines.map(([how, line]) => [how, plainText(line)]), files: Object.fromEntries(Object.entries(files).map(([path, { size }]) => [path, /(\.(log|sqlite3)|core\.yaml)$/.test(path) || SESSIONS.test(path) ? 0 : size])) };
}

/** Python refused 9 pictures a second, which Rust takes. So Rust is asked for 99, and what it says to that is put into Python's words. */
const [NINE, NINETY_NINE] = [9, 99].map((value) => `"name": "pictures_per_second", "value": ${value}}`);
const [REFUSED, REFUSED_SINCE] = ["a whole number from 1 to 5, not 9", "a whole number from 1 to 20, or -1 for no limit, not 99"];
const askedOfRust = (steps) => steps.map((step) => (step.call === "send" && step.given[0].includes(NINE) ? { ...step, given: [step.given[0].replace(NINE, NINETY_NINE)] } : step));

const isPlain = (what) => typeof what === "object" && what !== null && !Array.isArray(what);

/** The places in which two answers differ, each with both values. */
function* different(python, rust, at = "") {
  if (isPlain(python) && isPlain(rust)) {
    for (const name of new Set([...Object.keys(python), ...Object.keys(rust)])) yield* different(Object.hasOwn(python, name) ? python[name] : "(missing)", Object.hasOwn(rust, name) ? rust[name] : "(missing)", `${at}.${name}`);
  } else if (Array.isArray(python) && Array.isArray(rust) && python.length === rust.length) {
    for (const [number, one] of python.entries()) yield* different(one, rust[number], `${at}[${number}]`);
  } else if (typeof python === "number" && typeof rust === "number") {
    if (Math.abs(python - rust) > 1e-6) yield `${at}: Python ${python}, Rust ${rust}`; // Python for the browser gives a time of day with a wrong seventh decimal
  } else if (typeof python === "object" && python !== null ? true : python !== rust && !(SINCE.has(python) && SINCE.get(python) === rust)) {
    yield `${at}: Python ${JSON.stringify(python).slice(0, 300)}, Rust ${JSON.stringify(rust).slice(0, 300)}`;
  }
}

/** What the files hold at the end, each in a form that can be compared. */
const kept = ({ steps }) => Object.fromEntries(Object.entries(steps.at(-1).files).map(([path, { bytes }]) => {
  const content = Buffer.from(bytes, "base64");
  // A table that only Rust has is left out while it is empty. A row in one is a difference: every shop shown here has a seller that reads
  const rows = () => Object.fromEntries(Object.entries(rowsOf(content)).filter(([name, all]) => all.length || !TABLES_SINCE.includes(name)));
  const sessions = () => content.toString("utf8").trimEnd().split("\n").map((line) => JSON.parse(line));
  return [path, path.endsWith(".sqlite3") ? rows() : SESSIONS.test(path) ? sessions() : plainText(content.toString("utf8")).split("\n")];
}));

function theSame({ name, steps: python }, rust) {
  const steps = BOOK.steps[name], wrong = [];
  assert.deepEqual([python.length, rust.steps.length], [steps.length, steps.length]);
  steps.forEach((what, number) => {
    const [its, own] = [plain(python[number]), plain(rust.steps[number])];
    wrong.push(...[...different(its, DRAWS_MORE[name]?.includes(number) ? withoutMore(its, own) : own)].map((place) => `step ${number}, ${what.picture ?? what.call}${place}`));
  });
  wrong.push(...[...different(kept({ steps: python }), kept(rust))].map((place) => `at the end, ${place}`));
  assert.equal(wrong.length, 0, `${name}: ${wrong.length} differences:\n${wrong.slice(0, 20).join("\n")}`);
}

const [FIREFOX] = OTHERS;

for (const [browser, without, how] of [["Chromium", false, {}], ["Firefox", FIREFOX.program ? false : "Playwright keeps no Firefox on this computer", { start: FIREFOX.start(FIREFOX.program) }]]) {
  test(`it says and keeps what Python did, in ${browser}`, { skip: skip || without }, async (t) => {
    const [rust] = await playedBy(t, [{ start: { who: "rust" }, steps: askedOfRust(BOOK.steps.first) }], how), python = BOOK.runs.find(({ name }) => name === "first");
    assert.deepEqual([rust.start.format, BOOK.format], [2, 1]); // large files lie in parts since then (web/library/src/reader/store.ts), and what has 1 is still opened
    assert.equal(JSON.stringify(askedOfRust(BOOK.steps.first)).split("99").length, 2, "one step asks for 99");
    const refused = BOOK.steps.first.flatMap(({ picture: shown }, n) => (shown === "/huge.png" ? [JSON.parse(rust.steps[n].answer).refused] : []));
    assert.equal(refused.length, 1);
    assert.ok(refused[0].startsWith("LeafPeek did not take a picture of 4001 × 4001: "));
    theSame(python, rust);
  });
}

test("a player's files that Python wrote are gone on with as Python did, also while a page checks first", { skip }, async (t) => {
  const [first, ...later] = BOOK.runs;
  const files = Object.fromEntries(Object.entries(first.steps.at(-1).files).filter(([path]) => !path.startsWith("logs/")).map(([path, { bytes }]) => [path, bytes])); // keeping.ts keeps no logs
  assert.ok(later.length === 2 && Object.keys(files).some((path) => path.endsWith(".sqlite3")));
  const told = await playedBy(t, later.map(({ name, start }) => ({ start: { who: "rust", kept: files, ...start }, steps: BOOK.steps[name] })));
  later.forEach((python, n) => theSame(python, told[n]));
});
