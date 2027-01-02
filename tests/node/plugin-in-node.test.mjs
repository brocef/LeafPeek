// What runs a plugin's file in Node for `leafpeek run` (web/plugin-kit/built/node.mjs), spoken to as LeafPeek does: one message a line. rust/leafpeek/tests/with_node.rs has it with LeafPeek itself.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { createInterface } from "node:readline";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { manifestOf } from "@leafpeek/plugin-kit/running";
import { event, play, state } from "@leafpeek/plugin-kit/testing";
import { notForTests } from "../../tools/build-store.mjs";

const TREE = join(import.meta.dirname, "..", "..");
const KIT = join(TREE, "web", "plugin-kit", "built", "node.mjs");
const TABLES = join(TREE, "leafpeek", "tables");
const HELLO = { type: "hello", protocol: 1, leafpeek: "0.5.0", data_folder: "/made/up", settings: {} };
const GOODBYE = { type: "goodbye" };
const LIMIT = 30_000; // a safety net: nothing here takes nearly so long

const code = (body, manifest = "") => `/* leafpeek-plugin\nname: made_up\ntitle: Made Up\nversion: 1.0.0\nkit: 1\nreads: []\n${manifest}*/\n${body}`;

/** Starts a plugin's file. `given`: what LeafPeek read in the manifest, where it is more than nothing. */
function started(t, file, given = {}) {
  const manifest = createHash("sha256").update(manifestOf(readFileSync(file, "utf8")) ?? "").digest("hex");
  const words = { file, events: [], reads: [], local_settings: [], database: false, room_for_databases: null, tables: [], tables_folder: TABLES, manifest, ...given };
  const child = spawn(process.execPath, [KIT, JSON.stringify(words)], { stdio: "pipe", timeout: LIMIT, killSignal: "SIGKILL" });
  t.after(() => child.kill("SIGKILL"));
  const log = [];
  createInterface({ input: child.stderr }).on("line", (line) => log.push(line));
  const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]();
  return {
    child,
    log,
    say: (...messages) => messages.forEach((message) => child.stdin.write(`${JSON.stringify(message)}\n`)),
    drawing: async () => {
      const { value, done } = await lines.next();
      assert.ok(!done, `it ended: ${log.join("\n")}`);
      return JSON.parse(value);
    },
    ended: once(child, "close").then(([exit]) => exit),
  };
}

/** A folder with a space and a letter beyond ASCII in its path, as a person's can have. */
function folder(t) {
  const made = mkdtempSync(join(tmpdir(), "leafpeek plügins "));
  t.after(() => rmSync(made, { recursive: true, force: true, maxRetries: 10 }));
  return made;
}

function plugin(t, body, manifest) {
  const file = join(folder(t), "made up.js");
  writeFileSync(file, code(body, manifest));
  return file;
}

const shows = (expression) => `export default (leafpeek) => leafpeek.draw((state) => [{ type: "notice", text: JSON.stringify(${expression}) }]);`;

test("the examples draw what they draw in a test", async (t) => {
  const row = { name: "Red Potion", id: null, category: null, count: 1, per_bundle: 1, price: 90, sold: false, place: [10, 5, 100, 20] };
  const area = { x: 300, y: 200, width: 3, height: 4, reason: "", scale: 2 };
  const now = state({ level: 12, player_shop: { title: null, seller: null, rows: [row] } }, { areas: { player_shop: area } });
  for (const [name, given, settings] of [["kill-counter.js", { events: ["exp_received"] }, {}], ["price-watch.js", { reads: ["player_shop"] }, { most: 5000 }]]) {
    const file = join(TREE, "examples", "plugins", name);
    const messages = [event("exp_received", { amount: 40 }), now, now];
    const { drawings, log } = play(pathToFileURL(file), messages, { where: "program" });
    const run = started(t, file, given);
    run.say({ ...HELLO, settings }, ...messages);
    assert.deepEqual([await run.drawing(), await run.drawing()], drawings.slice(1));
    run.say(GOODBYE);
    assert.deepEqual([await run.ended, run.log, log], [0, [], []]);
  }
});

