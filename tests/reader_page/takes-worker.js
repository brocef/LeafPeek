// Gets one part as LeafPeek's reader does, and saves without a pause until another worker asks for the part. It notes when it gets the part and lets it go, and when each save begins and ends.
import { Hold } from "/lib/hold.js";
import { Pair } from "/lib/pair.js";
import { copiesOf, cut } from "/lib/store.js";

const SIZE = 1_000_000;
/** The clock is the same for all workers of a browser. */
const note = (what, number = null) => postMessage({ what, number, at: performance.timeOrigin + performance.now() });

let wanted = false, mayGo = true;
async function run({ part, asking }) {
  const hold = new Hold(part, { elsewhere: () => note("elsewhere"), unanswered: () => note("unanswered"), letGo: () => { wanted = true; } });
  await hold.take(asking);
  note("got");
  const store = await new Pair(copiesOf(part)).open();
  let number = (await store.list())?.savedAt ?? 0;
  note("found", number);
  for (let last = false; !last;) {
    last = wanted && mayGo; // what came up to now is in this save, and then nothing comes any more
    number += 1;
    note("saves", number);
    await store.save(new Map([["a", cut(new Uint8Array(SIZE).fill(number % 251))]]), [], { format: 1, savedAt: number, files: new Map([["a", SIZE]]) });
    note("saved", number);
  }
  store.close();
  note("frees");
  hold.free();
}
onmessage = ({ data }) => {
  if (data === "go") mayGo = true;
  else {
    mayGo = !data.waits; // with it, the worker lets go only once the test says so too
    void run(data);
  }
};
