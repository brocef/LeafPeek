// Says what each of the two copies holds, and then saves the states of states.js without a pause, only what has changed, until the browser is killed; or with the name "<n> saves" so many of them.
// The page's mark counts as gone, as when a crash took it too. Then only the small database `leafpeek-had:` keeps a damage from being taken for a deletion, so it must go with the first copy.
import { Pair } from "/lib/pair.js";
import { copiesOf } from "/lib/store.js";
import { look, save, stateOf } from "/states.js";

const post = (path, what) => fetch(path, { method: "POST", body: JSON.stringify(what) });

try {
  const copies = await look("killed"), store = await new Pair(copiesOf("killed"), { marked: async () => false, format: 2 }).open();
  const found = (await store.list())?.savedAt ?? 0;
  await post("/left", { number: found, copies });
  const last = found + Number(/^(\d+) saves$/.exec(self.name)?.[1] ?? Infinity);
  for (let number = found + 1; number <= last; number += 1) {
    await save(store, stateOf(number - 1), stateOf(number));
    void post("/saved", number);
    // When the test may kill the browser: at any moment of the next save, and not only at its beginning
    if (last === Infinity) setTimeout(() => post("/moment", number), Math.random() * 20);
  }
} catch (error) {
  await post("/failed", String(error?.stack ?? error));
}
