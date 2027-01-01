// The Debugger is a file that LeafPeek's reader starts shut in, as it does a stranger's. What it draws is held by its two answer books (plugins/test/debugger-book.test.ts), and what a copy of it draws by built-as-a-strangers.test.mjs.
// Here is what a player does with it in a page.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const LIMIT = 120; // seconds for one visit
const under = (files) => Object.fromEntries(Object.entries(files).map(([name, data]) => [`reader/1-0/${name}`, data]));
const asks = (visit, more = {}) => JSON.stringify({ visit, plugin: "debugger", ...more });
const filesFor = (visit, more) => ({ "index.html": pageWith("/debugger.js", '<body><script src="/tells.js"></script>'), ...scripts("debugger.js", "seen.js"), ...filesOf("lib/"), "picture.png": picture("windows.png"),
  "visit.json": asks(visit, more), ...under(reader().files) });

test("it is off until the player turns it on, shows what the picture holds, is there at the next visit, and its frame goes when it is turned off", { skip }, async (t) => {
  const files = filesFor("first"), page = await givenOut(t, files), profile = join(folderFor(t), "profile");
  const visit = async () => { const { where, what } = await page.visit(profile, () => page.get(LIMIT), { gently: true }); assert.equal(where, "/told", JSON.stringify(what)); return what; };
  const { panel, shapes, ...told } = await visit();
  assert.deepEqual(told, { before: [false, "", "leafpeek", 0], frames: 1, finished: null });
  const [lines, labels] = [panel, shapes].map((all) => JSON.stringify(all));
  for (const read of ["Made wares 4 Sale", "Quarmby7", "1. Moon Rock #4010107, 1 for 33,333 mesos", "2. Blue Moon, 1 for 1,111 mesos"]) assert.ok(lines.includes(read), `${read}: ${lines}`);
  for (const read of ["Victoria Road: Kerning City", "1381", "985"]) assert.ok(labels.includes(read), `${read}: ${labels}`);

  files["visit.json"] = asks("later");
  assert.deepEqual(await visit(), { on: true, gone: 1, readsOn: true, finished: null });
});

/** It says what it is told of. */
const ASKS_NOTHING = `/* leafpeek-plugin\nname: asks_nothing\ntitle: Asks nothing\nversion: 1.0.0\nkit: 1\nreads: []\n*/
export default ({ draw, data }) => { let told = null; draw(({ values, areas, unread }) => { told = { values: Object.keys(values).sort(), areas: Object.keys(areas).sort(), unread: unread.length }; return []; }); data(() => told); };`;

test("while it has everything read, a plugin that asks for nothing is told of the status bar, the map, the world and the channel alone", { skip }, async (t) => {
  const files = { ...filesFor("beside", { file: "shut-in-worker.js" }), ...under({ ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "asks-nothing.js": ASKS_NOTHING,
    "plugins.json": '{"ours": ["own-debugger.js"], "files": ["asks-nothing.js"]}' }) };
  const { values } = await played(t, files, folderFor(t), LIMIT);
  assert.deepEqual(values.filter((name) => /shop|inventory|description|equipment|gain|sell|dragged|character_info/.test(name)), []);
  assert.ok(["hp", "level", "map"].every((name) => values.includes(name)), values.join(", "));
});
