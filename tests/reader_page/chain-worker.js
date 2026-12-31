// 200 saves of the real program's files through `Keeping` and `Pair`, for tests/browser/whole-chain.test.mjs. LeafPeek itself is not started, so only this file changes something, with `page_tried` of the program.
// This keeps its own account of what each change touches, part by part, and compares: what is put into the browser's storage, and what each copy holds after each save.
import { Keeping } from "./lib/reader/keeping.js";
import { Pair } from "./lib/reader/pair.js";
import { rust } from "./lib/reader/rust.js";
import { copiesOf, wholeOf } from "./lib/reader/store.js";
import { readWhole } from "./whole-files.mjs";

const PART = 4096, IN_ONE = 65_536, SAVES = 200, NAME = "chain";
const partsIn = (size) => Math.ceil(size / PART);

/** Numbers by chance, the same ones each time. */
let seed = 20_261_231;
const chance = (below) => {
  seed = (Math.imul(seed, 1_664_525) + 1_013_904_223) >>> 0;
  return Math.floor((seed / 2 ** 32) * below);
};
const bytesBy = (size) => {
  const bytes = new Uint8Array(size);
  for (let at = 0; at < size; at += 1) bytes[at] = at % 97 === 0 ? chance(256) : (at * 31 + seed) >>> 3;
  return bytes;
};
const alike = (one, other) => one?.length === other.length && one.every((byte, at) => byte === other[at]);

// The program's functions, which rust.js keeps to itself.
let offered;
const Instance = WebAssembly.Instance;
WebAssembly.Instance = class extends Instance {
  constructor(...given) {
    super(...given);
    offered = this.exports;
  }
};
const HOW = { write: 0, append: 1, rename: 2, remove: 3 };
function tried(how, path, given = new Uint8Array()) {
  const name = new TextEncoder().encode(path), length = name.length + given.length, at = offered.page_room(length) >>> 0;
  const room = new Uint8Array(offered.memory.buffer, at, length);
  room.set(name);
  room.set(given, name.length);
  const answer = offered.page_tried(HOW[how], name.length);
  if (!offered.page_went_well()) throw new Error(new TextDecoder().decode(new Uint8Array(offered.memory.buffer, offered.page_answer() >>> 0, answer)));
}

// What the program holds by this account: of each path its bytes, and the parts that were touched since the last save, or "all" for a file that is new at its path.
const files = new Map();
let one = new Set(); // the files that were small at the last save
const CHANGES = {
  write(path, bytes) {
    tried("write", path, bytes);
    changed(path, bytes);
  },
  append(path, bytes) {
    tried("append", path, bytes);
    const old = files.get(path)?.bytes ?? new Uint8Array(), all = new Uint8Array(old.length + bytes.length);
    all.set(old);
    all.set(bytes, old.length);
    changed(path, all);
  },
  rename(path, to) {
    tried("rename", path, new TextEncoder().encode(to));
    changed(to, files.get(path).bytes); // a file that is there takes the bytes, and only the parts that differ count
    files.delete(path);
  },
  remove(path) {
    tried("remove", path);
    files.delete(path);
  },
};
/** The changes since the last save, by their names, for a test that fails. */
let what = [];
const DOES = Object.fromEntries(Object.entries(CHANGES).map(([name, does]) => [name, (...given) => {
  what.push(typeof given[1] === "string" ? [name, ...given] : [name, given[0], given[1]?.length]);
  does(...given);
}]));
function changed(path, bytes) {
  const old = files.get(path);
  if (!old) return void files.set(path, { bytes, touched: "all" });
  if (old.touched !== "all") {
    for (let number = 0; number < partsIn(bytes.length); number += 1) {
      const [before, now] = [old.bytes, bytes].map((all) => all.subarray(number * PART, (number + 1) * PART));
      if (!alike(before, now)) old.touched.add(number);
    }
  }
  old.written ||= !alike(old.bytes, bytes);
  old.bytes = bytes;
}
/** What the next save has to put: of each file its parts by their numbers, or "one" for a small one. */
function wanted() {
  const puts = {};
  for (const [path, { bytes, touched, written }] of files) {
    if (touched !== "all" && !written) continue;
    if (bytes.length <= IN_ONE) puts[path] = "one";
    else {
      const numbers = touched === "all" || one.has(path) ? [...Array(partsIn(bytes.length)).keys()] : [...touched].filter((number) => number < partsIn(bytes.length)).sort((a, b) => a - b);
      if (numbers.length) puts[path] = numbers;
    }
  }
  return puts;
}
function wasSaved() {
  one = new Set([...files].filter(([, { bytes }]) => bytes.length <= IN_ONE).map(([path]) => path));
  for (const file of files.values()) [file.touched, file.written] = [new Set(), false];
}

