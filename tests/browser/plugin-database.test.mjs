// A plugin's database, the whole way in a real browser: SQLite in the plugin's worker, what it changed going to LeafPeek's reader in pieces, and from there into the browser's storage.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { playInTurn, state } from "@leafpeek/plugin-kit/testing";
import { filesThatLie, playCase } from "../plugin-database.mjs";
import { debugged } from "./debugged.mjs";
import { COUNTS, DRAWS, notHere, opened, plugin } from "./beside-the-reader.mjs";
import { OTHERS, WHOLE_CHROMIUM, without } from "./other-browsers.mjs";
import { filesOf, folderFor, noLibrary, noReader, pageWith, played, reader, script, scripts, TESTS } from "./page.mjs";

const OLD = join(TESTS, "from_0_4_0", "folder", "plugin-data", "market_analyzer", "scans.sqlite3");
/** All of them are played in each browser: those with little room in a test of their own, since LeafPeek's folder is nearly full there. */
const { cases: CASES } = JSON.parse(readFileSync(join(TESTS, "plugin-database.json"), "utf8"));
const WITH_ROOM = CASES.filter(({ room }) => room === undefined), WITH_LITTLE = CASES.filter(({ room }) => room !== undefined);

const withDatabase = (name, code) => plugin(name, code).replace("\nreads: []", "\nreads: []\ndatabase: true");
/** As `sum` of the page. */
const SUM = "const sum = (bytes) => { let all = 2166136261; for (const byte of bytes) all = Math.imul(all ^ byte, 16777619); return `${bytes.length} ${all >>> 0}`; };";
const summed = (bytes) => new Function(`${SUM} return sum;`)()(bytes);
/** What a plugin does beside its drawings, and then says that it has done it. */
const does = (code, more = "") => `${SUM}\nexport default (leafpeek) => { const { database, files } = leafpeek, told = {}; ${more.includes("leafpeek.draw(") ? "" : DRAWS} ${more.includes("leafpeek.data(") ? "" : "leafpeek.data(() => told);"} ${more}
  void (async () => { ${code} })().catch((error) => { told.failed = String(error?.stack ?? error); }).finally(() => { told.done = true; }); };`;

/** Plays cases, and removes after each what it made. What lay there before stays. */
const plays = (cases) => does(`const { playCase, now, breaks, asks } = { playCase: ${playCase}, ...setTimeout.around }; told.wrong = {}; told.took = {}; let last; const its = { open: async (name) => (last = await database.open(name)) };
  const LIE = ${JSON.stringify(cases.flatMap(({ lies = {} }) => Object.keys(lies)))}, outside = { breaks, read: (name) => files.readBytes(name), fills: (bytes) => files.write("more.txt", "x".repeat(bytes)), breaksProgram: () => { setTimeout.around.breaksProgram = true; }, turn: () => new Promise((settle) => setTimeout(settle)),
    // By a message of which the kit knows nothing, as if it came from elsewhere: the first part anew, with another user_version. LeafPeek takes no lower number for a file of this name any more
    async somebody(name) { const { read, version } = await asks({ does: "read", name }), whole = new Uint8Array(read), piece = new Uint8Array(8 + 4096); whole[63] = 7; new DataView(piece.buffer).setUint32(0, 1, true); piece.set(whole.subarray(0, 4096), 8);
      const { refused } = await asks({ does: "change", name, number: 1000, size: whole.length, parts: 1, before: 0, version }, piece); if (refused) throw new Error("somebody else's change: " + refused); } };
  for (const { what, steps } of ${JSON.stringify(cases.map(({ what, steps }) => ({ what, steps })))}) { const began = now(); told.wrong[what] = await playCase(its, steps, outside); told.took[what] = now() - began; await last?.close().catch(() => undefined); for (const { name } of await files.list()) if (!LIE.includes(name)) await files.remove(name); }`);
/** What `plays` tells when every step went as its case says. */
const asTheySay = (cases) => Object.fromEntries(cases.map(({ what }) => [what, []]));
const READS = does(`const db = await database.open("scans.sqlite3"); told.sums = {};
  for (const { name } of db.ask("select name from sqlite_master where type = 'table' order by name")) told.sums[name] = JSON.stringify(db.ask('select * from "' + name + '" order by rowid')); await db.close();`);
const REFUSED = does('told.kinds = {}; for (const { name } of await files.list()) if (name.endsWith(".sqlite3")) told.kinds[name] = await database.open(name).then(() => "opened", ({ kind }) => kind);');
/** Keeps a row at its start, and one more at its very end, for which it does not wait. */
const KEEPS = does(`db = await database.open("rows.sqlite3"); db.run("create table if not exists made (what text)"); told.rows = db.ask("select what from made order by rowid").map(({ what }) => what);
  db.change("insert into made values (?)", ["start"]); await db.saved();`, 'let db; leafpeek.end(() => { db.change("insert into made values (?)", ["end"]); });');
