// Says what the last save left, and then saves without a pause: three files of 2 MB, each filled with the save's number, so that a mixture of two saves shows at once.
// With two copies the page's mark counts as gone, as when a crash took it too. Then only the small database `leafpeek-had:` keeps a damage from being taken for a deletion, so it must go with the first copy.
// The worker's name says how: "one copy", or "two copies" as LeafPeek's reader has them, or "two copies, <n> saves".
import { Pair } from "/lib/pair.js";
import { copiesOf, cut, findStore, openStore, wholeOf } from "/lib/store.js";

const post = (path, what) => fetch(path, { method: "POST", body: JSON.stringify(what) });
const PATHS = ["a", "folder/b", "folder/c"];

async function left(store) {
  const list = await store.list();
  if (!list) return { number: 0, files: [] };
  const files = await Promise.all([...list.files].map(async ([path, size]) => {
    const bytes = await wholeOf(store, path, size);
    return [path, bytes !== null, bytes?.every((one) => one === list.savedAt % 251) ?? false];
  }));
  return { number: list.savedAt, files };
}

/** Of each of the two copies, the number of its save, or null where it holds none. */
const each = () => Promise.all(copiesOf("killed").map(async (copy) => {
  const store = await copy.find(), number = (await store?.list())?.savedAt ?? null;
  store?.close();
  return number;
}));

/** What a save does whose list, the last thing that is put, cannot be stored, and a database that is taken away. */
async function refusals() {
  const store = await openStore("refusals"), bytes = (text) => cut(new TextEncoder().encode(text));
  const list = (savedAt, sizes) => ({ format: 1, savedAt, files: new Map(Object.entries(sizes)) });
  const contents = async () => {
    const { files } = await store.list();
    return Promise.all((await store.paths()).map(async (path) => [path, new TextDecoder().decode(await wholeOf(store, path, files.get(path) ?? NaN) ?? undefined)]));
  };
  const now = async () => ({ savedAt: (await store.list()).savedAt, files: await contents() });
  await store.save(new Map([["a", bytes("one")], ["b", bytes("two")]]), [], list(1, { a: 3, b: 3 }));
  const before = await now();
  const why = await store.save(new Map([["a", bytes("ONE")], ["c", bytes("three")]]), ["b"], { ...list(2, { a: 3, c: 5 }), more: () => "a function cannot be stored" }).then(() => null, ({ name }) => name);
  const after = await now();
  await store.save(new Map([["c", bytes("three")]]), ["a"], list(3, { b: 3, c: 5 }));
  const later = await now();
  const heldBefore = store.lost();
  const another = await findStore("refusals"), found = (await another.list()).savedAt;
  another.close();
  // `blocked` can come while the connections above are still closing. Then the deleting waits for them.
  await new Promise((done, fail) => Object.assign(indexedDB.deleteDatabase("leafpeek:refusals"), { onsuccess: done, onerror: fail }));
  const closed = await store.save(new Map(), [], list(4, {})).then(() => null, ({ name }) => name);
  const none = await findStore("refusals"), names = (await indexedDB.databases()).map(({ name }) => name);
  return { before, why, after, later, heldBefore, found, lost: store.lost(), closed, none, made: names.includes("leafpeek:refusals") };
}

try {
  const two = self.name !== "one copy", copies = two ? await each() : null;
  const store = two ? await new Pair(copiesOf("killed"), { marked: async () => false }).open() : await openStore("killed");
  const found = await left(store);
  await post("/left", { ...found, copies, refusals: found.number === 0 && !two ? await refusals() : null });
  const last = found.number + Number(/, (\d+) saves$/.exec(self.name)?.[1] ?? Infinity);
  for (let number = found.number + 1; number <= last; number++) {
    const files = new Map(PATHS.map((path) => [path, cut(new Uint8Array(2_000_000).fill(number % 251))]));
    await store.save(files, [], { format: 1, savedAt: number, files: new Map([...files].map(([path, { size }]) => [path, size])) });
    void post("/saved", number);
    // When the test may kill the browser: at any moment of the next save, and not only at its beginning. Right after a save hardly any kill does damage.
    if (last === Infinity) setTimeout(() => post("/moment", number), Math.random() * 20);
  }
} catch (error) {
  await post("/failed", String(error));
}