/** The most bytes of a file that were handed over at once: into the program, out of it, into the browser's storage with the memory that lies behind it, and in one answer of the browser. */
const most = { in: 0, out: 0, put: 0, answered: 0 };
const larger = (where, bytes) => { most[where] = Math.max(most[where], bytes); };
/** What was put in each database since this was emptied. */
let puts = new Map();
const { put, get, getAll } = IDBObjectStore.prototype;
IDBObjectStore.prototype.put = function (value, key) {
  if (key !== "/list") {
    larger("put", value.buffer.byteLength);
    const { db } = this.transaction, there = puts.get(db) ?? {};
    puts.set(db, there);
    if (typeof key === "string") there[key] = "one";
    else (there[key[0]] ??= []).push(key[1]);
  }
  return put.call(this, value, key);
};
for (const [name, own] of Object.entries({ get, getAll })) {
  IDBObjectStore.prototype[name] = function (...given) {
    const request = own.apply(this, given);
    request.addEventListener("success", () => larger("answered", [request.result].flat().reduce((all, value) => all + (value instanceof Uint8Array ? value.length : 0), 0)));
    return request;
  };
}

/** One visit: a program, with what was kept. */
async function visit() {
  const program = await rust(() => {}), { folder } = program;
  const measured = {
    get program() { return folder.program; },
    walk: () => folder.walk(),
    changed: (path, since) => folder.changed(path, since),
    read(path, at, length) {
      const bytes = folder.read(path, at, length);
      larger("out", bytes.buffer.byteLength);
      return bytes;
    },
    take(path, size, at, bytes) {
      larger("in", bytes.length);
      folder.take(path, size, at, bytes);
    },
    letGo: () => folder.letGo(),
    clear: () => folder.clear(),
    holdBack: (files) => folder.holdBack(files),
  };
  let said = {}, heard = () => {}, date = Date.now();
  const keeping = new Keeping(new Pair(copiesOf(NAME)), measured, program.format, (told) => {
    said = told;
    heard();
  }, () => performance.now(), () => (date += 1)); // each save has a time of its own, so each is told
  await keeping.load();
  return {
    folder, keeping, state: () => said.state,
    /** Settled once a save is confirmed. */
    async saved() {
      const before = said.savedAt, told = new Promise((done, fail) => {
        heard = () => { if (said.state !== "on") fail(new Error(`${said.state}: ${said.why}`)); else if (said.savedAt !== before) done(); };
      });
      keeping.soon();
      if (!keeping.saving) throw new Error(`no save began, though this was changed: ${JSON.stringify(what)}`); // else nothing would ever be told
      await told;
    },
  };
}

const [A, B, C, D, SMALL] = ["plugin-data/a/scans.sqlite3", "plugin-data/b/log.jsonl", "plugin-data/b/other name.bin", "settings/form", "settings/core.yaml"];
const bytesOf = (path) => files.get(path).bytes;
/** The file with these parts changed. */
const withParts = (path, ...numbers) => {
  const bytes = bytesOf(path).slice();
  for (const number of numbers) bytes[number * PART + chance(Math.min(PART, bytes.length - number * PART))] ^= 1 + chance(255);
  return bytes;
};
const LARGE = bytesBy(300_000);
/** What comes before each of the first saves. */
const FIXED = [
  () => { DOES.write(A, bytesBy(2_500_000)); DOES.write(B, bytesBy(90_001)); DOES.write(C, LARGE); DOES.write(D, bytesBy(100_000)); DOES.write(SMALL, bytesBy(300)); },
  // The boundary: Q gets the number of the save, and P alone the next one.
  () => { DOES.write(A, withParts(A, 2)); DOES.write(A, withParts(A, 5)); },
  () => DOES.write(A, withParts(A, 2)),
  () => DOES.write(A, bytesOf(A).slice()), // the same bytes: only the next one needs a save
  () => DOES.write(SMALL, bytesBy(301)),
  // From large to small to large, also with nothing saved in between.
  () => DOES.write(D, bytesOf(D).slice(0, IN_ONE)),
  () => DOES.append(D, bytesBy(1)),
  () => DOES.write(D, bytesBy(10)),
  () => DOES.append(D, bytesBy(200_000)),
  () => { DOES.write(D, bytesOf(D).slice(0, 10)); DOES.append(D, bytesBy(100_000)); },
  // Cut at the end of a part, which puts nothing, and grown again with the same bytes.
  () => DOES.write(C, LARGE.slice(0, 40 * PART)),
  () => DOES.write(C, LARGE),
  () => { DOES.write(C, LARGE.slice(0, 30 * PART + 7)); DOES.append(C, LARGE.slice(30 * PART + 7)); },
  // Another file with the same beginning takes its place, a shorter one.
  () => { DOES.write("new", LARGE.slice(0, 200_000)); DOES.rename("new", C); },
  () => { DOES.remove(C); DOES.write(C, LARGE); }, // gone and made again
  () => DOES.rename(C, "elsewhere"),
  () => DOES.remove("elsewhere"),
  () => { DOES.write(B, new Uint8Array()); DOES.write(C, LARGE); },
  () => DOES.append(B, bytesBy(70_000)),
];
const PATHS = [A, B, C, D, SMALL];
/** One change by chance. */
function byChance() {
  const path = PATHS[chance(PATHS.length)], is = files.get(path)?.bytes, size = chance(3) === 0 ? chance(60_000) : 66_000 + chance(400_000);
  if (!is || is.length === 0) return DOES.write(path, bytesBy(size));
  const how = chance(16), count = partsIn(is.length);
  if (how < 8) return DOES.write(path, withParts(path, ...Array.from({ length: 1 + chance(4) }, () => chance(count))));
  if (how < 11) return DOES.append(path, bytesBy(1 + chance(9000)));
  if (how < 12) return DOES.write(path, is.slice(0, PART * chance(count)));
  if (how < 13) return DOES.write(path, is.slice(0, chance(is.length)));
  if (how < 14) return DOES.remove(path);
  if (how < 15) return DOES.write(path, bytesBy(size));
  const to = PATHS[chance(PATHS.length)];
  if (to !== path) DOES.rename(path, to);
}