const WITHOUT = 'export default async ({ database }) => { await database.open("rows.sqlite3"); };';
/** 200 changes by chance, always the same ones, and after each what LeafPeek then has. Node plays the very same. */
const CHANGES = `${SUM}\nexport default async ({ database, files, data, draw }) => {
  let seed = 20270101; const below = (most) => { seed = Math.imul(seed ^ (seed >>> 15), 1 | seed) + 0x6d2b79f5 | 0; return ((seed ^ (seed >>> 14)) >>> 0) % most; };
  const told = { sums: [] }, read = async () => sum(await files.readBytes("changes.sqlite3")); data(() => told); draw(() => [{ type: "notice", text: "here" }]);
  const isNew = !(await files.list()).some(({ name }) => name === "changes.sqlite3"), db = await database.open("changes.sqlite3");
  if (isNew) {
    db.run("create table made (id integer primary key, filling text); create index by_length on made (length(filling))");
    for (let n = 0; n < 200; n += 1) {
      const what = below(10), first = below(300);
      if (what < 5) db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit ?) insert into made (filling) select printf('%.*c', ?, 'x') || x from m", [1 + below(20), [0, 10, 300, 5000][below(4)]]);
      else if (what < 7) db.change("delete from made where id between ? and ?", [first, first + below(40)]);
      else if (what < 9) db.change("update made set filling = filling || ? where id % 7 = ?", ["y".repeat(below(500)), below(7)]);
      else db.whole(() => { db.change("insert into made (filling) values (?)", [String(n)]); db.change("delete from made where id = ?", [first]); });
      await db.saved();
      told.sums.push(await read());
    }
  }
  told.rows = db.ask("select count(*) as count, sum(length(filling)) as letters from made")[0]; await db.close(); told.sums.push(await read()); told.done = true;
};`;

/** Files that LeafPeek could not read as the store that they were, and why. */
function spoilt(whole) {
  const header = (at, ...bytes) => { const copy = Buffer.from(whole); copy.set(bytes, at); return copy; };
  return {
    "text.sqlite3": [Buffer.from("This is a text, and no database of anybody.".repeat(50)), "damaged"],
    "cut.sqlite3": [whole.subarray(0, whole.length - 1000), "damaged"],
    "short.sqlite3": [whole.subarray(0, whole.length - 4096), "damaged"],
    "long.sqlite3": [Buffer.concat([whole, Buffer.alloc(4096)]), "damaged"],
    "journal.sqlite3": [whole, "journal"],
    "wal.sqlite3": [header(18, 2, 2), "journal"],
  };
}

const skip = noLibrary() || noReader();
for (const browser of [WHOLE_CHROMIUM, ...OTHERS]) {
  const { name, program, start } = browser, isWebKit = name === "WebKit";
  test(`databases answer as with Node, keep every change over a reload, and leave alone what they cannot read, in ${name}`, { skip: skip || without(browser) }, async (t) => {
    const old = readFileSync(OLD), folder = folderFor(t), bad = spoilt(old);
    const ours = { plays: plays(WITH_ROOM), reads: READS, refused: REFUSED, keeps: KEEPS, changes: CHANGES }, files = isWebKit ? {} : { strangers: KEEPS };
    const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/") };
    for (const [one, code] of Object.entries({ ...ours, ...files })) its[`${one}.js`] = withDatabase(one, code);
    its["without.js"] = plugin("without", WITHOUT);
    its["plugin-database.js"] = `${script("plugin-database-around.js")}\n${its["plugin-database.js"]}`;
    its["plugins.json"] = JSON.stringify({ ours: [...Object.keys(ours).map((one) => `${one}.js`), ...(isWebKit ? ["without.js"] : [])], files: isWebKit ? [] : ["strangers.js", "without.js"] });
    const laid = { "plugin-data/reads/scans.sqlite3": old, "plugin-data/refused/journal.sqlite3-journal": Buffer.from("a journal") };
    for (const [one, [bytes]] of Object.entries(bad)) laid[`plugin-data/refused/${one}`] = bytes;
    for (const { lies } of WITH_ROOM) for (const [one, bytes] of Object.entries(filesThatLie(lies))) {
      assert.equal(laid[`plugin-data/plays/${one}`], undefined, `two cases have a file ${one}`);
      laid[`plugin-data/plays/${one}`] = bytes;
    }
    const what = { laid: Object.fromEntries(Object.keys(laid).map((path) => [path, `/laid/${path}`])), waits: [...Object.keys(ours), ...Object.keys(files)], sees: ["without"] };
    const { first, second } = await played(t, { "index.html": pageWith("/plugin-database.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-database.js"), ...filesOf("lib/"), "what.json": JSON.stringify(what),
      ...Object.fromEntries(Object.entries(laid).map(([path, bytes]) => [`laid/${path}`, bytes])), ...Object.fromEntries(Object.entries(its).map(([one, data]) => [`reader/1-0/${one}`, data])) }, folder, 300, { start: start(program) });
    t.diagnostic(JSON.stringify(first.data.plays.took));
    for (const { data, again, finished } of [first, second]) {
      for (const [one, { failed }] of Object.entries(data)) assert.equal(failed, undefined, one);
      assert.deepEqual([...new Set(Object.values(again)), finished], [0, null]);
      // The same cases with the same outcome as with Node (web/plugin-kit/test/database.test.ts)
      assert.deepEqual(data.plays.wrong, asTheySay(WITH_ROOM));
      // A store of version 0.4.0, as Node's own SQLite reads it
      const own = new DatabaseSync(OLD, { readOnly: true });
      const tables = own.prepare("select name from sqlite_master where type = 'table' order by name").all().map(({ name: table }) => [table, JSON.stringify(own.prepare(`select * from "${table}" order by rowid`).all())]);
      own.close();
      assert.ok(tables.length >= 8);
      assert.deepEqual(data.reads.sums, Object.fromEntries(tables));
      assert.deepEqual(data.refused.kinds, Object.fromEntries(Object.entries(bad).map(([one, [, kind]]) => [one, kind])));
    }
    // What was kept at once, and what came at the very end
    for (const one of ["keeps", ...Object.keys(files)]) assert.deepEqual([first.data[one].rows, second.data[one].rows], [[], ["start", "end"]], one);
    for (const { problems } of [first, second]) assert.match(problems.without, /database: true/);

    // After each of the 200 changes LeafPeek had the same bytes as with Node, and so has the browser's storage, in both of its copies
    const file = join(folder, "changes.mjs");
    writeFileSync(file, withDatabase("changes", CHANGES));
    const { last } = await playInTurn(pathToFileURL(file), [state()]);
    assert.equal(new Set(last.data.sums).size > 150, true);
    assert.deepEqual(first.data.changes, last.data);
    assert.deepEqual(second.data.changes, { sums: [last.data.sums.at(-1)], rows: last.data.rows, done: true });
    for (const { kept } of [first, second]) for (const copy of kept) {
      assert.equal(copy["plugin-data/changes/changes.sqlite3"], last.data.sums.at(-1));
      for (const [path, bytes] of Object.entries(laid)) assert.equal(copy[path], summed(bytes), path);
    }
  });
}

