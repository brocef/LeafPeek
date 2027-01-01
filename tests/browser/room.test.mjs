// Who may use how much of the room in a player's browser, and what happens when one store is full, with LeafPeek's whole reader in a real browser: over what version 0.4.0 can have kept, and beside a plugin from a file that takes
// all it can get (docs/browser-reader.md, "Who gives up room first").
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";
import { plugin } from "./beside-the-reader.mjs";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, script, scripts, TESTS, triedReader } from "./page.mjs";
import { noVersion04, version04 } from "./version-04.mjs";

const skip = noBrowser() || noLibrary() || noReader() || noVersion04();
const LIMIT = 60, LONGEST_LOOK = 50; // seconds for one word of the browser, and milliseconds for which a save may hold LeafPeek up
const RECORDS = "plugin-data/market_analyzer/scans.sqlite3", SESSION = "plugin-data/progression_tracker/current.json", SETTINGS = "settings/plugins/market_analyzer.yaml";
const FULL = [{ what: "databases", plugin: "market_analyzer" }], START = ["send", { type: "click", plugin: "progression_tracker", id: "Start session" }];

/** Records of version 0.4.0 with old visits on top, until the file has nearly so many bytes and not more. */
function records(folder, most) {
  const path = join(folder, "records.sqlite3");
  writeFileSync(path, readFileSync(join(TESTS, "from_0_4_0", "folder", RECORDS)));
  const database = new DatabaseSync(path), size = () => database.prepare("select page_count * page_size as size from pragma_page_count, pragma_page_size").get().size;
  const now = Date.now() / 1000;
  database.exec("pragma synchronous = off; begin");
  database.prepare("update visits set started = started - 1.8e9 + ?1, seen = seen - 1.8e9 + ?1").run(now - 86_400);
  const first = database.prepare("select max(id) as id from visits").get().id + 1, count = 1000;
  for (let from = first; size() < most - 3_000_000; from += count) {
    const numbers = `with recursive n(i) as (select 0 union all select i + 1 from n where i < ${count - 1})`;
    database.exec(`${numbers} insert into visits select ${from} + i, 'Seller ' || i, 'Windia', 1, 'Free Market', 'Made-up wares', ${now} - 4e7, ${now} - 4e7, 1, 0, 1 from n`);
    database.exec(`${numbers}, m(j) as (select 0 union all select j + 1 from m where j < 19) insert into listings select ${from} + i, 'Made-up item ' || (i * 20 + j), null, 'Etc', 1000 + j, 1, 1, 0, 1, null from n, m`);
  }
  // What the shop in the picture sells for 33,333 has sold for more lately
  database.exec(`insert into sales select id, 'Moon Rock', null, 'Etc', 44444, 5, ${now - 90_000} from visits where id < 4`);
  database.exec("commit");
  database.close();
  const bytes = readFileSync(path);
  assert.ok(bytes.length <= most && bytes.length > most - 3_000_000, `${bytes.length} bytes`);
  return bytes;
}
const sum = (bytes) => createHash("sha256").update(bytes).digest("hex");

/** Has a new browser do these things one after the other, and gives what came of each. */
async function does(t, steps, files = {}) {
  const folder = folderFor(t), inside = { ...triedReader().files, ...scripts("room-worker.js", "shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "plugins.json": '{"ours": ["own-progression_tracker.js"], "files": []}' };
  const page = { "index.html": pageWith("/room.js", '<body><script src="/tells.js"></script>'), "room.js": script("room.js"), "what.json": JSON.stringify(steps), "shop.png": picture("shop.png"), ...filesOf("lib/"), ...version04(), ...files };
  return played(t, { ...page, ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])) }, folder, LIMIT);
}

const PRICES = ["shows", "market_analyzer", "33,333, market sold 44,444"], RUNS = ["shows", "progression_tracker", `"End"`], DAYS = ["setting", "market_analyzer", "lookback_days"];
/** Keeps nothing, and is still not let in when there is no room. */
const SMALL = plugin("small", "export default () => {};");
const SETS = ["send", { type: "setting", owner: "market_analyzer", name: "lookback_days", value: 14 }];

