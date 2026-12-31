// One of the two copies refuses a save, and what it holds once it takes one again. The clock is the test's, so nobody waits the minute.
import { Pair } from "/lib/pair.js";
import { copiesOf } from "/lib/store.js";
import { after, contentsOf, GOES, LARGE, look, save, stateOf } from "/states.js";

const one = stateOf(1), { size } = one.files.get(LARGE);
const two = after(one, [{ path: LARGE, size: 400 * 4096, parts: [7] }, { path: GOES }]); // a part, a cut at the end of a part, and a deletion
const three = after(two, [{ path: LARGE, size: 400 * 4096, parts: [9] }]), four = after(three, [{ path: LARGE, size: 400 * 4096, parts: [11] }]); // other parts of it alone
const states = [stateOf(0), one, two, three, four];

/** @param which refuses
 * @param old whether version 0.4 wrote the first state */
async function round(which, old) {
  const part = `${which} refuses, ${old}`, looks = () => look(part, (number) => states[number]);
  let refuses = false, now = 0;
  if (old) {
    const [{ Pair: OldPair }, { copiesOf: olds }] = await Promise.all([import("/old/pair.js"), import("/old/store.js")]), files = contentsOf(one);
    const store = await new OldPair(olds(part)).open();
    await store.save(files, [], { format: 1, savedAt: 1, files: new Map([...files].map(([path, { length }]) => [path, length])) });
    store.close();
  }
  const copies = copiesOf(part).map((copy, n) => ({
    ...copy,
    async open() {
      const store = await copy.open();
      return { ...store, save: (changed, gone, list) => store.save(changed, gone, n === which && refuses ? { ...list, more: () => "a function cannot be stored" } : list) };
    },
  }));
  const store = await new Pair(copies, { clock: () => now, warn() {}, format: 2 }).open(), seen = [];
  if (!old) await save(store, states[0], one);
  refuses = true;
  await save(store, one, two);
  seen.push(await looks());
  await save(store, two, three); // within the minute it is not asked
  seen.push(await looks());
  const behind = [store.behind()];
  [refuses, now] = [false, 60_000];
  behind.push(store.behind());
  await save(store, three, four);
  seen.push(await looks());
  behind.push(store.behind());
  store.close();
  return { seen, behind };
}

try {
  if (size <= 400 * 4096) throw new Error("it is no cut");
  const old = self.old === true; // said by the page
  await fetch("/told", { method: "POST", body: JSON.stringify([await round(0, old), await round(1, old)]) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error?.stack ?? error)) });
}