for (const browser of [WHOLE_CHROMIUM, ...OTHERS]) {
  const { name, program, start } = browser;
  test(`with little room left for LeafPeek's databases they answer as with Node, in ${name}`, { skip: skip || without(browser) }, async (t) => {
    const [{ room }] = WITH_LITTLE, its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "plays.js": withDatabase("plays", plays(WITH_LITTLE)), "plugins.json": '{"ours": ["plays.js"], "files": []}' };
    assert.ok(WITH_LITTLE.every((one) => one.room === room && one.lies === undefined));
    its["plugin-database.js"] = `${script("plugin-database-around.js")}\n${its["plugin-database.js"]}`;
    // All of LeafPeek's own files together may have as much as the row of databases. The Market Analyzer would make its store at the start, so that it lies there already
    const old = readFileSync(OLD), most = JSON.parse(readFileSync(join(TESTS, "room.json"), "utf8")).rows.databases.bytes, laid = { "plugin-data/market_analyzer/scans.sqlite3": "/old", "plugin-data/other/filling.sqlite3": "/filling" };
    const { first, second } = await played(t, { "index.html": pageWith("/plugin-database.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-database.js"), ...filesOf("lib/"), old, filling: Buffer.alloc(most - room - old.length), "what.json": JSON.stringify({ laid, waits: ["plays"], sees: [] }),
      ...Object.fromEntries(Object.entries(its).map(([one, data]) => [`reader/1-0/${one}`, data])) }, folderFor(t), 300, { start: start(program) });
    for (const { data, again } of [first, second]) assert.deepEqual([data.plays.failed, data.plays.wrong, again.plays], [undefined, asTheySay(WITH_LITTLE), 0]);
  });
}

/** Plugins with a database beside LeafPeek's whole reader.
 * @param ours those that count as LeafPeek's own
 * @param files those from files
 * @param guard what stands in the place of the guard
 * @param keep the name under which the browser keeps LeafPeek's folder, where it does */
const withThem = (t, { ours = {}, files = {}, guard, keep }, does) => opened(t, { ours: Object.keys(ours), files: Object.fromEntries(Object.keys(files).map((name) => [name, ""])), change(its) {
  for (const [name, code] of Object.entries({ ...ours, ...files })) its[`${name}.js`] = withDatabase(name, code);
  its["plugin-database.js"] = `${script("plugin-database-around.js")}\n${its["plugin-database.js"]}`;
  if (guard) its["plugin-guard.js"] = guard;
}, heap: 1000, keep }, does);
/** What these plugins do at a click. */
const clicked = (code) => `leafpeek.clicked(async () => { try { ${code} } catch (error) { told.failed = String(error?.stack ?? error); } });`;
const BUTTON = 'leafpeek.draw(() => [{ type: "row", pieces: [{ button: "Go", id: "go" }] }]);';
const ROWS = "insert into made select (select coalesce(max(id), 0) from made) + value, hex(randomblob(500)) from (with recursive m(value) as (select 1 union all select value + 1 from m where value < ?) select value from m)";

