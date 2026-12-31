// The very first save of the version with two copies, over what the version with one copy had left, for a browser that is killed in the middle of it. The worker's name says at which moment it asks for that.
// Started once more with the same profile, it says what is there. The page's mark counts as gone, as in store-worker.js.
import { savesInOneCopy } from "/first-version.js";
import { Pair } from "/lib/pair.js";
import { copiesOf, cut, wholeOf } from "/lib/store.js";

const post = (path, what) => fetch(path, { method: "POST", body: JSON.stringify(what) });
const PART = "updated", PATHS = ["a", "folder/b"], SIZE = 2_000_000;
const filled = (number) => new Uint8Array(SIZE).fill(number);

/** The copies, of which each tells when its save begins, and waits before that where `holds` says so. */
const watched = (holds) => copiesOf(PART).map((copy, n) => ({
  ...copy,
  async open() {
    const store = await copy.open();
    return { ...store, async save(...given) {
      const which = n === 0 ? "first" : "second";
      if (holds === `before the ${which}`) {
        await post("/kill", which);
        await new Promise(() => undefined);
      }
      const saving = store.save(...given);
      if (holds === `during the ${which}`) void post("/kill", which);
      return saving;
    } };
  },
}));

try {
  const old = await copiesOf(PART)[0].find();
  old?.close();
  if (!old && !await copiesOf(PART)[1].find()) {
    await savesInOneCopy(PART, Date.now() - 1000, Object.fromEntries(PATHS.map((path) => [path, filled(1)])));
    const store = await new Pair(watched(self.name), { marked: async () => false }).open();
    // One of the two files has changed, so a mixture of both saves would show.
    await store.save(new Map([["a", cut(filled(2))]]), [], { format: 1, savedAt: Date.now(), files: new Map(PATHS.map((path) => [path, SIZE])) });
    await post("/saved", null);
  } else {
    const store = await new Pair(copiesOf(PART), { marked: async () => false }).open(), list = await store.list();
    const files = await Promise.all(PATHS.map(async (path) => { const bytes = await wholeOf(store, path, SIZE); return bytes?.every((one) => one === bytes[0]) ? bytes[0] : null; }));
    await post("/left", { listed: [...list.files.keys()], files });
  }
} catch (error) {
  await post("/failed", String(error?.stack ?? error));
}
