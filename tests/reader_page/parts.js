// Files in parts in a real browser: each case tells what lies in the database afterwards, key by key, and what the reader's own code reads of it.
import { savesInOneCopy } from "/first-version.js";
import { Keeping } from "/lib/keeping.js";
import { Pair } from "/lib/pair.js";
import { copiesOf, cut, openStore, wholeOf } from "/lib/store.js";

const PATH = "plugin-data/scans.sqlite3", LARGE = 100_000; // 25 parts, of which the last has 1,696 bytes
/** Bytes of which no two parts are alike. */
const made = (size, seed) => new Uint8Array(size).map((_, at) => (Math.imul(at + 1, 2_654_435_761) >>> 24) ^ (Math.imul((at >> 12) + seed, 40_503) >>> 8));
const alike = (one, other) => one?.length === other.length && one.every((byte, at) => byte === other[at]);
const settled = (request) => new Promise((done, fail) => Object.assign(request, { onsuccess: () => done(request.result), onerror: () => fail(request.error) }));
const listOf = (files) => ({ format: 2, savedAt: 1, files: new Map(Object.entries(files)) });
/** What a save gets of a file when only these parts have changed. */
const some = (bytes, ...numbers) => ({ size: bytes.length, parts: new Map(numbers.map((number) => [number, bytes.slice(number * 4096, (number + 1) * 4096)])), all: false });

/** Does something with the database itself, past the reader's code. */
async function by(part, does, browsers = indexedDB) {
  const database = await settled(browsers.open(`leafpeek:${part}`)), change = database.transaction("files", "readwrite");
  const answer = await does(change.objectStore("files"));
  await new Promise((done) => { change.oncomplete = done; change.commit(); });
  database.close();
  return answer;
}
/** How many bytes lie under each key: a number for one value, a list for parts. */
const lies = (part, browsers) => by(part, async (files) => {
  const [keys, values] = await Promise.all([settled(files.getAllKeys()), settled(files.getAll())]), found = {};
  for (const [n, key] of keys.entries()) {
    if (key === "/list") continue;
    if (typeof key === "string") found[key] = values[n].length;
    else (found[`${key[0]} in parts`] ??= [])[key[1]] = values[n].length;
  }
  return found;
}, browsers);
const full = (size) => Array.from({ length: Math.ceil(size / 4096) }, (_, n) => Math.min(4096, size - n * 4096));

/** The puts, and the questions for values, that a piece of work asks of the browser. */
async function counted(work) {
  const { put, get, getAll } = IDBObjectStore.prototype, puts = [];
  let asked = 0;
  IDBObjectStore.prototype.put = function (value, key) { puts.push([key, value.length ?? null, value.buffer?.byteLength ?? null]); return put.call(this, value, key); };
  for (const [name, own] of Object.entries({ get, getAll })) IDBObjectStore.prototype[name] = function (...given) { if (given[0] !== "/list") asked += 1; return own.apply(this, given); };
  try {
    await work();
  } finally {
    Object.assign(IDBObjectStore.prototype, { put, get, getAll });
  }
  return { puts, asked };
}