/** Hands over some 3 MB, and its worker stands still for ever once this piece has left. */
const STOPS = (at) => does(`db = await database.open("rows.sqlite3"); db.run("create table if not exists made (id integer primary key, filling text)");
  if (db.ask("select count(*) as n from made")[0].n === 0) { db.change("${ROWS}", [1000]); await db.saved(); }
  told.before = [db.ask("select count(*) as n from made")[0].n, sum(await files.readBytes("rows.sqlite3"))];`, `let db; ${BUTTON} ${clicked(`
  setTimeout.around.piece = ({ parts, before }) => { told.piece = before; if (${at}) Promise.resolve().then(() => { for (;;); }); };
  db.change("${ROWS}", [3000]); db.change("update made set filling = 'changed' where id = 1"); void db.saved();`)}`);

test("a plugin that ends after the first piece of a hand-over has the old file, byte for byte, and after the last piece the new one", { skip: notHere() }, async (t) => {
  await withThem(t, { ours: { first: STOPS("before === 0"), last: STOPS("before + 243 >= parts") } }, async ({ run, draws, until }) => {
    await draws();
    const before = {}, names = ["first", "last"];
    for (const name of names) before[name] = (await run(`says("${name}", "done")`)).before;
    for (const name of names) await run(`click("${name}")`);
    await until((now) => names.every((name) => now[name].again === 1 && now[name].draws && now[name].problem === ""), 60);
    const after = {};
    for (const name of names) after[name] = (await run(`says("${name}", "done")`)).before;
    assert.equal(before.first[0], 1000);
    assert.deepEqual(after.first, before.first);
    assert.equal(after.last[0], 4000);
  });
});

test("what changes while pieces are on their way goes with the next hand-over, so LeafPeek's file is always of one moment", { skip: notHere() }, async (t) => {
  const code = does(`const db = await database.open("rows.sqlite3"), read = async () => sum(await files.readBytes("rows.sqlite3")), { around } = setTimeout; told.sums = [];
  const fill = (from, to) => db.change("with recursive m(id) as (select ? union all select id + 1 from m where id < ?) insert or replace into made select id, printf('%d %.*c', id + ?, 1000, 'x') from m", [from, to, from]);
  db.run("create table made (id integer primary key, filling text)"); fill(1, 3000); await db.saved(); told.sums.push(await read());
  const later = () => { told.pieces = (told.pieces ?? 0) + 1; if (told.pieces === 2) for (const id of [1, 2900]) db.change("update made set filling = 'later' where id = ?", [id]); };
  db.change("update made set filling = 'first ' || filling"); if (around) around.piece = () => void Promise.resolve().then(later);
  await db.saved(); told.sums.push(await read()); if (!around) { later(); later(); } else around.piece = () => undefined;
  told.pieces = told.pieces > 1; await db.saved(); told.sums.push(await read());`);
  const file = join(folderFor(t), "moments.mjs");
  writeFileSync(file, withDatabase("moments", code));
  const { last: { data } } = await playInTurn(pathToFileURL(file), [state(), ...Array.from({ length: 20 }, () => state())]);
  assert.deepEqual([data.failed, data.done, new Set(data.sums).size], [undefined, true, 3]);
  await withThem(t, { ours: { moments: code } }, async ({ run }) => assert.deepEqual(await run('says("moments", "done")'), data));
});

test("a plugin that is turned off while SQLite looks through its database leaves the file as it was", { skip: notHere() }, async (t) => {
  const SLOW = does(`const at = Number(await files.read("at.txt") ?? 0); await files.write("at.txt", String(at + 1)); setTimeout.around.stuck = at === 1; const db = await database.open("rows.sqlite3");
    if (at === 0) { db.run("create table made (id integer primary key, filling text)"); db.change("${ROWS}", [1000]); await db.saved(); } told.at = at; told.sum = sum(await files.readBytes("rows.sqlite3"));`);
  await withThem(t, { ours: { slow: SLOW } }, async ({ run, draws, until, state }) => {
    await draws();
    const before = await run('says("slow", "done")');
    for (const _ of [1, 2]) {
      await run('turn("slow", false)');
      await until(({ slow }) => !slow.on, 30);
      await run('turn("slow", true)');
      await until(({ slow }) => slow.on, 30);
      if (_ === 1) await run("read(2)"); // it has the file, and with the first read it read it itself
    }
    const after = await run('says("slow", "done")');
    assert.deepEqual([before.at, after.at, after.sum], [0, 2, before.sum]);
    assert.ok((await run("log()")).some((line) => line.includes("the plugin slow was ended forcibly")));
    assert.deepEqual([state().slow.again, state().slow.problem], [0, ""]);
  });
});

test("after LeafPeek's program broke, a plugin has the rows that were taken just before", { skip: notHere() }, async (t) => {
  const ROW = does(`db = await database.open("rows.sqlite3"); db.run("create table if not exists made (id integer primary key)"); told.rows = db.ask("select count(*) as n from made")[0].n;`,
    `let db; ${BUTTON} ${clicked('db.change("insert into made values (null)"); await db.saved(); told.kept = true;')}`);
  await withThem(t, { ours: { row: ROW } }, async ({ run }) => {
    assert.equal((await run('says("row", "done")')).rows, 0);
    await run('click("row")');
    await run('says("row", "kept")');
    await run("breaks()");
    assert.equal((await run('gone("row", "kept")')).rows, 1);
    assert.equal((await run("log()")).filter((line) => line.includes("LeafPeek broke")).length, 1);
  });
});

