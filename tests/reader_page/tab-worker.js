// A tab, as far as its data go: it gets the player's part, puts what is kept into a folder in its memory, saves, and lets the part go when another tab asks. The worker's name says whose code does it: "/lib/" for today's, "/old/"
// for version 0.4's. The files are those of states.js, and each list has their number for its time.
import { lengthOf, PART, partsIn } from "/lib/store.js";
import { contentsOf, stateOf, wrongIn } from "/states.js";

const base = self.name, isOld = base === "/old/";
const [{ Hold }, { Keeping }, { Pair }, { copiesOf }] = await Promise.all(["hold", "keeping", "pair", "store"].map((name) => import(`${base}${name}.js`)));

let version = 0, coming, state = 0, hold, keeping;
const files = new Map(); // of each path its bytes, and the changes that made it, changed it and changed each part
function write(path, bytes) {
  const old = files.get(path), kept = (n) => old && lengthOf(n, bytes.length) === lengthOf(n, old.bytes.length) && bytes.subarray(n * PART, (n + 1) * PART).every((byte, at) => byte === old.bytes[n * PART + at]);
  version += 1;
  files.set(path, { bytes, made: old?.made ?? version, version, changed: Date.now(), parts: Array.from({ length: partsIn(bytes.length) }, (_, n) => (kept(n) ? old.parts[n] : version)) });
}
const found = () => [...files].map(([path, { bytes, changed, version: its }]) => ({ path, size: bytes.length, changed, version: its }));
const folder = isOld ? { walk: found, read: (path) => files.get(path).bytes.slice(), write } : {
  program: 1,
  walk: () => ({ version, files: found() }),
  changed: (path, since) => {
    const { made, parts } = files.get(path), all = made > since;
    return { all, parts: [...parts.keys()].filter((n) => all || parts[n] > since) };
  },
  read: (path, at, length) => files.get(path).bytes.slice(at, at + length),
  take(path, size, at, bytes) {
    if (at === 0) coming = new Uint8Array(size);
    coming.set(bytes, at);
    if (at + bytes.length === size) write(path, coming);
  },
  letGo() {},
  holdBack() {},
  clear: () => files.clear(),
};

const DOES = {
  async take() {
    files.clear();
    hold = new Hold("tabs", { elsewhere() {}, unanswered() {}, letGo: () => void letGo() });
    await hold.take(true);
    keeping = new Keeping(new Pair(copiesOf("tabs"), { format: 2 }), folder, isOld ? 1 : 2, ({ state: told, savedAt }) => postMessage(`${told} ${savedAt}`), undefined, () => state);
    await keeping.load(); // it waits for `answer` where the data are newer
    postMessage("loaded");
  },
  /** The files become those of this state. Nothing is saved yet. */
  change(number) {
    state = number;
    const contents = contentsOf(stateOf(number));
    for (const path of files.keys()) if (!contents.has(path)) files.delete(path);
    for (const [path, bytes] of contents) write(path, bytes);
  },
  save: () => keeping.soon(),
  holds: (number) => postMessage(`holds ${JSON.stringify(wrongIn(new Map([...files].map(([path, { bytes }]) => [path, bytes])), stateOf(number)))}`),
  answer: () => keeping.goOn("without the lost files"),
};
/** As LeafPeek's reader does when another tab asks. */
async function letGo() {
  const why = await keeping.last();
  keeping.close();
  hold.free();
  postMessage(`freed ${why}`);
}
onmessage = async ({ data: [what, given] }) => {
  try {
    await DOES[what](given);
  } catch (error) {
    postMessage(`failed ${error?.stack ?? error}`);
  }
};
postMessage("ready");
