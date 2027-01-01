// By hand: how long SQLite for the plugin kit (rust/kit-store) takes to find the changed parts of a large database and to give out their bytes. It runs in Node, whose engine is Chrome's, and opens no browser.
//
//     node tests/browser/measure/store.mjs                    databases of 15, 118 and 180 MB, one after the other, some 40 seconds
//     node tests/browser/measure/store.mjs --only=180         one of them
//
// On a Mac that others work on, through the lock: lockf -k /tmp/mac-heavy-tests.lock node tests/browser/measure/store.mjs
//
// It builds the program first. On Windows that needs LLVM (CONTRIBUTING.md, "Building the reader for web pages"). All data are made up, and lie in the system's temporary folder only while they are made.
//
// **The number that decides** is the 95th of 100 for 180 MB on the Windows PC: above 100 ms another way of finding the changed parts takes the place of this one (the work item "The plugin kit has a database", spec, section 8).
import { createHash } from "node:crypto";
import { cpus, loadavg } from "node:os";
import { parseArgs } from "node:util";
import { makeStore } from "../../../tools/build-store.mjs";
import { Stop } from "../../../tools/program-parts.mjs";
import { madeDatabase, PAGE } from "../../made-database.mjs";
import { putIn, startStore } from "../../plugin-store.mjs";

const SIZES = [15, 118, 180], MB = 1_000_000;
const ROUNDS = 100; // hand-overs of one visit each
const LIMIT = 100; // milliseconds at 95 of 100, for 180 MB on the Windows PC

const at = (times, part) => times.toSorted((one, other) => one - other)[Math.ceil(times.length * part) - 1];
const ms = (time) => `${time.toFixed(1)} ms`;

function timed(does) {
  const from = performance.now(), gives = does();
  return [performance.now() - from, gives];
}

/** As much as a plugin writes of one visit to a shop: a row, and 12 rows in each of two tables with an index. */
function visit(store, id) {
  store.begin();
  store.change("insert into visits values (?, ?, ?)", id, `Made-up seller ${id % 3000}`, 1_798_700_000 + id);
  for (let n = 1; n <= 12; n += 1) {
    const item = `Made-up item ${(id * 7919 + n * 104_729) % 1200}`;
    store.change("insert into listings values (?, ?, ?, ?)", id, n, item, n * 999);
    store.change("insert into slots values (?, ?, ?, ?)", id, n, item, 1_798_700_000 + id);
  }
  store.commit();
}

function measured(module, size) {
  const made = madeDatabase(Math.round((size * MB) / PAGE)), store = startStore(module);
  const [opening] = timed(() => store.open(made, made.length + 60 * MB)), [checking] = timed(() => store.check());
  store.run(`create table visits (id integer primary key, seller text, seen real); create index by_seller on visits(seller);
    create table listings (visit integer, at integer, item text, price integer); create index listed on listings(item);
    create table slots (visit integer, at integer, item text, seen real); create index stocked on slots(item);`);
  for (let id = 1; id <= 1000; id += 1) visit(store, id);
  let file = putIn(made, store.look());
  store.taken();
  const times = [], parts = [];
  for (let id = 1001; id <= 1000 + ROUNDS; id += 1) {
    visit(store, id);
    const [time, look] = timed(() => store.look());
    times.push(time);
    parts.push(look.parts.length);
    store.taken();
    file = putIn(file, look);
  }
  const before = store.memory, [indexing] = timed(() => store.run("create index more on offers(price)")), [time, large] = timed(() => store.look());
  store.taken();
  file = putIn(file, large);
  // The copy has to be a whole database with every visit, or the times say nothing
  const again = startStore(module);
  again.open(file, file.length);
  again.check();
  const right = again.ask("select count(*) from visits")[0] === 1000 + ROUNDS;
  if (!right) throw new Error("The copy is not what the database is.");
  process.stdout.write(`${(made.length / MB).toFixed(0)} MB: a visit's look with its bytes ${ms(at(times, 0.5))} in the middle, ${ms(at(times, 0.95))} at 95 of 100, ${ms(Math.max(...times))} at most, ${at(parts, 0.5)} parts.\n`
    + `  Opening ${ms(opening)}, the check ${ms(checking)}. SQLite's memory ${(before / MB).toFixed(0)} MB.\n`
    + `  After a new index (${ms(indexing)}): the look ${ms(time)}, ${large.parts.length} parts, memory ${(store.memory / MB).toFixed(0)} MB.\n`);
  return at(times, 0.95);
}

const load = () => (process.platform === "win32" ? "" : `, load ${loadavg()[0].toFixed(1)}`);

try {
  const { values } = parseArgs({ options: { only: { type: "string" } } });
  const sizes = values.only === undefined ? SIZES : SIZES.filter((size) => String(size) === values.only);
  if (sizes.length === 0) throw new Stop(`--only takes one of ${SIZES.join(", ")}.`);
  const wasm = makeStore(), module = new WebAssembly.Module(wasm);
  process.stdout.write(`${cpus()[0].model.trim()}, ${process.platform}, Node ${process.versions.node}, ${new Date().toISOString().slice(0, 10)}${load()}. The program ${createHash("sha256").update(wasm).digest("hex").slice(0, 12)}, ${wasm.length} bytes.\n`);
  for (const size of sizes) {
    const time = measured(module, size);
    if (size === 180) process.stdout.write(`The number that decides${process.platform === "win32" ? "" : " counts on the Windows PC alone. Here it is"}: ${ms(time)}, ${time > LIMIT ? "ABOVE" : "within"} ${LIMIT} ms.\n`);
  }
  process.stdout.write(`Done${load()}.\n`);
} catch (error) {
  if (!(error instanceof Stop) && !error.code?.startsWith("ERR_PARSE_ARGS")) throw error;
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
}