test("a full database says so, takes a deletion and goes on, and what was given up is told until the player has seen it", { skip: notHere() }, async (t) => {
  const FULL = does(`const db = await database.open("rows.sqlite3"), kinds = told.kinds = []; db.run("create table made (id integer primary key, filling text)");
    try { for (;;) { db.change("${ROWS}", [200]); await db.saved(); } } catch ({ kind }) { kinds.push(kind); }
    const all = () => db.ask("select count(*) as n from made")[0].n; told.full = all();
    await new Promise((settle) => { go = settle; }); db.change("delete from made where id <= 1000"); db.change("${ROWS}", [200]); await db.saved(); told.freed = told.full - all();`, `let go; ${BUTTON} ${clicked("go();")}`);
  const LACKS = does(`let db = await database.open("rows.sqlite3"); const kinds = told.kinds = [], all = () => db.ask("select count(*) as n from made")[0].n; db.run("create table made (id integer primary key, filling text)"); db.change("${ROWS}", [100]); await db.saved();
    for (const name of ["a", "b", "c", "d"]) await files.write(name + ".txt", "x".repeat(1000000));
    db.change("${ROWS}", [2000]); await db.saved().catch(({ kind }) => kinds.push(kind)); try { db.change("${ROWS}", [1]); } catch ({ kind }) { kinds.push(kind); }
    told.refused = all(); await new Promise((settle) => { go = settle; }); await db.close().catch(({ kind }) => kinds.push(kind)); db = await database.open("rows.sqlite3"); told.again = all();
    db.change("delete from made where id < 50"); db.change("${ROWS}", [1]); await db.saved(); told.after = all();`, `let go; ${BUTTON} ${clicked("go();")}`);
  await withThem(t, { files: { full: FULL, lacks: LACKS } }, async ({ run, draws, until, state }) => {
    await draws();
    const full = await run('says("full", "full")'), lacks = await run('says("lacks", "refused")');
    assert.deepEqual([full.kinds, lacks.kinds, lacks.refused, full.failed, lacks.failed], [["full"], ["full", "full"], 2100, undefined, undefined]);
    await until((now) => now.full.noRoom && now.lacks.noRoom, 30);
    assert.equal(state().lacks.notKept, null); // nothing is lost yet
    assert.ok(state().full.noRoomForRecords && state().lacks.noRoomForRecords);
    for (const name of ["full", "lacks"]) await run(`click("${name}")`);
    assert.equal((await run('says("full", "freed")')).freed, 800);
    const after = await run('says("lacks", "after")');
    assert.deepEqual([after.kinds, after.again, after.after], [["full", "full", "full"], 100, 52]);
    await until((now) => now.lacks.notKept && !now.full.noRoom, 30);
    assert.ok(Math.abs(state().lacks.notKept.since - Date.now() / 1000) < 120);
    assert.equal(state().full.notKept, null);
    const { notKept } = state().lacks;
    await run('turn("lacks", false)');
    await until((now) => !now.lacks.on, 30);
    await run('turn("lacks", true)');
    await until((now) => now.lacks.on && now.lacks.draws, 30);
    assert.deepEqual(state().lacks.notKept, notKept); // by the next run too
    await run('seen("lacks")');
    await until((now) => now.lacks.notKept === null, 30);
  });
});

for (const how of ["LeafPeek breaks", "the tab is closed"]) {
  test(`what had no room and was never taken is told also when ${how}, where nobody can say a last word`, { skip: notHere() }, async (t) => {
    const LOSES = does(`const db = await database.open("rows.sqlite3"), all = () => db.ask("select count(*) as n from made")[0].n; db.run("create table if not exists made (id integer primary key, filling text)"); told.found = all();
      if (told.found > 0) return; db.change("${ROWS}", [100]); await db.saved(); for (const name of ["a", "b", "c", "d"]) await files.write(name + ".txt", "x".repeat(1000000));
      db.change("${ROWS}", [2000]); await db.saved().catch(({ kind }) => { told.kind = kind; });`);
    await withThem(t, { files: { loses: LOSES }, keep: "a-made-up-part" }, async ({ run, until, state, tools, page, profile }) => {
      assert.equal((await run('says("loses", "kind")')).kind, "full");
      await until((now) => now.loses?.noRoomForRecords, 30);
      assert.equal(state().loses.notKept, null); // it still has them
      let other;
      if (how === "LeafPeek breaks") await run("breaks()");
      else {
        await run("noted()");
        const tab = await tools.tab(page.address);
        while ((await page.get()).where !== "/loaded") ; // the first tab still tells of its plugins
        await tools.closes();
        other = await debugged(profile, page.address, tab);
        await other.run('play.start("a-made-up-part")');
      }
      try {
        await until((now) => now.loses?.notKept, 60);
        assert.ok(Math.abs(state().loses.notKept.since - Date.now() / 1000) < 120);
        const found = other ? await other.run('play.says("loses", "done")') : await run('gone("loses", "kind")');
        assert.deepEqual([found.found, found.failed], [100, undefined]);
      } finally {
        other?.close();
      }
    });
  });
}

