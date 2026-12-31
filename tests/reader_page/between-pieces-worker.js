// The real program breaks when a part of a file has come that is to replace an old one, and then all is saved, for tests/browser/after-a-fault.test.mjs. LeafPeek itself is not started.
import { breaks } from "./breaks.mjs"; // before a program is made
import { copiesOf, wholeOf } from "./lib/reader/store.js";
import { visit } from "./visits.js";
import { writeWhole } from "./whole-files.mjs";

const NAME = "between pieces", LARGE = "plugin-data/a_plugin/large.bin", SMALL = "settings/core.yaml";
/** Bytes by chance, the same for the same start, so that no two pieces are alike. */
const made = (size, start) => new Uint8Array(new Uint32Array(size / 4).map((_, n) => Math.imul(n + start, 2_654_435_761)).buffer);
const FILES = { old: made(1_500_000, 1), next: made(1_700_000, 500_000), before: made(300, 7), after: made(304, 9) };
const alike = (one, other) => one.length === other.length && one.every((byte, at) => byte === other[at]);
/** Which of the files above these bytes are, or what they are if none. */
const named = (bytes) => (bytes === null ? "not whole" : Object.keys(FILES).find((name) => alike(bytes, FILES[name])) ?? `${bytes.length} other bytes`);

/** What each copy holds by its own list, and whether anything lies there beside that. */
const copies = () => Promise.all(copiesOf(NAME).map(async (copy) => {
  const store = await copy.find(), { files } = await store.list(), paths = await store.paths(), holds = {};
  for (const [path, size] of files) holds[path] = named(await wholeOf(store, path, size));
  store.close();
  return { holds, beside: paths.filter((path) => !files.has(path)) };
}));

try {
  const { folder, anew, saved } = await visit(copiesOf(NAME)), seen = {};
  writeWhole(folder, LARGE, FILES.old);
  writeWhole(folder, SMALL, FILES.before);
  await saved();
  seen.before = await copies();
  let pieces = 0;
  breaks(({ inside, name }) => inside === "page_take" && name === "called" && (pieces += 1) === 3, { how: "stack" });
  try {
    writeWhole(folder, LARGE, FILES.next);
  } catch (error) {
    seen.fault = error.constructor.name;
  }
  breaks(null);
  seen.pieces = pieces;
  anew();
  writeWhole(folder, SMALL, FILES.after); // so that the copies show that this save was made
  await saved();
  seen.after = await copies();
  writeWhole(folder, LARGE, FILES.next);
  await saved();
  seen.again = await copies();
  postMessage({ told: seen });
} catch (error) {
  postMessage({ failed: String(error?.stack ?? error) });
}
