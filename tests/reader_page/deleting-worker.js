// Saves into one part without a pause, as a reader would at its fastest, and says how that ended; or hangs with the part open.
import { Pair } from "/lib/pair.js";
import { copiesOf, cut } from "/lib/store.js";

onmessage = async ({ data: { part, hangs } }) => {
  const store = await new Pair(copiesOf(part)).open();
  const save = (number) => store.save(new Map([["a", cut(new Uint8Array(500_000).fill(number % 251))]]), [], { format: 1, savedAt: number, files: new Map([["a", 500_000]]) });
  await save(1);
  postMessage("saves");
  if (hangs) for (;;);
  let refused = 0;
  for (let number = 2; refused < 5; number++) await save(number).catch(() => refused++); // tries on after the end, as nothing here looks at `lost`
  postMessage(store.lost());
};