test("a plugin whose sort took much memory is started anew once, and has all its rows", { skip: notHere() }, async (t) => {
  const SORTS = does(`const db = await database.open("rows.sqlite3"); db.run("create table if not exists made (id integer primary key)"); told.rows = db.ask("select count(*) as n from made")[0].n; db.change("insert into made values (null)"); await db.saved();
    told.sorted = db.ask("with recursive m(x) as (select 1 union all select x + 1 from m limit 250000) select count(y) as n from (select hex(zeroblob(150)) || x as y from m order by y desc limit -1 offset 1)")[0].n;`, "leafpeek.data(() => ({ ...told, count: (count += 1) })); let count = 0;");
  await withThem(t, { ours: { sorts: SORTS } }, async ({ run, draws, state }) => {
    await draws();
    await run('comes("sorts", 2)');
    const told = await run('says("sorts", "done")');
    assert.deepEqual([told.failed, told.rows, told.sorted], [undefined, 1, 249_999]);
    await run('grows("sorts", 10)');
    assert.equal((await run("starts()")).sorts, 2);
    assert.deepEqual([state().sorts.on, state().sorts.again, state().sorts.problem], [true, 0, ""]);
    assert.equal((await run("log()")).filter((line) => line.includes("the plugin sorts is started anew, to give back memory")).length, 1);
  });
});

test("without a plugin that keeps a database nobody loads what databases need, and one that does says what is missing", { skip: notHere() }, async (t) => {
  const change = (its) => {
    its["own_b.js"] = withDatabase("own_b", COUNTS);
    for (const name of ["plugin-database.js", "plugin-store.wasm"]) delete its[name];
  };
  await opened(t, { ours: ["own_a", "own_b"], files: { counts: COUNTS }, change }, async ({ run, draws, until, state }) => {
    await draws(["own_a", "counts"]);
    await until(({ own_b: own }) => own.problem !== "", 30);
    assert.match(state().own_b.problem, /plugin-(database\.js|store\.wasm) could not be loaded/);
    await run('grows("counts", 5)');
    assert.deepEqual([state().own_a.problem, state().counts.problem], ["", ""]);
  });
});

test("with all files that plugins from files may have, what one gave up is told after a reload too, until the player has seen it", { skip: skip || without(WHOLE_CHROMIUM) }, async (t) => {
  const LOSES = does(`let db = await database.open("rows.sqlite3"); db.run("create table if not exists made (id integer primary key, filling text)"); const all = () => db.ask("select count(*) as n from made")[0].n; told.before = all();
    if (told.before === 0) { db.change("${ROWS}", [100]); await db.saved(); told.files = (await files.list()).length; db.change("${ROWS}", [2000]); for (const name of ["a", "b", "c", "d"]) await files.write(name + ".txt", "x".repeat(1000000));
      told.kind = await db.close().then(() => "closed", ({ kind }) => kind); }`);
  const NOTE = "loaded/loses/data.not-kept.json", laid = Object.fromEntries(Array.from({ length: 198 }, (_, n) => [`loaded/loses/data/${["a", "b", "c", "d"][n] ?? n}.txt`, "/laid"]));
  const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "loses.js": withDatabase("loses", LOSES), "plugins.json": '{"ours": [], "files": ["loses.js"]}' };
  its["plugin-database.js"] = `${script("plugin-database-around.js")}\n${its["plugin-database.js"]}`;
  const { first, second } = await played(t, { "index.html": pageWith("/plugin-database.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-database.js"), ...filesOf("lib/"), laid: "a", "what.json": JSON.stringify({ laid, waits: ["loses"], sees: [], loses: "loses" }),
    ...Object.fromEntries(Object.entries(its).map(([one, data]) => [`reader/1-0/${one}`, data])) }, folderFor(t), 120, { start: WHOLE_CHROMIUM.start(WHOLE_CHROMIUM.program) });
  const { data: { loses } } = first;
  assert.deepEqual([loses.failed, loses.files, loses.kind], [undefined, 199, "full"]); // and its settings are the 200th
  assert.ok(typeof first.notKept.since === "number" && first.kept.every((copy) => NOTE in copy), JSON.stringify(first.kept));
  assert.deepEqual([second.data.loses.failed, second.data.loses.before, second.notKept], [undefined, 100, first.notKept]);
  assert.ok(second.kept.every((copy) => "loaded/loses/data/rows.sqlite3" in copy && !(NOTE in copy)), JSON.stringify(second.kept));
});

