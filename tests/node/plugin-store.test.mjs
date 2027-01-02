// SQLite for the plugin kit's database as the program that plugins get (tools/build-store.mjs). What its statements do is tested in rust/kit-store/tests/. Here stands what only WebAssembly has: its size, what it asks for, and its memory.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, mkdirSync, mkdtempSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { before, test } from "node:test";
import { brotliCompressSync } from "node:zlib";
import { STORE, lacking, makeStore, notForTests, putStore } from "../../tools/build-store.mjs";
import { TREE } from "../../tools/program-parts.mjs";
import { madeDatabase } from "../made-database.mjs";
import { PART, putIn, startStore } from "../plugin-store.mjs";

process.env.CARGO_NET_OFFLINE = "true"; // no test asks the internet, and cargo would for a package that is not here

const cargo = [join(homedir(), ".cargo", "bin", "cargo"), "cargo"].some((one) => spawnSync(one, ["--version"], { stdio: "ignore" }).status === 0);
const MB = 1_000_000, MEMORY = 402_653_184; // rust/kit-store/build.rs
const standing = () => 0; // a clock that stands still: no statement ends by its time
const LARGE_SORT = "with recursive m(x) as (select 1 union all select x + 1 from m limit 1500000) select count(y) from (select hex(zeroblob(150)) || x as y from m order by y desc limit -1 offset 1)";
let wasm, module, why = cargo ? null : "there is no cargo on this computer";

before(() => {
  if (why) return;
  try {
    wasm = makeStore();
    module = new WebAssembly.Module(wasm);
  } catch (error) {
    why = lacking(error.message);
    if (why === null) throw error;
  }
}, { timeout: 900_000 });

const withStore = (name, does) => test(name, (t) => (why ? t.skip(why) : does(t)));
const kind = (wanted) => (error) => error.kind === wanted;

test("the tests take no program that is older than what it is made from", (t) => {
  const tree = mkdtempSync(join(tmpdir(), "leafpeek-store-"));
  t.after(() => rmSync(tree, { recursive: true, force: true }));
  for (const name of ["rust/kit-store", "rust/Cargo.toml", "rust/Cargo.lock", "rust/rust-toolchain.toml", "rust/.cargo/config.toml", "tools/build-store.mjs", "tools/build-reader.mjs", "tools/program-parts.mjs", "tools/wasm-archive.mjs"]) cpSync(join(TREE, name), join(tree, name), { recursive: true });
  mkdirSync(dirname(join(tree, STORE)), { recursive: true });
  assert.match(notForTests(tree), /^SQLite's program is not there/);
  putStore(new Uint8Array(8), tree);
  assert.equal(notForTests(tree), null);
  const later = new Date(Date.now() + 60_000);
  for (const name of ["rust/kit-store/src/store.rs", "rust/kit-store/sqlite-asks.txt", "rust/Cargo.lock"]) {
    utimesSync(join(tree, name), later, later);
    assert.equal(notForTests(tree), `SQLite's program is older than ${name}, so it would show nothing: npm run build:store`);
    utimesSync(join(tree, name), new Date(0), new Date(0));
  }
  utimesSync(join(tree, "rust/kit-store/tests/statements.rs"), later, later); // no part of the program
  assert.equal(notForTests(tree), null);
});

withStore("the program is small, and asks for SQLite's four functions alone", () => {
  const packed = brotliCompressSync(wasm).length;
  assert.ok(wasm.length <= 1.5 * MB && packed <= 0.6 * MB, `${wasm.length} bytes, ${packed} compressed`);
  assert.deepEqual(WebAssembly.Module.imports(module).map(({ module: from, name }) => `${from}.${name}`).sort(), ["env.sqlite_wasm_now_ms", "env.sqlite_wasm_random", "env.sqlite_wasm_sleep", "env.sqlite_wasm_tz_offset"]);
  assert.ok(WebAssembly.Module.exports(module).some(({ name, kind: what }) => name === "store" && what === "function"));
});

withStore("a file goes in, and what changed comes out as Node's own SQLite reads it", (t) => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-store-"));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  const store = startStore(module), file = madeDatabase(2000);
  store.open(file, 20 * MB);
  store.check();
  assert.equal(store.look().parts.length, 0);
  store.change("update offers set item = ? where id = 7", "Größe \u{1F600}");
  const refused = store.look();
  store.notTaken();
  store.change("insert into offers(seller, item, price, seen) values (?, ?, ?, ?)", "one more", "x", 5, 1.5);
  const look = store.look(), path = join(folder, "after.sqlite3");
  store.taken();
  assert.ok(refused.parts.every((number) => look.parts.includes(number)) && look.parts.length < 10, `${look.parts}`);
  writeFileSync(path, putIn(file, look));
  const database = new DatabaseSync(path, { readOnly: true });
  try {
    assert.equal(database.prepare("pragma integrity_check").get().integrity_check, "ok");
    assert.equal(database.prepare("select item from offers where id = 7").get().item, "Größe \u{1F600}");
    assert.deepEqual({ ...database.prepare("select item, price, seen from offers where seller = 'one more'").get() }, { item: "x", price: 5, seen: 1.5 });
  } finally {
    database.close();
  }
});

