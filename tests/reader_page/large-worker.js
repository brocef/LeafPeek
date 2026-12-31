// Files as large as LeafPeek keeps at most, with the real program's folder and a real browser's storage, for tests/browser/large-files.test.mjs. The worker's name says which case, and with which numbers: `[case, given]`.
// The files are the beginning of the test's made-up database, which lies beside this one, and a small one.
import { countAnew, counted, most, offered, puts } from "./counted.js";
import { copiesOf } from "./lib/reader/store.js";
import { visit } from "./visits.js";
import { writeWhole } from "./whole-files.mjs";

const NAME = "large", PART = 4096, LARGE = "plugin-data/market_analyzer/scans.sqlite3", OTHER = "plugin-data/a_plugin/other.bin", SMALL = "settings/core.yaml";
const [CASE, GIVEN] = JSON.parse(self.name);
const database = async (bytes) => new Uint8Array(await (await fetch("./database", { cache: "no-store" })).arrayBuffer()).slice(0, bytes);
const small = (bytes, letter) => new Uint8Array(bytes).fill(letter.charCodeAt(0));

const some = async (bytes) => new Map([[LARGE, await database(bytes)], [SMALL, small(300, "a")]]);

/** Whether two pieces hold the same bytes, four at a time. */
function same(one, other) {
  if (one.length !== other.length) return false;
  const words = one.length >> 2, [a, b] = [one, other].map((its) => new Uint32Array(its.buffer, its.byteOffset, words));
  for (let at = 0; at < words; at += 1) if (a[at] !== b[at]) return false;
  for (let at = words * 4; at < one.length; at += 1) if (one[at] !== other[at]) return false;
  return true;
}
/** In what a folder differs from these files, given by their paths. */
function wrongInFolder(folder, files) {
  const there = folder.walk().files, wrong = there.filter(({ path }) => !files.has(path)).map(({ path }) => `${path} is there`);
  for (const [path, bytes] of files) {
    if (there.find((file) => file.path === path)?.size !== bytes.length) wrong.push(`${path} is missing or has another size`);
    else for (let at = 0; at < bytes.length; at += 65_536) {
      if (same(folder.read(path, at, 65_536), bytes.subarray(at, at + 65_536))) continue;
      wrong.push(`${path} has other bytes from ${at} on`);
      break;
    }
  }
  return wrong;
}
/** Each copy by itself: its list, in what it differs from these files, and which of them lie there as one value. */
const look = (files, copies = copiesOf(NAME)) => Promise.all(copies.map(async (copy) => {
  const store = await copy.find(), list = await store.list(), paths = await store.paths(), wrong = paths.filter((path) => !files.has(path)).map((path) => `${path} is there`);
  for (const [path, bytes] of files) {
    let right = true;
    const whole = await store.read(path, bytes.length, (at, piece) => { right &&= same(piece, bytes.subarray(at, at + piece.length)); });
    if (!whole || !right) wrong.push(`${path} ${whole ? "has other bytes" : "is not whole"}`);
  }
  const one = [...store.asOneValue()].sort(), listed = Object.fromEntries([...list.files].sort());
  store.close();
  return { format: list.format, savedAt: list.savedAt, listed, wrong, one };
}));
/** As many files and bytes as LeafPeek's own rows and that of plugins from files allow together: a full store, large and small files, and so many of a plugin from a file. */
async function everyRow({ records, own, theirs }) {
  const large = await database(Infinity), files = new Map([[LARGE, large]]), little = own.files - 2, bytes = 1000, [count, size] = [theirs.files, theirs.bytes / Math.max(1, theirs.files)];
  for (let n = 0; n < little; n += 1) files.set(`settings/${n}.yaml`, small(bytes, "a"));
  files.set(OTHER, large.slice(0, own.bytes - large.length - little * bytes));
  if (large.length > records) throw new Error("the store is too large");
  for (let n = 0; n < count; n += 1) files.set(`loaded/a/data/${n}`, large.slice(n * PART, n * PART + size));
  return files;
}
const without = ({ savedAt, ...rest }) => rest;