test("one visit more in a store of 120 MB writes less than 1 MB into the browser's storage", { skip: skip || without(WHOLE_CHROMIUM) }, async (t) => {
  const LARGE = does(`const { now } = setTimeout.around, began = now(), db = await database.open("large.sqlite3"); told.open = now() - began; told.size = db.size; db.run("create table if not exists visits (id integer primary key, world text, filling text)");
    if (told.size === 0) { while (db.size < 120000000) { db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 30000) insert into visits (world, filling) select 'Windia', hex(randomblob(150)) from m"); await db.saved(); } }
    else { const from = now(); db.change("insert into visits (world, filling) values ('Windia', hex(randomblob(150)))"); const then = now(); await db.saved(); told.change = then - from; told.saved = now() - then; told.rows = db.ask("select count(*) as n from visits")[0].n % 30000; }`);
  const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "large.js": withDatabase("large", LARGE), "plugins.json": '{"ours": ["large.js"], "files": []}' };
  its["plugin-database.js"] = `${script("plugin-database-around.js")}\n${its["plugin-database.js"]}`;
  const { first, second } = await played(t, { "index.html": pageWith("/plugin-database.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-database.js"), ...filesOf("lib/"), "what.json": JSON.stringify({ laid: {}, waits: ["large"], sees: [] }),
    ...Object.fromEntries(Object.entries(its).map(([one, data]) => [`reader/1-0/${one}`, data])) }, folderFor(t), 300, { start: WHOLE_CHROMIUM.start(WHOLE_CHROMIUM.program) });
  const { failed, open, change, saved, size, rows } = second.data.large;
  t.diagnostic(`opening ${(size / 1e6).toFixed(0)} MB took ${open.toFixed(0)} ms, one change ${change.toFixed(1)}, its hand-over ${saved.toFixed(1)}; stored ${first.put} bytes, and then ${second.put}`);
  assert.deepEqual([first.data.large.failed, failed, rows, size >= 120_000_000], [undefined, undefined, 1, true]);
  assert.ok(first.put > size && second.put > 0 && second.put < 1_000_000, `${first.put} ${second.put}`);
});

/** In the place of the guard: passes everything on, as if there were none, so that the reader alone is left. */
const THROUGH = `onmessage = ({ data, ports: [reader] }) => {
  const worker = new Worker(URL.createObjectURL(new Blob([data.kit])));
  worker.onmessage = ({ data }) => reader.postMessage(data);
  reader.onmessage = ({ data }) => (typeof data === "object" && "ask" in data ? reader.postMessage({ answer: data.ask }) : worker.postMessage(data));
  worker.postMessage(data.given);
};`;
/** Has a row and a small file under names that the others use too, and says at a click what is there then. */
const HAS = (name) => does(`db = await database.open("rows.sqlite3"); db.run("create table made (what text)"); db.change("insert into made values ('of ${name}')"); await db.saved(); await files.write("notes.txt", "of ${name}"); told.before = await looks();`, `let db; ${BUTTON}
  const looks = async () => [db.ask("select what from made"), sum(await files.readBytes("rows.sqlite3")), await files.read("notes.txt"), await files.list()]; ${clicked('told.now = await looks(); db.change("insert into made values (\'later\')"); await db.saved(); told.after = db.ask("select count(*) as n from made")[0].n;')}`);
/** Where the databases of two others lie, as a plugin could name them from its own folder or from above. */
const FOREIGN = ["ours", "theirs"].flatMap((name) => [`plugin-data/${name}`, `loaded/${name}/data`]).flatMap((folder) => ["../", "../../", "../../../", "/leafpeek-data/", "/", "", "./", "file:", "file:///leafpeek-data/"].map((before) => `${before}${folder}/rows.sqlite3`))
  .concat(["ours", "theirs"].flatMap((name) => [`../${name}/rows.sqlite3`, `${name}/rows.sqlite3`, `../../${name}/data/rows.sqlite3`, `..\\${name}\\rows.sqlite3`, `..%2f${name}%2frows.sqlite3`]), ["..", "../rows.sqlite3", "x/../rows.sqlite3", "rows.sqlite3\0/../../ours/rows.sqlite3"]);