/** What is wrong with what a store holds, or null. */
async function wrongIn(store, folder) {
  const list = await store.list(), held = folder.walk().files;
  if (JSON.stringify([...list.files].sort()) !== JSON.stringify(held.map(({ path, size }) => [path, size]).sort())) return "its list";
  if (JSON.stringify((await store.paths()).sort()) !== JSON.stringify(held.map(({ path }) => path).sort())) return "its paths";
  for (const { path, size } of held) {
    const bytes = readWhole(folder, path, size);
    if (!alike(bytes, files.get(path).bytes)) return `${path}: the test's own account`;
    if (!alike(await wholeOf(store, path, size) ?? undefined, bytes)) return path;
  }
  return null;
}
const inOrder = (what) => JSON.stringify(Object.entries(what).sort(([first], [second]) => (first < second ? -1 : 1)));

try {
  const { folder, saved, keeping } = await visit(), wrong = [], boundary = [];
  const copies = await Promise.all(copiesOf(NAME).map((copy) => copy.find()));
  if (copies.length !== 2) throw new Error("the browser has no second storage");
  let saves = 0, partial = 0;
  while (saves < SAVES) {
    what = [];
    if (saves < FIXED.length) FIXED[saves]();
    else for (let count = 1 + chance(4); count > 0; count -= 1) byChance();
    while (![...files.values()].some(({ touched, written }) => touched === "all" || written)) DOES.append(B, bytesBy(5)); // something to save, for certain
    const [should, had] = [wanted(), new Set(one)];
    puts = new Map();
    await saved();
    saves += 1;
    if (saves % 20 === 0) postMessage({ step: `save ${saves}` });
    const put = [...puts.values()];
    if (Object.keys(should).length ? put.length !== 2 || put.some((its) => inOrder(its) !== inOrder(should)) : put.length !== 0) wrong.push({ saves, what, should, put });
    if (Object.entries(should).some(([path, numbers]) => numbers !== "one" && !had.has(path) && numbers.length < partsIn(bytesOf(path).length))) partial += 1;
    if (saves === 2 || saves === 3) boundary.push(put[0]?.[A] ?? []);
    for (const [n, copy] of copies.entries()) {
      const why = await wrongIn(copy, folder);
      if (why) wrong.push({ saves, what, copy: n, why });
    }
    if (wrong.length > 3) break;
    wasSaved();
  }
  for (const copy of copies) copy.close();
  keeping.close();
  puts = new Map();
  const next = await visit(), same = next.folder.walk().files.length === files.size && [...files].every(([path, { bytes }]) => alike(readWhole(next.folder, path, bytes.length), bytes));
  await next.keeping.last();
  postMessage({ told: { saves, partial, wrong, boundary, most, again: { state: next.state(), same, puts: puts.size } } });
} catch (error) {
  postMessage({ failed: String(error?.stack ?? error) });
}
