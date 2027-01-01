// Party Quester is a file that LeafPeek's reader starts shut in, as it does a stranger's, and it was a part of the program before. Here is each way by which something reaches it in a page, or it reaches somebody: a player notices no
// difference. What it says to each message is held by its answer book (plugins/test/books.test.ts), and that it is a stranger's equal by built-as-a-strangers.test.mjs.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { policyOf } from "../../tools/reader-page.mjs";
import { filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const LIMIT = 180; // seconds for one visit
const NAMES = ["Mjirthagon", "Pljinkettsby", "Vexqrell"];
const under = (version, files) => Object.fromEntries(Object.entries(files).map(([name, data]) => [`reader/${version}/${name}`, data]));
/** A picture without a map, for the visits that type numbers. On windows.png the map reads: it is Kerning City, outside of the quest, where the plugin offers no field and forgets what was typed a moment before. */
const NO_MAP = { "picture.png": picture("nothing.png") };
const filesFor = (visit, more = {}) => ({ "index.html": pageWith("/party-quester.js", '<body><script src="/tells.js"></script>'), ...scripts("party-quester.js", "seen.js"), ...filesOf("lib/"), "picture.png": picture("windows.png"),
  "visit.json": JSON.stringify({ visit, names: NAMES, ...more }), ...under("1-0", reader().files) });

test("all that reached it in the program reaches it shut in, and what a player set is there at the next visit", { skip }, async (t) => {
  const files = { ...filesFor("ways"), ...NO_MAP }, page = await givenOut(t, files), profile = join(folderFor(t), "profile");
  const visit = async () => { const { where, what } = await page.visit(profile, () => page.get(LIMIT), { gently: true }); assert.equal(where, "/told"); return what; };
  const { lines, ...told } = await visit();
  assert.deepEqual(told.checking.slice(1), [0, 0]); // while the page checks, no plugin runs
  assert.deepEqual(told.entry, ["Party Quester", "Party", "leafpeek", ""]);
  assert.deepEqual(told.order, ["debugger", "market_analyzer", "party_quester", "progression_tracker"]);
  assert.equal(told.asked, null); // what a site's page of the party goes by. No map of the quest is on the picture
  assert.deepEqual([told.typed.count, told.typed.how, told.clicked.count], [12, "typed", 0]);
  assert.deepEqual(told.overlay, [[[true, "Party Quester"]], [[true, "Party Quester"]]]);
  assert.equal(told.fromTheOverlay.count, 0);
  assert.equal(told.turnedOnAgain, false); // whoever turned it off has no party there until the page hands it over again, as before
  assert.equal(typeof told.cameBack, "string");
  assert.equal(told.finished, null);
  assert.ok(lines.length > 0);
  // LeafPeek's own lines. The plugin's are in its own log, which plugins/test/party-quester.test.ts looks at
  for (const name of NAMES) assert.ok(!lines.some((line) => line.includes(name)), `a log names a player of the party: ${lines.find((line) => line.includes(name))}`);

  files["visit.json"] = JSON.stringify({ visit: "later" });
  assert.deepEqual(await visit(), { on: false, problem: "", frames: 0, again: "", finished: null });
});

test("a player's file takes its place and gives it back, by the messages of the reader's worker, and is there at the next visit until it is removed", { skip }, async (t) => {
  const files = filesFor("stands_in"), page = await givenOut(t, files), profile = join(folderFor(t), "profile");
  const visit = async () => { const { where, what } = await page.visit(profile, () => page.get(LIMIT), { gently: true }); assert.equal(where, "/told"); return what; };
  assert.deepEqual(await visit(), { look: ["party_quester", "Mine", "Party Quester", [], null, true], loaded: { answer: null }, title: "Party Quester", handed: ["names", "not running", null], back: { answer: null }, unsaid: "The file asks for more than you were told. Look at it once more.", finished: null });
  files["visit.json"] = JSON.stringify({ visit: "stood_in" });
  assert.deepEqual(await visit(), { apart: true, left: [], finished: null });
});

test("when LeafPeek breaks while a player's file is loaded, replaced or removed, the browser has the whole of it, and nothing of a removed one", { skip }, async (t) => {
  const more = { file: "breaking-worker.js" }, files = { ...filesFor("breaks_over_a_file", { ...more, does: "1.0.0" }), ...under("1-0", { ...scripts("breaking-worker.js", "breaks.mjs") }) };
  const page = await givenOut(t, files), profile = join(folderFor(t), "profile");
  const visit = async (does) => {
    files["visit.json"] = JSON.stringify({ visit: "breaks_over_a_file", ...more, does });
    const { where, what } = await page.visit(profile, () => page.get(LIMIT), { gently: true });
    assert.equal(where, "/told", JSON.stringify(what));
    return what;
  };
  const broke = { answer: { answer: null }, faults: 1, finished: null }, kept = (version) => ({ from: "file", kept: [[version, true, false, ""]] });
  assert.deepEqual(await visit("1.0.0"), { found: ["leafpeek", null], ...broke, ...kept("1.0.0") });
  assert.deepEqual(await visit("1.1.0"), { found: ["file", 1], ...broke, ...kept("1.1.0") });
  assert.deepEqual(await visit("remove"), { found: ["file", 2], ...broke, from: "leafpeek", kept: [] });
  assert.deepEqual(await visit(), { found: ["leafpeek", null], from: "leafpeek", kept: [], finished: null });
});

test("after a fault of LeafPeek's it runs again, and has the party", { skip }, async (t) => {
  // `frames`: its own and the Progression Tracker's, and none from before the fault
  const files = { ...filesFor("fault", { file: "breaking-worker.js" }), ...under("1-0", { ...scripts("breaking-worker.js", "breaks.mjs") }) };
  assert.deepEqual(await played(t, files, folderFor(t), LIMIT), { on: true, problem: "", frames: 2 });
});

test("a page that is open while the site gets a new version keeps it running, says why a new start fails, and has it again once it is loaded anew", { skip }, async (t) => {
  const files = { ...filesFor("deployed", { versions: ["1-0", "2-0"] }), ...NO_MAP, ...under("2-0", reader().files) };
  // As the page asks for this, the older version goes
  Object.defineProperty(files, "new-version", { enumerable: true, get() {
    for (const name of Object.keys(files)) if (name.startsWith("reader/1-0/")) delete files[name];
    return "gone";
  } });
  const page = await givenOut(t, files), profile = join(folderFor(t), "profile"), visit = async () => (await page.visit(profile, () => page.get(LIMIT), { gently: true })).what;
  const { why, ...told } = await visit();
  assert.deepEqual(told, { gone: "gone", oldFrame: 404, goesOn: 12, others: [true, "", true], readsOn: true, finished: null });
  assert.equal(why, "Party Quester could not be loaded: plugin-frame.html could not be loaded (404). LeafPeek tries it again. If that does not help, load the page anew.");
  // The page is loaded anew, and starts the new version
  files["visit.json"] = JSON.stringify({ visit: "later", versions: ["2-0"] });
  const { on, problem, again, finished } = await visit(); // `on` is as the settings had it, before the visit turns anything on
  assert.deepEqual([on, problem, again, finished], [true, "", "", null]);
});

/** With the first thing that it is handed it reads a file, and with the second it does nothing else for a second. So the answer comes while it is busy, and more is handed over than may wait for it. */
const BUSY = `/* leafpeek-plugin\nname: busy\ntitle: Busy\nversion: 1.0.0\nkit: 1\nreads: []\n*/
export default async ({ data, files, handed }) => { let last = null, read = null, got = 0; await files.write("a.txt", "kept");
  handed(({ number }) => { [last, got] = [number, got + 1]; if (number === 0) void files.read("a.txt").then((text) => { read = text; }); if (number === 1) { const end = Date.now() + 1000; while (Date.now() < end); } });
  data(() => ({ last, read, got })); };`;

test("what a page hands a busy plugin and the answer about one of its files both arrive", { skip }, async (t) => {
  const files = { ...filesFor("busy", { file: "shut-in-worker.js" }), ...under("1-0", { ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "busy.js": BUSY, "plugins.json": '{"ours": ["busy.js"], "files": []}' }) };
  // `all`: whether it got each of them. Then it was not behind, and this shows nothing
  assert.deepEqual(await played(t, files, folderFor(t), LIMIT), { last: 29, read: "kept", all: false });
});

test("where the web server gives out a page in the place of its file, LeafPeek says so and does not start without it", { skip }, async (t) => {
  const files = { ...filesFor("foreign"), "reader/1-0/own-party_quester.js": "<!doctype html>\n<title>A site</title>\n" };
  assert.match((await played(t, files, folderFor(t), LIMIT)).why, /The file of one of LeafPeek's own plugins holds no plugin\. The web server may have given out something else in its place\./);
});

test("where the browser shows no frame, its page and the overlay say so within seconds and later why it was given up, and everything else goes on", { skip }, async (t) => {
  const policies = (address, host, files) => policyOf(address, host, files)?.replace(address.endsWith("index.html") ? /; frame-src [^;]*/ : /$^/, "") ?? null;
  const page = await givenOut(t, filesFor("blocked"), { policies });
  const { what: { why, soon, seconds, ...told } } = await page.visit(join(folderFor(t), "profile"), () => page.get(LIMIT), { gently: true });
  t.diagnostic(`said after ${soon.toFixed(1)} s, and given up after ${seconds.toFixed(0)} s`);
  assert.ok(soon < 40, `${soon} s`); // five looks and the next step. Under a heavy load looks come late, and those do not count
  assert.ok(seconds > 80, `${seconds} s`); // the sentence ends nothing sooner
  const sentence = "The browser does not seem to start it. LeafPeek goes on trying.";
  assert.deepEqual(told, { first: [true, sentence, sentence], sameRun: true, others: [true, "", true], on: true, readsOn: true, sharing: true });
  assert.equal(why, "Party Quester could not be loaded: the browser does not start what it runs in, or that does not answer. LeafPeek tries it again. If that does not help, load the page anew.");
});
