// One save, for a browser that is killed at a certain moment of it. The worker's name says what is saved, and at which moment it asks for the kill: "<what>, <when>". Started once more with the same profile, it says what each
// copy holds, saves once more, and says it again. The page's mark counts as gone, as in states-worker.js.
import { savesInOneCopy } from "/first-version.js";
import { Pair } from "/lib/pair.js";
import { copiesOf } from "/lib/store.js";
import { contentsOf, look, save, stateOf } from "/states.js";

const post = (path, what) => fetch(path, { method: "POST", body: JSON.stringify(what) });
const NAME = "killed once", [what, when] = self.name.split(", ");
const BEFORE = ["before the first write", "between the two copies"], DURING = ["during the first write", "during the second write"];

let begun = null; // how many copies have begun the save that counts
let refuses = null, now = 0;
const copies = copiesOf(NAME).map((copy, which) => ({
  ...copy,
  async open() {
    const store = await copy.open();
    return { ...store, async save(changed, gone, list) {
      if (which === refuses) return store.save(changed, gone, { ...list, more: () => "a function cannot be stored" }); // the browser itself refuses
      const n = begun === null ? NaN : begun++;
      if (when === BEFORE[n]) {
        await post("/kill", when);
        await new Promise(() => undefined);
      }
      const saving = store.save(changed, gone, list);
      if (when === DURING[n]) void post("/kill", when);
      return saving;
    } };
  },
}));
const opened = () => new Pair(copies, { marked: async () => false, format: 2, clock: () => now, warn() {} }).open();

/** Each brings about what lies there before, and gives the store, and the last state in it. */
const FIRST = {
  async "a file of version 0.4"() { // state 3 changes parts of the large file, and another file goes over 64 KB
    const [{ Pair: OldPair }, { copiesOf: old }] = await Promise.all([import("/old/pair.js"), import("/old/store.js")]), files = contentsOf(stateOf(2));
    const store = await new OldPair(old(NAME)).open();
    await store.save(files, [], { format: 1, savedAt: 2, files: new Map([...files].map(([path, { length }]) => [path, length])) });
    store.close();
    return [await opened(), stateOf(2)];
  },
  async "one copy of the first version"() {
    await savesInOneCopy(NAME, 2, Object.fromEntries(contentsOf(stateOf(2))));
    return [await opened(), stateOf(2)];
  },
  async "a cut and a deletion"() {
    const store = await opened();
    await save(store, stateOf(0), stateOf(1));
    return [store, stateOf(1)];
  },
  async "a copy that was behind"() { // it has refused the cut and the deletion
    const store = await opened();
    await save(store, stateOf(0), stateOf(1));
    refuses = 1;
    await save(store, stateOf(1), stateOf(2));
    [refuses, now] = [null, 60_000];
    return [store, stateOf(2)];
  },
};

try {
  const before = await look(NAME);
  if (before.every(({ number }) => number === null)) {
    const [store, state] = await FIRST[what]();
    begun = 0;
    self.itCounts = true; // for a store.js with a fault that a test has planted
    await save(store, state, stateOf(state.number + 1));
    await post("/saved", null);
  } else {
    await post("/left", before);
    const store = await opened(), state = stateOf((await store.list()).savedAt);
    await save(store, state, stateOf(state.number + 1));
    await post("/again", { taken: state.number, copies: await look(NAME) });
  }
} catch (error) {
  await post("/failed", String(error?.stack ?? error));
}