/** Asks the test for something that only it can do, and waits until it is done. */
function test(asks) {
  const done = new Promise((settle) => { self.onmessage = settle; });
  postMessage({ asks });
  return done;
}

/** Every key and what lies there, in each storage: a text, or the bytes' number and a sum of them. */
async function allThatLies() {
  const databases = await rawly(), all = [];
  for (const files of databases) {
    const lies = [];
    await files("readonly", (store) => { store.openCursor().onsuccess = ({ target: { result: cursor } }) => {
      if (!cursor) return;
      const { key, value } = cursor;
      lies.push([key, value instanceof Uint8Array ? [value.length, value.reduce((sum, byte) => (Math.imul(sum, 31) + byte) | 0, 0)] : [value.savedAt, value.count, [...value.files]]]);
      cursor.continue();
    }; });
    all.push(JSON.stringify(lies));
  }
  return all;
}
/** The two databases behind the store's back. Each is a function that does something in a transaction of its own. */
async function rawly() {
  const bucket = await navigator.storageBuckets.open("leafpeek-second");
  return [indexedDB, bucket.indexedDB].map((browsers) => async (how, does) => {
    const asked = browsers.open(`leafpeek:${NAME}`);
    await new Promise((done, fail) => Object.assign(asked, { onsuccess: done, onerror: fail }));
    const change = asked.result.transaction("files", how), over = new Promise((done, fail) => Object.assign(change, { oncomplete: done, onabort: () => fail(change.error) }));
    does(change.objectStore("files"));
    await over;
    asked.result.close();
  }, bucket); // the bucket is held for as long as they are
}