test("a store of 199 MB of version 0.4.0 opens and shows prices, it alone gets nothing new and the player is told so, and settings and sessions are kept", { skip }, async (t) => {
  const bytes = records(folderFor(t), 199_000_000), own = [bytes.length, sum(bytes)];
  const visit = [["starts"], PRICES, ["heldBack", FULL]], load = ["refuses", "/small.js"], after = [["kept", [SETTINGS, SESSION]], ["copies", [RECORDS]]];
  const said = await does(t, [["keeps", [[RECORDS, "/records"]]], ...visit, load, ["anew"], SETS, START, RUNS, ...after, ["longest"], ["finish"], ...visit, RUNS, DAYS, ["finish"], ["copies", [RECORDS]]], { records: bytes, "small.js": SMALL });
  const [, begun, , told, refused, , , , , kept, copies, longest, finished, , , again, , days, last, atTheEnd] = said;
  assert.deepEqual([begun.state, begun.lost, begun.empty], ["on", [], false]);
  assert.equal(told.state, "on");
  assert.match(told.words.join(), /^The Market Analyzer's records are full and get no new ones\. .*Everything else is saved\.$/);
  assert.match(refused, /^LeafPeek has no room for it in this browser: each plugin from a file needs 5\.0 MB free for what it keeps, and \d+\.\d MB are missing\.$/);
  assert.ok(kept.every((size) => size > 0));
  // What was kept of it is what version 0.4.0 left, to the last byte, in both copies
  for (const { found } of [...copies, ...atTheEnd]) assert.deepEqual(found[RECORDS], own);
  assert.deepEqual([finished, again.words, days, last], [null, told.words, 14, null]);
  t.diagnostic(`held up by a save for ${longest.toFixed(1)} ms at most`);
  assert.ok(longest <= LONGEST_LOOK, `${longest} ms`);
});

test("a session that ends while the records are full is there at the next visit, also when the list of sessions passes 1 MB with it", { skip }, async (t) => {
  const LIST = "plugin-data/progression_tracker/sessions.jsonl", FULL_LIST = "plugin-data/progression_tracker/sessions-1.jsonl", line = readFileSync(join(TESTS, "from_0_4_0", "folder", LIST), "utf8").trimEnd() + "\n", bytes = records(folderFor(t), 199_000_000);
  const lines = line.repeat(Math.floor(1_000_000 / Buffer.byteLength(line))), list = Buffer.from(lines.slice(0, -1) + " ".repeat(1_000_000 - Buffer.byteLength(lines)) + "\n"), END = ["send", { type: "click", plugin: "progression_tracker", id: "End" }], NEW = ["shows", "progression_tracker", "Start session"];
  const said = await does(t, [["keeps", [[RECORDS, "/records"], [LIST, "/list"]]], ["starts"], ["heldBack", FULL], START, RUNS, ["kept", [SESSION]], END, ["kept", [FULL_LIST]], ["finish"], ["last", LIST], ["copies", [SESSION, RECORDS, FULL_LIST]], ["starts"], NEW, ["finish"], ["last", LIST]], { records: bytes, list });
  const [, begun, , , , , , , finished, last, copies, , , , atTheEnd] = said;
  assert.deepEqual([begun.lost, finished], [[], null]);
  assert.equal(list.length, 1_000_000);
  const [session] = last.map((one) => JSON.parse(one));
  assert.ok(Math.abs(Date.now() - Date.parse(session.ended)) < 3_600_000, `${session.ended} is no session of this test`);
  assert.deepEqual([last[1], ...atTheEnd], [last[0], last[0], last[0]]); // in both copies, once and for good
  for (const { found } of copies) assert.deepEqual(found, { [SESSION]: null, [RECORDS]: [bytes.length, sum(bytes)], [FULL_LIST]: [list.length, sum(list)] });
});

test("with 1,995 files ten new ones of settings and sessions are kept, and a new picture of an item is not until there is room", { skip }, async (t) => {
  const few = (name, count, from = 0) => Array.from({ length: count }, (_, n) => [name.replace("#", String(from + n)), 100]);
  const news = [...few("settings/plugins/new-#.yaml", 5), ...few("plugin-data/progression_tracker/new-#.json", 5)], names = news.map(([path]) => path), PICTURE = "items/new.png";
  const said = await does(t, [["keeps", few("items/#.png", 1995)], ["starts"], ["refuses", "/small.js"], START, ["kept", [SESSION]], ["write", news], ["kept", names], ["write", [[PICTURE, 100]]], SETS,
    ["heldBack", [{ what: "pictures", plugin: null }]], ["kept", [SETTINGS]], ["copies", [PICTURE]],
    ["write", few("items/#.png", 40).map(([path]) => [path, null])], ["kept", [PICTURE]], ["heldBack", []], ["finish"]], { "small.js": SMALL });
  const [, begun, refused, , , , kept, , , told, , copies, , later, , finished] = said;
  assert.ok(begun.state === "on" && begun.files >= 1995 && begun.files < 2000, JSON.stringify(begun)); // the first save can have come already, with LeafPeek's own few
  assert.match(refused, /^LeafPeek has no room for it in this browser: it already keeps too many files, by \d+\.$/);
  assert.deepEqual(kept, names.map(() => 100));
  assert.equal(told.state, "on");
  assert.match(told.words.join(), /^LeafPeek has no room for new small pictures of items/);
  for (const { count, found } of copies) assert.ok(count >= 2005 && found[PICTURE] === null, `${count} files`);
  assert.deepEqual([later, finished], [[100], null]);
});

/** Writes files of 1 MB until it is refused, once it is clicked. */
const GREEDY = `export default ({ data, draw, files }) => { let wrote = 0, why = null; data(() => ({ wrote, why }));
  draw(() => [{ type: "row", pieces: [{ button: "Go", id: "go", action: async () => { try { for (;; wrote += 1) await files.write(wrote + ".txt", "x".repeat(1_000_000)); } catch (error) { why = String(error.message); } } }] }]); };`;

// With more than 175 MB it would not be let in. So there are some more records once it is there
for (const [much, most, more, fits] of [["10 MB", 10_000_000, [], [5, 5]], ["175 MB", 174_900_000, [["plugin-data/market_analyzer/more.sqlite3", 3_100_000]], [1, 4]]]) {
  test(`beside a plugin from a file that writes until it is refused, with ${much} of LeafPeek's own, the running session is saved and there after a reload`, { skip }, async (t) => {
    const bytes = records(folderFor(t), most);
    const said = await does(t, [["keeps", [[RECORDS, "/records"]]], ["starts"], PRICES, ["loads", "/greedy.js"], ["write", more], ["shows", "greedy", "Go"], ["send", { type: "click", plugin: "greedy", id: "go" }], ["data", "greedy", "why"], ["noRoom", "greedy"],
      START, RUNS, ["kept", [SESSION, "loaded/greedy/data/0.txt"]], ["finish"], ["starts"], RUNS, ["finish"]], { records: bytes, "greedy.js": plugin("greedy", GREEDY) });
    const [, , , , , , , { wrote, why }, , , , kept, finished, , , last] = said;
    t.diagnostic(`${bytes.length + more.reduce((sum, [, size]) => sum + size, 0)} bytes of records, and ${wrote} files were written`);
    assert.match(why, /there is no room for it/);
    assert.ok(wrote >= fits[0] && wrote <= fits[1], `${wrote} files`);
    assert.ok(kept[0] > 0 && kept[1] === 1_000_000);
    assert.deepEqual([finished, last], [null, null]);
  });
}