withStore("the clock is JavaScript's, for SQL and for how long a statement may take", () => {
  assert.deepEqual(startedEmpty(() => 1_798_700_000_000).ask("select datetime('now')"), ["2026-12-31 06:53:20"]);
  let now = 0;
  const store = startedEmpty(() => (now += 100));
  assert.throws(() => store.ask("with recursive m(x) as (select 1 union all select x + 1 from m) select count(*) from m"), kind("too long"));
  assert.deepEqual(store.ask("select 1"), [1]);
});

function startedEmpty(now, most = 20 * MB) {
  const store = startStore(module, now);
  store.open(new Uint8Array(), most);
  return store;
}

/** SQLite asks JavaScript for the time in the middle of a call. A program that broke there would answer nothing any more. */
withStore("a call within a call is refused, and the one around it goes on", () => {
  let within = null, said = [];
  const store = startedEmpty(() => {
    if (within) said = [0, 1, 2, 7, 14, 16].map((what) => within.store(what, 8));
    return 0;
  });
  within = store;
  assert.deepEqual(store.ask("select 7"), [7]);
  assert.deepEqual(said, [0, 0, 0, 1, 1, 1]); // no room, no answer, and the number of "refused"
  within = null;
  store.run("create table a(b); insert into a values (1)");
  assert.deepEqual(store.ask("select b from a"), [1]);
});

/** As after any trap: its memory may be half written, so nothing of it may be taken for an answer. */
withStore("a program that broke in the middle of a call gives no answer any more", () => {
  let breaks = false;
  const store = startedEmpty(() => {
    if (breaks) throw new Error("the clock broke");
    return 0;
  });
  breaks = true;
  assert.throws(() => store.ask("select 1"), /the clock broke/);
  breaks = false;
  assert.deepEqual([0, 1, 2, 7, 14, 16].map((what) => store.store(what, 8)), [0, 0, 0, 1, 1, 1]);
});

withStore("a sort that needs too much memory fails, and the next question is answered", () => {
  const store = startedEmpty(standing);
  store.run("create table a(b); insert into a values (1)");
  assert.throws(() => store.ask(LARGE_SORT), kind("too much"));
  assert.deepEqual(store.ask("select b from a"), [1]);
  // Within a whole all of it is taken back
  store.begin();
  store.change("insert into a values (2)");
  assert.throws(() => store.ask(LARGE_SORT), kind("too much"));
  store.rollBack();
  store.change("insert into a values (3)");
  assert.deepEqual(store.ask("select b from a"), [1, 3]);
  assert.ok(store.memory > 0.8 * MEMORY && store.memory < MEMORY - 8 * MB, `SQLite left nothing for the rest of the program: ${store.memory} bytes`);
});