test("a plugin has what it has in a test, and nothing else of Node's", async (t) => {
  // Every name that is there by any of its ways, but for what a test alone brings along
  const names = `Object.getOwnPropertyNames(globalThis).sort()`;
  const kinds = `["process", "fetch", "require", "module", "Buffer", "global", "performance", "queueMicrotask", "URL", "Worker", "WebSocket"].map((name) => typeof globalThis[name]).concat(typeof process, typeof fetch, typeof require, typeof Buffer, typeof global, typeof setTimeout, typeof console.log)`;
  const file = plugin(t, shows(`[${names}, ${kinds}]`));
  const { last } = play(pathToFileURL(file), [state()]);
  const run = started(t, file);
  run.say(HELLO, state());
  const [found, ofKinds] = JSON.parse((await run.drawing()).panel[0].text);
  assert.deepEqual([found, ofKinds], JSON.parse(last.panel[0].text));
  assert.deepEqual(ofKinds, [...Array(16).fill("undefined"), "function", "function"]);
});

test("whoever asks for a database learns whether it is the manifest's line that is missing", async (t) => {
  const opens = `export default async (leafpeek) => { let why; await leafpeek.database.open("a.sqlite3").catch((error) => { why = error.message; }); leafpeek.draw(() => [{ type: "notice", text: why }]); }`;
  for (const [database, why] of [[false, /Add the line "database: true" to it$/], [true, /^leafpeek\.database\.open: the plugin has no place for files here/]]) {
    const run = started(t, plugin(t, opens), { database });
    run.say({ ...HELLO, data_folder: undefined }, state());
    assert.match((await run.drawing()).panel[0].text, why);
  }
});

test("it gets its tables, its settings and where it runs, and a local setting that is missing is explained", async (t) => {
  const body = shows(`[leafpeek.where, leafpeek.version, leafpeek.settings.goal, leafpeek.items.npcPrice("Brown Skullcap"), Math.abs(leafpeek.clock.seconds() - ${Date.now() / 1000}) < 600]`);
  const run = started(t, plugin(t, body), { tables: ["items"] });
  run.say({ ...HELLO, settings: { goal: 7 } }, state());
  assert.equal((await run.drawing()).panel[0].text, '["program","0.5.0",7,300,true]');
  const other = started(t, plugin(t, shows("leafpeek.settings.folder")), { local_settings: ["folder"] });
  other.say(HELLO, state());
  assert.match((await other.drawing()).panel[0].pieces[0].text, /folder is there only in local development/);
  const none = started(t, plugin(t, shows("leafpeek.maps.byId(1)")), { tables: ["items"] });
  none.say(HELLO, state());
  assert.match((await none.drawing()).panel[0].pieces[0].text, /name it in the manifest, as in "tables: \[maps\]"/);
});

test("what it prints goes into its log, and never among the messages", async (t) => {
  const run = started(t, plugin(t, `console.log("begun\\nin two lines", { a: 1 });\n${shows("1")}`));
  run.say(HELLO, state());
  assert.equal((await run.drawing()).type, "draw");
  run.say(GOODBYE);
  assert.equal(await run.ended, 0);
  assert.deepEqual(run.log, ["begun", 'in two lines {"a":1}']);
});

test("an error in a timer or a promise is told in the log, and the plugin goes on", async (t) => {
  const run = started(t, plugin(t, `export default ({ draw, on }) => {
  let failed = 0;
  on("died", () => {
    setTimeout(() => { failed += 1; throw new Error("in a timer"); }, 0);
    Promise.resolve().then(() => { failed += 1; throw new Error("in a promise"); });
  });
  draw(() => [{ type: "notice", text: String(failed) }]);
};`), { events: ["died"] });
  run.say(HELLO, event("died"));
  // Each state brings a drawing, so this waits for the two and for nothing else
  let shown;
  do {
    run.say(state());
    shown = (await run.drawing()).panel[0].text;
  } while (shown !== "2");
  run.say(GOODBYE);
  assert.equal(await run.ended, 0);
  assert.deepEqual(run.log.filter((line) => line.startsWith("Error: ")).sort(), ["Error: in a promise", "Error: in a timer"]);
  assert.ok(run.log.some((line) => /made(%20| )up\.js:1[01]:/.test(line)), run.log.join("\n"));
  assert.ok(!run.log.join().includes("leafpeek-plays"));
});