const CASES = {
  async "from one value to parts and back"() {
    const old = made(LARGE, 1), next = made(LARGE, 2), small = made(65_536, 3), edge = made(65_537, 4), seen = [];
    await savesInOneCopy("forms", 1, { [PATH]: old, small });
    const store = await openStore("forms"), see = async (bytes) => seen.push([await lies("forms"), [...store.asOneValue()].sort(), alike(await wholeOf(store, PATH, bytes.length), bytes), (await store.paths()).sort()]);
    await see(old);
    for (const bytes of [next, small, edge]) {
      await store.save(new Map([[PATH, cut(bytes)]]), [], listOf({ [PATH]: bytes.length, small: 65_536 }));
      await see(bytes);
    }
    store.close();
    return { seen, full: [full(LARGE), full(65_537)] };
  },
  async "shorter, and cut at the end of a part"() {
    const store = await openStore("shorter"), bytes = made(LARGE, 1), seen = [];
    await store.save(new Map([[PATH, cut(bytes)]]), [], listOf({ [PATH]: LARGE }));
    for (const [size, ...numbers] of [[90_000, 21], [81_920]]) { // the second time no part has other bytes, so none is given
      const now = bytes.slice(0, size);
      await store.save(new Map([[PATH, some(now, ...numbers)]]), [], listOf({ [PATH]: size }));
      seen.push([await lies("shorter"), alike(await wholeOf(store, PATH, size), now)]);
    }
    store.close();
    return { seen, full: [full(90_000), full(81_920)] };
  },
  async "damaged"() {
    const size = 3_000_000, bytes = made(size, 1), last = Math.ceil(size / 4096) - 1, told = {};
    const harms = {
      "nothing": () => undefined, "a part is missing": (files) => files.delete([PATH, 5]), "the last part is missing": (files) => files.delete([PATH, last]),
      "one is too short": (files) => files.put(new Uint8Array(4095), [PATH, 5]), "the last one is too long": (files) => files.put(new Uint8Array(4096), [PATH, last]),
      "one is no bytes": (files) => files.put("x".repeat(4096), [PATH, 5]), "one too many": (files) => files.put(new Uint8Array(4096), [PATH, last + 1]), "a gap and one too many": (files) => { files.delete([PATH, 5]); files.put(new Uint8Array(4096), [PATH, last + 1]); },
    };
    for (const [name, harm] of Object.entries(harms)) {
      const store = await openStore(name);
      await store.save(new Map([[PATH, cut(bytes)], ["good", cut(made(3, 1))]]), [], listOf({ [PATH]: size, good: 3 }));
      await by(name, async (files) => void harm(files));
      const pieces = [], whole = await store.read(PATH, size, (at, piece) => pieces.push([at, piece.length]));
      const folder = { program: 1, walk: () => ({ version: 0, files: [] }), take() {}, letGo() {}, clear() {} };
      const state = await new Promise((tell) => void new Keeping({ open: async () => store, find: async () => null }, folder, 2, tell).load());
      told[name] = { whole, pieces, state: state.state, lost: state.lost };
      store.close();
    }
    return told;
  },
  async "one value of another size"() {
    const told = {};
    for (const [name, size, now] of [["a large one is shorter", LARGE, LARGE - 1], ["a large one is longer", LARGE, LARGE + 1], ["a small one is shorter", 300, 299], ["a small one is longer", 300, 301], ["a small one is empty", 300, 0]]) {
      await savesInOneCopy(name, 1, { [PATH]: made(size, 1), good: made(3, 1) });
      await by(name, async (files) => void files.put(made(now, 1), PATH));
      const store = await openStore(name), folder = { walk: () => [], read: () => null, write: () => undefined }, whole = await wholeOf(store, PATH, size);
      const { state, lost } = await new Promise((tell) => void new Keeping({ open: async () => store, find: async () => null }, folder, 2, tell).load());
      told[name] = { whole, state, lost };
      store.close();
    }
    return told;
  },
  async "a mistake of the caller"() {
    const size = LARGE, old = made(size, 1), store = await new Pair(copiesOf("mistakes")).open(), told = {}, sizes = { [PATH]: size, other: LARGE };
    await store.save(new Map([[PATH, cut(old)], ["other", cut(old)]]), [], listOf(sizes));
    const grown = made(120_000, 1), little = made(101_000, 1), less = made(90_000, 1), small = [["new", cut(made(3, 1))]];
    const tries = {
      "it grows, and not all new parts are given": [[[PATH, some(grown, 24, 25, 26, 28)]], { ...sizes, [PATH]: 120_000 }],
      "it grows, and its part that was the last is not given": [[[PATH, some(grown, 25, 26, 27, 28, 29)]], { ...sizes, [PATH]: 120_000 }],
      "it grows inside its last part, which is not given": [[[PATH, some(little, 3)]], { ...sizes, [PATH]: 101_000 }],
      "it is cut inside a part, which is not given": [[[PATH, some(less)]], { ...sizes, [PATH]: 90_000 }],
      "some parts of a file that is not there": [[["another", some(old, 3)]], { ...sizes, another: size }],
      "the list has another size than the file": [[[PATH, some(old, 3)]], { ...sizes, [PATH]: size + 1 }],
      "the list has another size for a file that did not change": [small, { ...sizes, new: 3, other: LARGE - 1 }],
      "the list lacks a file that is given": [small, sizes],
      "the list names a file that was never given": [[], { ...sizes, "never given": 5 }],
      "a file is listed and is to go": [[], sizes, ["other"]],
    };
    const both = () => Promise.all(copiesOf("mistakes").map(async (copy) => {
      const one = await copy.find(), list = await one.list(), files = await Promise.all([PATH, "other"].map((path) => wholeOf(one, path, LARGE)));
      one.close();
      return [list.count, list.files.size, ...files.map((bytes) => alike(bytes, old))];
    }));
    for (const [name, [changed, files, gone = []]] of Object.entries(tries)) {
      // Each by a store of its own: after a refusal the second copy counts as behind for a minute, and is not asked again
      const next = await new Pair(copiesOf("mistakes")).open();
      const { puts } = await counted(async () => { told[name] = await next.save(new Map(changed), gone, listOf(files)).then(() => "saved", ({ message }) => message); });
      told[name] = { why: told[name], puts: puts.length, both: await both() };
      next.close();
    }
    // And right ones pass: the first save after an opening, with a cut, a growth, and another file left as it is
    const steps = [[some(less, 21), less], [some(grown, 21, 22, 23, 24, 25, 26, 27, 28, 29), grown], [some(grown.slice(0, 81_920)), grown.slice(0, 81_920)]];
    const right = [];
    for (const [file, bytes] of steps) {
      const next = await new Pair(copiesOf("mistakes")).open();
      await next.save(new Map([[PATH, file]]), [], listOf({ ...sizes, [PATH]: bytes.length }));
      right.push([alike(await wholeOf(next, PATH, bytes.length), bytes), next.behind()]);
      next.close();
    }
    store.close();
    return { told, right };
  },
  async "saves over an old value, and without a list"() {
    await savesInOneCopy("old and large", 1, { [PATH]: made(LARGE, 1) }); // its list has no count
    const store = await openStore("old and large");
    await store.save(new Map([["small", cut(made(3, 1))]]), [], listOf({ [PATH]: LARGE, small: 3 }));
    const seen = { lies: await lies("old and large"), one: [...store.asOneValue()].sort() };
    store.close();
    for (const [name, list] of [["no list", null], ["a list that is none", { format: 1, savedAt: 1, files: "?" }]]) {
      await savesInOneCopy(name, 1, { left: made(3, 1) });
      await by(name, async (files) => void (list ? files.put(list, "/list") : files.delete("/list")));
      const store = await openStore(name);
      await store.save(new Map([[PATH, cut(made(LARGE, 1))]]), await store.paths(), listOf({ [PATH]: LARGE }));
      seen[name] = await lies(name);
      store.close();
    }
    return { ...seen, full: full(LARGE) };
  },
  async "deleted in both forms"() {
    await savesInOneCopy("gone", 1, { old: made(LARGE, 1), small: made(3, 1) });
    const store = await openStore("gone");
    await store.save(new Map([[PATH, cut(made(LARGE, 2))], [`${PATH}-2`, cut(made(LARGE, 3))]]), [], listOf({ old: LARGE, small: 3, [PATH]: LARGE, [`${PATH}-2`]: LARGE }));
    const before = await store.paths();
    await store.save(new Map(), ["old", PATH], listOf({ small: 3, [`${PATH}-2`]: LARGE }));
    const seen = { before, after: await store.paths(), lies: await lies("gone"), one: [...store.asOneValue()], full: full(LARGE) };
    store.close();
    return seen;
  },
  async "what is refused"() {
    const old = made(LARGE, 1), next = made(LARGE, 2);
    await savesInOneCopy("refused", 1, { [PATH]: old });
    const store = await openStore("refused"), seen = {}, wrong = (parts, all = true) => ({ size: LARGE, parts: new Map(parts), all }), all = [...cut(next).parts];
    const tries = {
      "some parts over one value": [some(next, 3)], "no part over one value": [some(next)], "one part fewer than all": [wrong(all.slice(1))], "a small file in part": [some(made(5000, 1), 1)],
      "a part of another length": [wrong([...all.slice(1), [0, new Uint8Array(5)]])], "the browser refuses the list": [cut(next), { more: () => "a function cannot be stored" }],
    };
    for (const [name, [file, more]] of Object.entries(tries)) {
      const { puts } = await counted(async () => { seen[name] = await store.save(new Map([["first", cut(made(3, 1))], [PATH, file]]), [], { ...listOf({ first: 3, [PATH]: file.size }), ...more }).then(() => null, ({ message }) => message); });
      seen[name] = { why: seen[name], puts: puts.length, lies: await lies("refused"), one: [...store.asOneValue()], same: alike(await wholeOf(store, PATH, LARGE), old), savedAt: (await store.list()).savedAt };
    }
    store.close();
    return seen;
  },
  async "what is put"() {
    const size = 2_000_000, bytes = made(size, 1), store = await new Pair(copiesOf("put")).open(), numbers = Array.from({ length: 40 }, (_, n) => n * 12 + 3), list = listOf({ [PATH]: size, small: 5 });
    await store.save(new Map([[PATH, cut(bytes)], ["small", cut(made(5, 1))]]), [], list);
    for (const number of numbers) bytes[number * 4096 + 7] ^= 1;
    const parts = await counted(() => store.save(new Map([[PATH, some(bytes, ...numbers)]]), [], list));
    const small = await counted(() => store.save(new Map([["small", cut(made(6, 1))]]), [], { ...list, files: new Map([[PATH, size], ["small", 6]]) }));
    const same = await Promise.all(copiesOf("put").map(async (copy) => {
      const one = await copy.find(), read = await wholeOf(one, PATH, size);
      one.close();
      return alike(read, bytes);
    }));
    store.close();
    return { numbers, parts, small, same };
  },
  async "a copy that is behind"() {
    const size = 2_000_000, bytes = made(size, 1), [first, second] = copiesOf("behind"), one = await first.open();
    const { puts: before } = await counted(() => one.save(new Map([[PATH, cut(bytes)]]), [], { ...listOf({ [PATH]: size }), count: 1 }));
    one.close();
    const store = await new Pair([first, second]).open();
    bytes[5 * 4096] ^= 1;
    const { puts } = await counted(() => store.save(new Map([[PATH, some(bytes, 5)]]), [], listOf({ [PATH]: size })));
    store.close();
    const other = await second.find(), same = alike(await wholeOf(other, PATH, size), bytes);
    other.close();
    return { puts: [before.length, puts.length], larger: [...before, ...puts].filter(([, length, behind]) => length !== behind).length, same };
  },
  async "how it is read"() {
    const store = await openStore("read"), size = 2_500_000, bytes = made(size, 1), seen = {};
    await store.save(new Map([[PATH, cut(bytes)], ["empty", cut(new Uint8Array())]]), [], listOf({ [PATH]: size, empty: 0 }));
    const pieces = async (path, size) => { const got = []; const whole = await store.read(path, size, (at, piece) => got.push([at, piece.length])); return { got, whole }; };
    [seen.parts, seen.empty, seen.none, seen.other] = [await pieces(PATH, size), await pieces("empty", 0), await pieces("not there", 0), await pieces(PATH, size - 1)];
    // As version 0.4 leaves it when it writes a copy whole that has parts: it does not know them, and its value is the newer one
    await by("read", async (files) => void files.put(made(size, 2), PATH));
    seen.beside = { ...await pieces(PATH, size), value: alike(await wholeOf(store, PATH, size), made(size, 2)), paths: (await store.paths()).sort() };
    store.close();
    const again = await openStore("read"), less = made(LARGE, 3);
    seen.one = [...again.asOneValue()].sort();
    await again.save(new Map([[PATH, cut(less)]]), [], listOf({ [PATH]: LARGE, empty: 0 }));
    seen.after = [await lies("read"), alike(await wholeOf(again, PATH, LARGE), less)];
    again.close();
    return { ...seen, full: full(LARGE) };
  },
};

try {
  const told = {};
  for (const [name, does] of Object.entries(CASES)) {
    step(name);
    told[name] = await does();
  }
  await fetch("/told", { method: "POST", body: JSON.stringify(told) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error?.stack ?? error)) });
}