/** SQLite's own limit is set anew with each of these, and can only become lower. */
withStore("how large the file may become changes in both directions", () => {
  const store = startedEmpty(standing, 1 * MB), fill = (rows) => store.change(`with recursive m(x) as (select 1 union all select x + 1 from m limit ${rows}) insert into a(b) select hex(zeroblob(5000)) from m`);
  store.run("create table a(b)");
  assert.throws(() => fill(200), kind("full"));
  for (const [most, rows] of [[300 * MB, 3000], [40 * MB, 300], [300 * MB, 3000]]) {
    store.mayBecome(most);
    assert.equal(fill(rows).changed, rows);
    assert.throws(() => store.ask(LARGE_SORT), kind("too much"));
    assert.equal(store.ask("select count(*) from a where length(b) = 10000")[0] % 300, 0);
    store.look();
    store.taken();
    store.mayBecome(1 * MB); // below what it has: it opens no room, and what is there stays
    assert.throws(() => fill(4000), kind("full"));
    store.run("delete from a");
  }
  store.check();
});

withStore("room that is not to be had is said, and the next question is answered", () => {
  const store = startedEmpty(standing);
  assert.equal(store.room(MEMORY), 0);
  assert.equal(store.room(2 ** 31), 0);
  assert.deepEqual(store.ask("select 1"), [1]);
});

/** 180,000,000 bytes are what LeafPeek keeps of all databases together (rust/host/src/plugins/room.rs). Until the statement is over the memory holds every page twice. */
withStore("the largest database that LeafPeek keeps can be emptied by one statement", () => {
  const store = startedEmpty(standing, 180 * MB);
  store.run("create table a(id integer primary key, b text); create index by_text on a(b)");
  assert.throws(() => { for (;;) store.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 3000) insert into a(b) select x || hex(zeroblob(145)) from m"); }, kind("full"));
  assert.ok(store.look().size > 179 * MB);
  store.taken();
  store.run("delete from a");
  store.change("insert into a(b) values (?)", "once more");
  assert.deepEqual(store.ask("select count(*) from a"), [1]);
  assert.ok(store.memory <= MEMORY);
});

/** It was told that it may become larger than the memory. So the memory decides. */
withStore("a database that fills the memory can still be read, made smaller and handed over", () => {
  const store = startedEmpty(standing, 1000 * MB);
  store.run("create table a(id integer primary key, b text)");
  let rows = 0, ends = 0;
  while (ends < 15) {
    try { // large ones first, and then ever smaller ones, until nothing at all fits
      rows += store.change(`insert into a(b) select hex(zeroblob(${Math.max(20, 400_000 >> ends)})) from (values (1), (2), (3))`).changed;
    } catch (error) {
      assert.equal(error.kind, "full", error.message);
      ends += 1;
    }
  }
  assert.ok(store.memory > 0.85 * MEMORY, `${store.memory} bytes`);
  assert.deepEqual(store.ask("select count(*) from a"), [rows]);
  assert.throws(() => store.ask(LARGE_SORT), kind("too much"));
  // What is deleted is overwritten, and SQLite keeps each page as it was until the statement is over. So beside so large a file there is no room for all at once
  assert.throws(() => store.run("delete from a where id > 20"), kind("too much"));
  assert.deepEqual(store.ask("select count(*) from a"), [rows]);
  for (let last = rows; last > 20; last -= 10) store.change("delete from a where id > ?", Math.max(20, last - 10));
  store.change("insert into a(b) values (?)", "once more");
  const look = store.look();
  assert.ok(look.size > 300 * MB && look.parts.length === look.size / PART);
  store.taken();
  assert.equal(store.look().parts.length, 0);
  assert.ok(store.memory <= MEMORY);
});