test("a plugin that does not start stays and shows why, also after more messages", async (t) => {
  for (const [body, why] of [
    ["export default () => { leafpeek.paint(); };", /ReferenceError: leafpeek is not defined/],
    [`import "node:fs";\nexport default () => {};`, /a plugin's file imports nothing/],
    ["export default () => {", /SyntaxError/],
    ["export default 5;", /gives no function as its default/],
    [`export default ({ on }) => on("died", () => {});`, /the manifest does not name under "events"/],
    ["export default async () => { await null; throw new Error('made up'); };", /Error: made up/],
  ]) {
    const run = started(t, plugin(t, body));
    run.say(HELLO, state(), { type: "settings", settings: {} }, state());
    const drawing = await run.drawing();
    assert.deepEqual([drawing.shapes, drawing.panel.length, drawing.panel[0].tone], [[], 1, "bad"]);
    assert.match(drawing.panel[0].pieces[0].text, why);
    run.say(GOODBYE);
    assert.equal(await run.ended, 0);
    assert.match(run.log.join("\n"), why);
  }
});

test("its files lie in its folder, are read before anything is drawn, and are saved at its end though nobody waits", async (t) => {
  const file = plugin(t, `export default async ({ draw, end, files }) => {
  const before = await files.read("a.txt");
  draw(() => [{ type: "notice", text: String(before?.length) }]);
  end(() => { void files.write("a.txt", "x".repeat(1_000_000)); void files.append("b.txt", "more"); });
};`), data_folder = join(folder(t), "plugin-data", "made_up"), seen = [];
  for (let round = 0; round < 2; round += 1) {
    const run = started(t, file);
    run.say({ ...HELLO, data_folder }, state(), GOODBYE); // all at once: the plugin gets them one after the other
    seen.push((await run.drawing()).panel[0].text);
    assert.deepEqual([await run.ended, run.log], [0, []]);
  }
  assert.deepEqual(seen, ["undefined", "1000000"]);
  assert.deepEqual(readdirSync(data_folder).sort().map((name) => [name, readFileSync(join(data_folder, name), "utf8").length]), [["a.txt", 1_000_000], ["b.txt", 8]]);
});

const noStore = notForTests() ?? false;
/** What another SQLite finds in the file. */
function rowsAt(file) {
  const database = new DatabaseSync(file, { readOnly: true });
  try {
    assert.equal(database.prepare("pragma integrity_check").get().integrity_check, "ok");
    return database.prepare("select b from made order by rowid").all().map(({ b }) => b);
  } finally {
    database.close();
  }
}

test("its database lies in its folder, is there the next time, and has what the plugin changed at its very end", { skip: noStore }, async (t) => {
  const file = plugin(t, `export default async ({ database, draw, end }) => {
  const db = await database.open("made.sqlite3");
  db.run("create table if not exists made (b integer)");
  db.change("insert into made values (1)");
  draw(() => [{ type: "notice", text: String(db.ask("select count(*) as n from made")[0].n) + " " + db.most }]);
  end(() => { db.change("insert into made values (2)"); });
};`, "database: true\n"), data_folder = join(folder(t), "plugin-data", "made_up");
  for (const [room_for_databases, shown] of [[null, "1 5000000"], [180_000_000, "3 180000000"]]) {
    const run = started(t, file, { database: true, room_for_databases });
    run.say({ ...HELLO, data_folder }, state(), GOODBYE);
    assert.equal((await run.drawing()).panel[0].text, shown);
    assert.deepEqual([await run.ended, run.log], [0, []]);
  }
  assert.deepEqual([readdirSync(data_folder), rowsAt(join(data_folder, "made.sqlite3"))], [["made.sqlite3"], [1, 2, 1, 2]]);
});

/** It changes its database at each kill and waits for nothing. Its first row lies there before it draws. `end`: what it does at its end. */
const changesAtEach = (end) => `export default async ({ database, draw, end, on }) => {
  const db = await database.open("made.sqlite3");
  db.run("create table made (b integer)");
  await db.saved();
  on("died", () => { db.change("insert into made values (1)"); });
  draw(() => [{ type: "notice", text: String(db.ask("select count(*) as n from made")[0].n) }]);
  end(() => { ${end} });
};`;

test("when LeafPeek is gone without a word the last changes are saved, also when the plugin prints or draws something that nobody reads", { skip: noStore }, async (t) => {
  for (const [end, closes, messages] of [
    ["", ["stdout", "stderr"], []],
    [`console.log("over"); console.log("and out");`, ["stdout", "stderr"], []],
    ["", ["stdout"], [event("died"), state()]], // and its input stays open, so that it learns of it by its drawing alone
  ]) {
    const data_folder = join(folder(t), "its own"), run = started(t, plugin(t, changesAtEach(end), "database: true\n"), { database: true, events: ["died"] });
    run.say({ ...HELLO, data_folder }, event("died"), state());
    assert.equal((await run.drawing()).panel[0].text, "1");
    for (const name of closes) {
      const closed = once(run.child[name], "close");
      run.child[name].destroy();
      await closed;
    }
    run.say(...messages);
    if (messages.length === 0) run.child.stdin.end();
    assert.equal(await run.ended, 0);
    assert.deepEqual([rowsAt(join(data_folder, "made.sqlite3")), readdirSync(data_folder)], [messages.length === 0 ? [1] : [1, 1], ["made.sqlite3"]]);
  }
});

test("a plugin of LeafPeek's own still saves its small files beside a database that has more than their room", { skip: noStore }, async (t) => {
  const file = plugin(t, `export default async ({ database, draw, files }) => {
  const db = await database.open("made.sqlite3");
  db.run("create table made (b text)");
  for (let time = 0; time < 7; time += 1) db.change("insert into made values (hex(zeroblob(450000)))");
  await db.saved();
  const said = await files.write("small.txt", "x").then(() => "kept", ({ reason }) => reason);
  draw(() => [{ type: "notice", text: said + " " + (db.size > 5000000) }]);
};`, "database: true\n");
  const run = started(t, file, { database: true, room_for_databases: 180_000_000 });
  run.say({ ...HELLO, data_folder: join(folder(t), "its own") }, state(), GOODBYE);
  assert.equal((await run.drawing()).panel[0].text, "kept true");
  assert.deepEqual([await run.ended, run.log], [0, []]);
});

test("the store of version 0.4.0 opens, and one with a journal beside it does not", { skip: noStore }, async (t) => {
  const old = readFileSync(join(TREE, "tests", "from_0_4_0", "folder", "plugin-data", "market_analyzer", "scans.sqlite3")), data_folder = join(folder(t), "its own"), at = join(data_folder, "scans.sqlite3");
  const file = plugin(t, `export default async ({ database, draw }) => {
  const said = await database.open("scans.sqlite3").then((db) => db.ask("select count(*) as n from visits")[0].n, ({ kind }) => kind);
  draw(() => [{ type: "notice", text: String(said) }]);
};`, "database: true\n");
  mkdirSync(data_folder);
  writeFileSync(at, old);
  for (const shown of ["8", "journal"]) {
    const run = started(t, file, { database: true });
    run.say({ ...HELLO, data_folder }, state(), GOODBYE);
    assert.equal((await run.drawing()).panel[0].text, shown);
    assert.deepEqual([await run.ended, readFileSync(at).equals(old)], [0, true]);
    writeFileSync(`${at}-journal`, "x");
  }
});

test("a plugin that is ended by force in the middle of its changes has a whole database afterwards, with all that was saved", { skip: noStore }, async (t) => {
  // It changes and saves without a pause, so that the end comes at any moment of a write
  const file = plugin(t, `export default async ({ database, draw }) => {
  const db = await database.open("made.sqlite3"), last = () => db.ask("select coalesce(max(b), 0) as b from made")[0].b;
  db.run("create table if not exists made (b integer, filling text)");
  let saved = last();
  const begun = saved;
  void (async () => { for (;;) { const next = saved + 1; db.change("insert into made values (?, hex(zeroblob(5000)))", [next]); await db.saved(); saved = next; await new Promise((over) => setTimeout(over, 0)); } })();
  draw(() => [{ type: "notice", text: begun + " " + saved }]);
};`, "database: true\n"), data_folder = join(folder(t), "its own"), at = join(data_folder, "made.sqlite3");
  let told = 0;
  for (let round = 0; round < 5; round += 1) {
    const run = started(t, file, { database: true });
    run.say({ ...HELLO, data_folder });
    let begun, saved;
    do {
      run.say(state());
      [begun, saved] = (await run.drawing()).panel[0].text.split(" ").map(Number);
      assert.ok(begun >= told, `${begun} rows are there, and ${told} were saved`);
    } while (saved < begun + 3 + round);
    told = saved;
    run.child.kill("SIGKILL");
    await run.ended;
    const rows = rowsAt(at);
    assert.ok(rows.length >= told);
    assert.deepEqual(rows, rows.map((_, number) => number + 1));
  }
  const run = started(t, file, { database: true });
  run.say({ ...HELLO, data_folder }, state(), GOODBYE);
  await run.drawing();
  await run.ended;
  assert.deepEqual(readdirSync(data_folder), ["made.sqlite3"]); // and nothing of a write that was broken off, whose program is gone
});

test("it waits for the plugin's end, and for nothing else of it", async (t) => {
  const run = started(t, plugin(t, `export default ({ end }) => {
  setInterval(() => {}, 1000);
  end(async () => { await new Promise((over) => setTimeout(over, 1)); console.log("over"); });
};`));
  run.say(HELLO, GOODBYE);
  assert.deepEqual([await run.ended, run.log], [0, ["over"]]);
});

test("it ends when LeafPeek is gone, also when the plugin's end never comes", async (t) => {
  const quick = started(t, plugin(t, `export default ({ end }) => { setInterval(() => {}, 1000); end(() => console.log("over")); };`));
  quick.say(HELLO);
  quick.child.stdin.end();
  assert.deepEqual([await quick.ended, quick.log], [0, ["over"]]);
  const never = started(t, plugin(t, `export default ({ end }) => { setInterval(() => {}, 1000); end(() => new Promise(() => {})); };`));
  never.say(HELLO);
  never.child.stdin.end();
  assert.equal(await never.ended, 1);
});

test("the data are asked for with the state that is drawn, and one that takes no state gives its data as before", async (t) => {
  for (const [body, expected] of [["({ data }) => data(({ time }) => time)", [5, 6]], ["({ data }) => { let asked = 0; data(() => (asked += 1)); }", [1, 2]]]) {
    const run = started(t, plugin(t, `export default ${body};`));
    run.say(HELLO, state({}, { time: 5 }));
    const first = await run.drawing();
    run.say(state({}, { time: 6 }));
    assert.deepEqual([first.data, (await run.drawing()).data], expected);
    run.say(GOODBYE);
    assert.deepEqual([await run.ended, run.log], [0, []]);
  }
});

test("it ends when LeafPeek is gone, also while the plugin never gives way", { skip: process.platform === "win32" && "Windows itself ends a plugin with LeafPeek" }, async (t) => {
  for (const body of [`console.log("loops"); for (;;) ;`, `export default ({ draw }) => draw(() => { console.log("loops"); for (;;) ; });`, `export default ({ end }) => end(() => { console.log("loops"); for (;;) ; });`]) {
    const file = plugin(t, body);
    const words = { file, events: [], reads: [], local_settings: [], database: false, room_for_databases: null, tables: [], tables_folder: TABLES, manifest: "" };
    // In LeafPeek's place: it starts the kit's program, tells its number and what the plugin prints, and is then ended without a word
    const code = `const { spawn } = require("node:child_process");
const child = spawn(process.execPath, ${JSON.stringify([KIT, JSON.stringify(words)])}, { stdio: ["pipe", "ignore", "inherit"] });
console.error("number " + child.pid);
child.stdin.write(${JSON.stringify([HELLO, state(), ...(body.includes("end(") ? [GOODBYE] : [])].map((message) => `${JSON.stringify(message)}\n`).join(""))});`;
    const parent = spawn(process.execPath, ["-e", code], { stdio: ["ignore", "ignore", "pipe"] });
    // The end of this pipe is held by both, so it closes once the last of them has ended
    const lines = createInterface({ input: parent.stderr });
    // It keeps the lines that come together until each is asked for. `once` would lose the second of two, and the test wait for ever
    const told = lines[Symbol.asyncIterator]();
    const number = Number((await told.next()).value.replace("number ", ""));
    let isOver = false;
    const over = once(lines, "close").then(() => { isOver = true; });
    t.after(() => isOver || process.kill(number, "SIGKILL"));
    for (let line = ""; line !== "loops"; ) {
      const { value, done } = await told.next();
      assert.ok(!done, "it ended before the plugin ran");
      line = value;
    }
    parent.kill("SIGKILL");
    const limit = AbortSignal.timeout(LIMIT);
    await Promise.race([over, once(limit, "abort").then(() => assert.fail("it goes on without LeafPeek"))]);
  }
});

test("each message is handled by itself, however many arrive together", async (t) => {
  const run = started(t, plugin(t, `export default ({ on, draw }) => {
  let waited = 0;
  on("died", async () => { for (let step = 0; step < 20; step += 1) await null; waited += 1; });
  draw(() => [{ type: "notice", text: String(waited) }]);
};`), { events: ["died"] });
  run.child.stdin.write([HELLO, event("died"), state(), event("died"), event("died"), state()].map((message) => `${JSON.stringify(message)}\n`).join(""));
  assert.deepEqual([(await run.drawing()).panel[0].text, (await run.drawing()).panel[0].text], ["1", "3"]);
});

test("a file that has grown too large since LeafPeek started is not run", async (t) => {
  const file = plugin(t, `console.log("ran");\n${shows("1")}`);
  const run = started(t, file);
  writeFileSync(file, readFileSync(file, "utf8").padEnd(2_000_001));
  run.say(HELLO, state());
  assert.match((await run.drawing()).panel[0].pieces[0].text, /the plugin's file has more than 2 MB/);
  assert.ok(!run.log.includes("ran"));
});

test("a message is read whole, wherever the pipe cuts it", async (t) => {
  const run = started(t, plugin(t, `export default ({ draw, handed }) => { let its = ""; handed((data) => { its = data; }); draw(() => [{ type: "notice", text: [...its].map((letter) => letter.codePointAt(0)).join(" ") }]); };`));
  run.say(HELLO, state());
  assert.equal((await run.drawing()).panel[0].text, "");
  const bytes = Buffer.from(`${JSON.stringify({ type: "handed", data: "é\u2028é" })}\n`);
  for (const byte of bytes) await new Promise((over) => run.child.stdin.write(Buffer.of(byte), over));
  assert.equal((await run.drawing()).panel[0].text, "233 8232 233");
});

test("a manifest that changed since LeafPeek started is told", async (t) => {
  const run = started(t, plugin(t, shows("1")), { manifest: "another" });
  run.say(HELLO, state());
  await run.drawing();
  run.say(GOODBYE);
  await run.ended;
  assert.deepEqual(run.log, ["the manifest has changed since LeafPeek started. Start LeafPeek again, so that it reads the new one"]);
});