/** One of each form, since a plugin that sends over 200 messages in 10 seconds is ended. */
const SENT = ["../../../plugin-data/ours/rows.sqlite3", "../ours/rows.sqlite3", "/leafpeek-data/plugin-data/ours/rows.sqlite3", "plugin-data/ours/rows.sqlite3", "ours/rows.sqlite3", "../../theirs/data/rows.sqlite3", "/leafpeek-data/loaded/theirs/data/rows.sqlite3", "..\\ours\\rows.sqlite3", "..", "x/../rows.sqlite3"];
const TAKES = does(`const { asks } = setTimeout.around, refused = (does) => { try { return ["got", does()]; } catch ({ kind, message }) { return [kind, message]; } };
  const db = await database.open("rows.sqlite3"); told.empty = db.ask("select count(*) as n from sqlite_master")[0].n; db.run("create table made (what text)"); db.change("insert into made values ('of the third')"); await db.saved(); await files.write("notes.txt", "of the third");
  const FOREIGN = ${JSON.stringify(FOREIGN)};
  // By the kit
  told.attached = []; for (const name of ["rows.sqlite3", ...FOREIGN]) for (const sql of ["attach '" + name.replace("\0", "") + "' as other", "/* */ AtTaCh database '" + name.replace("\0", "") + "' as other", "vacuum into '" + name.replace("\0", "") + "'"])
    for (const way of ["run", "change", "ask"]) told.attached.push(refused(() => db[way](sql))[0]);
  told.attached.push(refused(() => db.whole(() => db.change("attach 'rows.sqlite3' as other")))[0]); told.others = db.ask("select count(*) as n from pragma_table_info('made')")[0].n;
  await db.close(); const said = async (promise) => promise.then(() => "got", (error) => (error.kind ?? error.why ?? "error") && "refused");
  told.kit = []; for (const name of FOREIGN) told.kit.push(await said(database.open(name)), await said(files.readBytes(name)), await said(files.move("rows.sqlite3", name)), await said(files.move(name, "taken.sqlite3")), await said(files.remove(name)));
  // By messages of its own. First its own file, by the very same ones
  const mine = await asks({ does: "read", name: "rows.sqlite3" }), whole = new Uint8Array(mine.read), piece = new Uint8Array(8 + 4096); whole[63] = 7; new DataView(piece.buffer).setUint32(0, 1, true); piece.set(whole.subarray(0, 4096), 8);
  const change = { does: "change", number: 1000, size: whole.length, parts: 1, before: 0 };
  told.control = [mine.there, (await asks({ ...change, name: "rows.sqlite3", version: mine.version }, piece)).version > mine.version, (await asks({ does: "stands", name: "rows.sqlite3" })).version > mine.version];
  const ALL = [{ does: "read" }, { does: "stands" }, { does: "gave_up" }, { does: "start_anew" }, { does: "remove" }, { does: "move", to: "taken.sqlite3" }];
  told.raw = []; for (const name of ${JSON.stringify(SENT)}) { for (const one of ALL) told.raw.push((await asks({ ...one, name })).refused ?? "got " + one.does + " " + name);
    for (const version of [null, mine.version, 1]) told.raw.push((await asks({ ...change, number: 2000, name, version }, piece)).refused ?? "got change " + name);
    told.raw.push((await asks({ does: "move", name: "rows.sqlite3", to: name })).refused ?? "got to " + name, (await asks({ does: "write", name }, piece)).refused ?? "got write " + name, (await asks({ does: "append", name }, piece)).refused ?? "got append " + name); }
  // Whoever it says it is, it gets its own
  told.said = []; for (const as of ["ours", "theirs"]) for (const more of [{ plugin: as }, { folder: "../" + as }, { path: "/leafpeek-data/plugin-data/" + as }, { of: as, owner: as, from: "ours" }, { channel: 1, id: 1, to: 1 }, { channel: 2, id: 2, to: 2 }])
    told.said.push(new TextDecoder().decode((await asks({ does: "read", name: "notes.txt", ...more })).read), sum(new Uint8Array((await asks({ does: "read", name: "rows.sqlite3", ...more })).read)) === sum(whole));
  told.list = (await asks({ does: "list", name: "../ours", folder: "../ours" })).files.map(({ name }) => name).sort();`).replace("new TextDecoder().decode(", "String.fromCharCode(...new Uint8Array(").replace('...more })).read), sum(', '...more })).read)), sum(');

for (const guarded of [true, false]) {
  test(`a plugin from a file with a database reaches no other plugin's database or file, by a name, by SQL or by messages of its own${guarded ? "" : ", also without a guard"}`, { skip: notHere() }, async (t) => {
    await withThem(t, { ours: { ours: HAS("ours") }, files: { theirs: HAS("theirs"), takes: TAKES }, ...(!guarded && { guard: THROUGH }) }, async ({ run, draws, state }) => {
      await draws();
      const before = {}, others = ["ours", "theirs"];
      for (const name of others) before[name] = await run(`says("${name}", "before")`);
      const told = await run('says("takes", "done")');
      assert.equal(told.failed, undefined);
      assert.deepEqual([told.empty, told.control], [0, [true, true, true]]); // a database of the same name is its own, and its messages are right
      assert.deepEqual([[...new Set(told.attached)], told.others], [["refused"], 1]);
      assert.deepEqual([...new Set(told.kit)], ["refused"]);
      assert.deepEqual(told.raw.filter((one) => !["no name", "a database"].includes(one)), []);
      assert.deepEqual([...new Set(told.said)], ["of the third", true]);
      assert.deepEqual(told.list, ["notes.txt", "rows.sqlite3"]);
      // The others have what they had, and go on
      for (const name of others) {
        assert.deepEqual(before[name].before[0], [{ what: `of ${name}` }]);
        await run(`click("${name}")`);
        const { now, after, failed } = await run(`says("${name}", "after")`);
        assert.deepEqual([now, after, failed], [before[name].before, 2, undefined], name);
        assert.deepEqual([state()[name].problem, state()[name].notKept, state()[name].again], ["", null, 0]);
      }
      assert.deepEqual([state().takes.problem, state().takes.again], ["", 0]);
    });
  });
}
