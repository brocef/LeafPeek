// The Progression Tracker is a file that LeafPeek's reader starts shut in, as it does a stranger's, and it was a part of the program before. Here is what becomes of a player's sessions in a page: those that version 0.4.0 left, those
// that end in the middle, and what is counted while plugins are turned on and off. What it says to each message is held by its answer book (plugins/test/books.test.ts), each moment of saving by
// plugins/test/progression-tracker-files.test.ts, and that it is a stranger's equal by built-as-a-strangers.test.mjs.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TREE } from "../../tools/program-parts.mjs";
import { filesIn } from "../../tools/reader-page.mjs";
import { filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, played, reader, scripts } from "./page.mjs";
import { noVersion04, version04 } from "./version-04.mjs";

const skip = noBrowser() || noLibrary() || noReader(), LIMIT = 180; // seconds for one visit
const under = (files, version = "1-0") => Object.fromEntries(Object.entries(files).map(([name, data]) => [`reader/${version}/${name}`, data]));
const asks = (visit, more = {}) => JSON.stringify({ visit, plugin: "progression_tracker", ...more });
/** A made-up game with the inventory open. Between 1 and 2 a message comes: 1,380 mesos. */
const story = (number) => readFileSync(join(TREE, `rust/books/pictures/story-panels-00${number}-own-mac.png`));
const PICTURES = { "picture.png": story(1), "before.png": story(1), "after.png": story(2) };
const filesFor = (visit, more) => ({ "index.html": pageWith("/progression-tracker.js", '<body><script src="/tells.js"></script>'), ...scripts("progression-tracker.js", "seen.js"), ...filesOf("lib/"), ...PICTURES, "visit.json": asks(visit, more), ...under(reader().files) });

/** Visits a page again and again with the same browser's data. */
async function visits(t, files) {
  const page = await givenOut(t, files), profile = join(folderFor(t), "profile");
  return async (visit, more = {}, { gently = true, where: wanted = "/told" } = {}) => {
    files["visit.json"] = asks(visit, more);
    const { where, what } = await page.visit(profile, () => page.get(LIMIT), { gently });
    assert.equal(where, wanted, JSON.stringify(what));
    return what;
  };
}

test("what version 0.4.0 kept is there: the session goes on and ends, the list is as it was, and the two settings that are no more are passed over", { skip: skip || noVersion04() }, async (t) => {
  const left = filesIn(join(TREE, "tests/from_0_4_0/folder")), folder = Object.fromEntries(Object.entries(left).map(([name, data]) => [`folder/${name}`, data]));
  const SETTINGS = { started: true, only_while_fighting: true };
  const visit = await visits(t, { ...filesFor("from04"), ...version04(), ...folder });
  const { found, data, files, finished } = await visit("from04", { files: Object.keys(left) });
  assert.deepEqual(found, { settings: SETTINGS, overview: true, order: ["debugger", "market_analyzer", "party_quester", "progression_tracker"] });
  const before = String(left["plugin-data/progression_tracker/sessions.jsonl"]), current = JSON.parse(left["plugin-data/progression_tracker/current.json"]);
  const { seconds, status, ...had } = data, { seconds: lasted, ...was } = current;
  assert.deepEqual([had, status, seconds >= lasted], [{ ...was, time: "mixed" }, "waits", true]); // the seconds from before were counted by another rule
  assert.deepEqual([Object.keys(files), finished], [["sessions.jsonl"], null]);
  assert.ok(files["sessions.jsonl"].startsWith(before));
  const [line, ...none] = files["sessions.jsonl"].slice(before.length).split("\n"), { ended, seconds: whole, ...rest } = JSON.parse(line);
  assert.deepEqual([rest, none, whole >= lasted, typeof ended], [{ ...was, time: "mixed" }, [""], true, "string"]);
  const { data: shown, ...later } = await visit("later", { button: "Start session" });
  assert.deepEqual([shown, later], [null, { settings: SETTINGS, files, finished: null }]);
});

test("whatever was left of a session is there once", { skip: skip || noVersion04() }, async (t) => {
  const { cases } = JSON.parse(readFileSync(join(TREE, "tests/kept-sessions.json"), "utf8"));
  const told = await played(t, { ...filesFor("cases", { cases }), ...version04() }, folderFor(t), LIMIT);
  // A large file is told by its size and its checksum
  const sum = (size) => createHash("sha256").update(`${"a".repeat(size - 1)}\n`).digest("hex"), large = (after) => Object.fromEntries(Object.entries(after).map(([name, is]) => [name, typeof is === "number" ? [is, sum(is)] : is]));
  assert.deepEqual(told.map((one, at) => [cases[at].what, one]), cases.map(({ what, after }) => [what, { shows: false, finished: null, same: true, files: large(after) }]));
});