const CASES = {
  /** Saves records up to the most at which they may grow, first with one byte too many beside them, and then other files up to the most of all. With one more it tries again, and goes on with as many as before. */
  async "saves the most"({ records, all }) {
    const large = await database(Infinity), rest = records - large.length, files = new Map([[LARGE, large], [SMALL, small(rest + 1, "a")]]), copies = copiesOf(NAME);
    const { folder, saves, saved, told } = await visit(copies);
    for (const [path, bytes] of files) writeWhole(folder, path, bytes);
    const seen = { held: without(await saves()), alone: (await look(new Map([[SMALL, files.get(SMALL)]]))).map(without) };
    const next = async (path, bytes) => {
      files.set(path, bytes);
      writeWhole(folder, path, bytes);
      await saved();
      return without(told());
    };
    seen.records = await next(SMALL, small(rest, "a"));
    seen.first = await next(OTHER, large.slice(0, all - records));
    seen.copies = await look(files);
    writeWhole(folder, SMALL, small(rest + 1, "b"));
    countAnew();
    seen.more = without(await saves());
    seen.putThen = [puts.size, counted.lists];
    seen.stay = JSON.stringify(await look(files)) === JSON.stringify(seen.copies);
    seen.again = await next(SMALL, small(rest, "c"));
    return { ...seen, after: (await look(files)).map(({ wrong }) => wrong), copies: seen.copies.map(without), most };
  },
  /** The next visit, in another browser with the same profile. There is more by then than that at which records may grow, and a setting changes. */
  async "opens the most"({ records, all }) {
    const large = await database(Infinity), rest = records - large.length, files = new Map([[LARGE, large], [OTHER, large.slice(0, all - records)], [SMALL, small(rest, "c")]]);
    const { folder, saved, told } = await visit(copiesOf(NAME)), seen = { told: without(told()), wrong: wrongInFolder(folder, files), most: { ...most } };
    files.set(SMALL, small(rest, "d"));
    writeWhole(folder, SMALL, files.get(SMALL));
    countAnew();
    await saved();
    return { ...seen, then: without(told()), puts: [...puts.values()], after: (await look(files)).map(({ wrong }) => wrong) };
  },
  /** Saves as much as there may be in all, and one byte more of each kind, which is not kept. */
  async "fills every row"(given) {
    const files = await everyRow(given), { folder, keeping, saved, told } = await visit(copiesOf(NAME));
    // In the order in which each still may grow: what plugins from files have, then the store, then what is small
    const from = performance.now();
    for (const row of [(path) => path.startsWith("loaded/"), (path) => path === LARGE, (path) => path !== LARGE && !path.startsWith("loaded/")]) {
      const its = [...files].filter(([path]) => row(path));
      if (its.length === 0) continue;
      for (const [path, bytes] of its) writeWhole(folder, path, bytes);
      await saved();
    }
    const took = performance.now() - from, seen = { told: without(told()), copies: (await look(files)).map(({ listed, wrong }) => [Object.keys(listed).length, Object.values(listed).reduce((sum, size) => sum + size, 0), wrong]) };
    if (given.theirs.files) writeWhole(folder, "loaded/a/data/more", small(1, "b"));
    if (given.theirs.files) keeping.soon(); // told at once: nothing else has changed, so nothing is written
    seen.more = told().heldBack;
    return { ...seen, took, memory: offered.memory.buffer.byteLength };
  },
  /** The next visit: all of it opens, and a setting that changes is saved. */
  async "opens every row"(given) {
    const files = await everyRow(given), from = performance.now(), { folder, saved, told } = await visit(copiesOf(NAME)), opened = performance.now() - from;
    const seen = { told: without(told()), wrong: wrongInFolder(folder, files) }, path = "settings/0.yaml";
    files.set(path, small(1000, "z"));
    writeWhole(folder, path, files.get(path));
    countAnew();
    const began = performance.now();
    await saved();
    const took = performance.now() - began;
    return { ...seen, puts: [...puts.values()], after: (await look(files)).map(({ wrong }) => wrong), opened, took, memory: offered.memory.buffer.byteLength };
  },
  /** Changes one byte in each of these parts, writes the whole file again, as SQLite's owner does, and saves. */
  async "changes some parts"({ bytes, numbers }) {
    const large = await database(bytes), files = new Map([[LARGE, large], [SMALL, small(300, "a")]]), { folder, saved } = await visit(copiesOf(NAME));
    for (const [path, its] of files) writeWhole(folder, path, its);
    await saved();
    for (const number of numbers) large[number * PART + (number * 7) % PART] ^= 1;
    writeWhole(folder, LARGE, large);
    countAnew();
    most.put = 0;
    await saved();
    const seen = { puts: [...puts.values()], lists: counted.lists, wider: counted.wider, asked: [...counted.asked], most: most.put };
    return { ...seen, copies: (await look(files)).map(({ wrong, one }) => ({ wrong, one })) };
  },
  /** Some files, for the case after it. */
  async "saves some"({ bytes }) {
    const { folder, saved } = await visit(copiesOf(NAME));
    for (const [path, its] of await some(bytes)) writeWhole(folder, path, its);
    await saved();
    return null;
  },
  /** The browser itself refuses for want of room, in both storages, and then has room again. It asks how much is left only once it opens a database, and remembers that for a while, so what lies there comes from the visit before. */
  async "no room"({ bytes }) {
    await test({ room: 1_000_000 });
    const files = await some(bytes), next = new Map([[LARGE, files.get(LARGE).map((byte) => byte ^ 255)], [SMALL, small(301, "b")], [OTHER, files.get(LARGE).slice(0, 100_000)]]);
    const { folder, saves, saved, told } = await visit(copiesOf(NAME)), before = await look(files);
    for (const [path, its] of next) writeWhole(folder, path, its);
    countAnew();
    const refused = without(await saves()), seen = { before: before.map(({ wrong }) => wrong), refused, tried: counted.lists, stays: JSON.stringify(await look(files)) === JSON.stringify(before) };
    next.set(SMALL, small(302, "c")); // another change after the refusal
    writeWhole(folder, SMALL, next.get(SMALL));
    await test({ room: null });
    await saved();
    return { ...seen, state: told().state, after: (await look(next)).map(({ wrong }) => wrong) };
  },
  /** What version 0.4 kept as one value, in as many copies. */
  async "from version 0.4"({ bytes, copies: many }) {
    const [{ Pair: OldPair }, { copiesOf: olds }, { Keeping: OldKeeping }] = await Promise.all(["pair", "store", "keeping"].map((name) => import(`./old/${name}.js`)));
    const large = await database(bytes), files = new Map([[LARGE, large], [SMALL, small(300, "a")]]), copies = copiesOf(NAME).slice(0, many), oldCopies = olds(NAME).slice(0, many);
    const old = await new OldPair(oldCopies).open();
    await old.save(files, [], { format: 1, savedAt: 1, files: new Map([...files].map(([path, { length }]) => [path, length])) });
    old.close();
    const seen = { before: (await look(files, copies)).map(without) };
    const { folder, saved, told, keeping } = await visit(copies);
    seen.opened = { state: told().state, wrong: wrongInFolder(folder, files) };
    const number = (large.length / PART) >> 1;
    large[number * PART] ^= 1;
    writeWhole(folder, LARGE, large);
    countAnew();
    await saved();
    seen.save = { asked: [...counted.asked], lists: counted.lists, wider: counted.wider, puts: [...puts.values()].map((its) => ({ files: Object.keys(its), parts: its[LARGE].length })) };
    seen.after = (await look(files, copies)).map(without);
    // And a part alone goes with the next one
    large[number * PART] ^= 2;
    writeWhole(folder, LARGE, large);
    countAnew();
    await saved();
    seen.next = [...puts.values()].map((its) => its[LARGE]);
    await keeping.last();
    keeping.close();
    const left = JSON.stringify(await look(files, copies)), says = [];
    const reader = new OldKeeping(new OldPair(oldCopies), { walk: () => [], read() { throw new Error("nothing is there"); }, write(path) { says.push(`writes ${path}`); } }, 1, ({ state }) => {
      says.push(state);
      if (["newer", "damaged"].includes(state)) reader.goOn("without the lost files");
    });
    await reader.load();
    reader.soon();
    await reader.last();
    seen.old = { says, changed: JSON.stringify(await look(files, copies)) !== left, wrong: JSON.parse(left).map(({ wrong }) => wrong) };
    return seen;
  },
  /** The last part of the large file gets a wrong length in both copies, and the player gives each of the two answers. */
  async "a damaged last part"({ bytes }) {
    const large = await database(bytes), files = new Map([[LARGE, large], [OTHER, large.slice(5000, 305_000)], [SMALL, small(300, "a")]]), first = await visit(copiesOf(NAME));
    for (const [path, its] of files) writeWhole(first.folder, path, its);
    await first.saved();
    first.keeping.close();
    const last = Math.ceil(bytes / PART) - 1;
    for (const its of await rawly()) await its("readwrite", (store) => store.put(large.slice(last * PART, bytes - 1), [LARGE, last]));
    const before = await allThatLies(), good = new Map(files), seen = {};
    good.delete(LARGE);
    for (const answer of ["keep nothing", "without the lost files"]) {
      let asked;
      countAnew();
      const next = await visit(copiesOf(NAME), ({ state, lost }) => {
        asked = { state, lost };
        return answer;
      }), { folder } = next;
      const its = seen[answer] = { asked, state: next.told().state, why: next.told().why, put: puts.size + counted.lists, stays: JSON.stringify(await allThatLies()) === JSON.stringify(before) };
      if (answer === "keep nothing") its.folder = folder.walk().files;
      else {
        its.wrong = wrongInFolder(folder, good);
        await next.saved();
        its.copies = (await look(good)).map(({ listed, wrong }) => ({ listed: Object.keys(listed), wrong }));
      }
      next.keeping.close();
    }
    return seen;
  },
};

try {
  postMessage({ told: await CASES[CASE](GIVEN) });
} catch (error) {
  postMessage({ failed: String(error?.stack ?? error) });
}