test("a session that runs as the page goes away, or as the plugin is ended, comes back paused with what was saved", { skip }, async (t) => {
  const visit = await visits(t, filesFor("runs"));
  const { mesos, kept } = await visit("runs", { ends: "page" }, { gently: false, where: "/kill" });
  assert.equal(mesos, 1380);
  const { data: { status, ...data }, files } = await visit("later", { button: "Resume" });
  const same = ({ seconds, ...session }) => session;
  assert.deepEqual([status, same(data), Object.keys(files)], ["paused", same(kept), ["current.json"]]);
  assert.ok(data.seconds >= kept.seconds);

  const { again: { status: now, ...again }, ...ended } = await played(t, filesFor("runs", { ends: "plugin" }), folderFor(t), LIMIT);
  assert.deepEqual([ended.mesos, ended.finished, now, same(again)], [1380, null, "paused", same(ended.kept)]);
});

test("a session that runs as LeafPeek's own program breaks comes back paused, goes on, and is in the list once", { skip }, async (t) => {
  const files = { ...filesFor("breaks", { file: "breaking-worker.js" }), ...under(scripts("breaking-worker.js", "breaks.mjs")) };
  const { mesos, kept, again: { status, ...again }, list, finished } = await played(t, files, folderFor(t), LIMIT);
  const same = ({ seconds, ended, ...session }) => session;
  assert.deepEqual([mesos, status, same(again), finished], [1380, "paused", same(kept), null]);
  const [line, ...none] = list["sessions.jsonl"].split("\n");
  assert.deepEqual([Object.keys(list), same(JSON.parse(line)), none], [["sessions.jsonl"], same(kept), [""]]);
});

test("in a page from before an update it cannot be started again and says so, and its session is there once the page is loaded anew", { skip }, async (t) => {
  const files = { ...filesFor("old_page"), ...under(reader().files, "2-0") };
  // As the page asks for this, the older version goes
  Object.defineProperty(files, "new-version", { enumerable: true, get() {
    for (const name of Object.keys(files)) if (name.startsWith("reader/1-0/")) delete files[name];
    return "gone";
  } });
  const visit = await visits(t, files), { mesos, problem, kept, finished } = await visit("old_page", { versions: ["1-0", "2-0"] });
  assert.deepEqual([mesos, finished], [1380, null]);
  assert.equal(problem, "Progression Tracker could not be loaded: plugin-frame.html could not be loaded (404). LeafPeek tries it again. If that does not help, load the page anew.");
  const { data: { status, ...data }, files: left } = await visit("later", { button: "Resume", versions: ["2-0"] });
  assert.deepEqual([status, data, Object.keys(left)], ["paused", kept, ["current.json"]]);
});

/** It has everything read that LeafPeek can read. */
const READS_EVERYTHING = `/* leafpeek-plugin\nname: reads_everything\ntitle: Reads everything\nversion: 1.0.0\nkit: 1\nreads: [gain_messages, shop, player_shop, inventory, descriptions, to_sell, dragged_item, character_info]\n*/
export default ({ draw }) => { draw(() => []); };`;

test("its numbers are the same whatever else is turned on and off", { skip }, async (t) => {
  const numbers = [0, 1, 2, 3, 4, 5, 6, 2, 1], pictures = numbers.map((number) => `/story-${number}.png`);
  const files = { ...filesFor("beside", { file: "shut-in-worker.js", pictures, turns: [[], [1, 3, 4, 7]] }), ...Object.fromEntries(numbers.map((number) => [`story-${number}.png`, story(number)])),
    ...under({ ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "reads-everything.js": READS_EVERYTHING, "plugins.json": '{"ours": ["own-progression_tracker.js"], "files": ["reads-everything.js"]}' }) };
  const [alone, beside] = await played(t, files, folderFor(t), LIMIT);
  assert.ok(alone.rows.at(-1).mesos >= 1380);
  assert.deepEqual(beside.rows, alone.rows);
  // How many areas are not read since nobody needs them: with the other plugin there are fewer
  assert.equal(alone.unread.length, 1);
  assert.ok(beside.unread.length === 2 && beside.unread[0] < beside.unread[1], beside.unread.join());
});

test("a message from while it was off is never counted", { skip }, async (t) => {
  assert.deepEqual(await played(t, filesFor("was_off"), folderFor(t), LIMIT), [1380, 0]);
});
