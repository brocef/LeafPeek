// Which files there are after which save, for the tests that kill a browser while it saves and look afterwards what is there. The number of a save says everything, so whoever knows the number in a copy's list knows what
// that copy must hold. A state remembers of each part of a file only which save gave it its bytes, and the bytes follow from that.
import { copiesOf, cut, IN_ONE, lengthOf, PART, partsIn, wholeOf } from "/lib/store.js";

export const LARGE = "plugin-data/scans.sqlite3", GOES = "folder/goes", EDGE = "folder/edge", SMALL = "settings/core.yaml";
const NOTHING = { number: 0, files: new Map() };

/** The next state. Each change is `{ path, size, parts }`, where these parts get other bytes, or `{ path }` for a file that goes. A new file, and a part of another length, gets all its bytes anew. */
export function after(state, changes) {
  const number = state.number + 1, files = new Map(state.files);
  for (const { path, size, parts = [] } of changes) {
    const old = files.get(path);
    if (size === undefined) files.delete(path);
    else {
      const from = (n) => (!old || parts.includes(n) || n >= old.from.length || lengthOf(n, size) !== lengthOf(n, old.size) ? number : old.from[n]);
      files.set(path, { size, made: old?.made ?? number, changed: number, from: Array.from({ length: partsIn(size) }, (_, n) => from(n)) });
    }
  }
  return { number, files };
}

/** Numbers by chance, the same for the same save: whole ones from 0 to below `most`. */
function chances(seed) {
  let state = Math.imul(seed, 2_654_435_761);
  return (most) => {
    state = (Math.imul(state, 1_103_515_245) + 12_345) >>> 0;
    return (state >>> 8) % most;
  };
}

/** What save number so-and-so changes. In turns of six: a large file is cut at the end of a part, with no part given, and another one goes, which comes back later, now and then empty; a third goes over 64 KB and back to
 * exactly 64 KB, the most that lies in one value. Beside that a few parts of the large file change, and with each fourth save 200. */
function changesOf(number, { files }) {
  if (number === 1) return [{ path: LARGE, size: 2_000_000 }, { path: GOES, size: 300_000 }, { path: EDGE, size: 60_000 }, { path: SMALL, size: 500 }];
  const chance = chances(number), turn = number % 6, { size: before } = files.get(LARGE), changes = [{ path: SMALL, size: 400 + chance(300), parts: [0] }];
  if (turn === 2) return [...changes, { path: LARGE, size: (partsIn(before) - 1 - chance(20)) * PART }, { path: GOES }];
  const size = turn === 5 ? 2_000_000 + chance(200_000) : before, many = number % 4 === 0 ? 200 : 1 + chance(6);
  changes.push({ path: LARGE, size, parts: Array.from({ length: many }, () => chance(partsIn(size))) });
  if (turn === 4) changes.push({ path: GOES, size: [300_000, 40_000, 0][chance(3)] });
  if (turn % 2 === 1 && turn !== 5) changes.push({ path: EDGE, size: IN_ONE + 1 + chance(20_000), parts: [3] });
  if (turn === 0) changes.push({ path: EDGE, size: IN_ONE, parts: [3] });
  return changes;
}

const states = [NOTHING];
/** What there is after save number so-and-so. */
export function stateOf(number) {
  while (states.length <= number) states.push(after(states.at(-1), changesOf(states.length, states.at(-1))));
  return states[number];
}

/** The bytes of one part. No two parts are alike, and none is like itself after another save. */
function bytesOf(path, { size, from }, n) {
  const words = new Uint32Array(PART / 4);
  let word = Math.imul(from[n], 2_654_435_761) ^ Math.imul(n + 1, 40_503) ^ Math.imul(path.length, 97_531);
  for (let at = 0; at < words.length; at += 1) words[at] = word = (Math.imul(word, 1_664_525) + 1_013_904_223) >>> 0;
  return new Uint8Array(words.buffer).slice(0, lengthOf(n, size));
}

/** All files of a state, by their paths. */
export const contentsOf = ({ files }) => new Map([...files].map(([path, file]) => {
  const bytes = new Uint8Array(file.size);
  for (let n = 0; n < file.from.length; n += 1) bytes.set(bytesOf(path, file, n), n * PART);
  return [path, bytes];
}));

/** Saves a state over the one before it, and gives the store only what has changed, as LeafPeek does. Fails when the store does. */
export async function save(store, before, state) {
  const one = store.asOneValue(), changed = new Map();
  for (const [path, file] of state.files) {
    if (file.changed <= before.number) continue;
    const all = !before.files.has(path) || file.made > before.number || file.size <= IN_ONE || one.has(path);
    changed.set(path, { size: file.size, all, parts: new Map([...file.from.keys()].filter((n) => all || file.from[n] > before.number).map((n) => [n, bytesOf(path, file, n)])) });
  }
  await store.save(changed, [...before.files.keys()].filter((path) => !state.files.has(path)), { format: 2, savedAt: state.number, files: new Map([...state.files].map(([path, { size }]) => [path, size])) });
}

/** In what these files, by their paths, differ from a state. A file that is not whole is null. */
export function wrongIn(files, state) {
  const wrong = [...files.keys()].filter((path) => !state.files.has(path)).map((path) => `${path} is there`);
  for (const [path, file] of state.files) {
    const bytes = files.get(path);
    if (!bytes) wrong.push(`${path} is ${bytes === null ? "not whole" : "missing"}`);
    else if (bytes.length !== file.size) wrong.push(`${path} has ${bytes.length} bytes and not ${file.size}`);
    else {
      const other = [...cut(bytes).parts].filter(([n, part]) => { const right = bytesOf(path, file, n); return part.some((byte, at) => byte !== right[at]); }).map(([n]) => n);
      if (other.length) wrong.push(`${path} has other bytes in ${other.length} parts, first in ${other[0]}`);
    }
  }
  return wrong;
}

/** Each copy by itself: the number of its save, or null where there is none; what is wrong in it, compared with the state of that number; and which files above 64 KB lie in one value, as version 0.4 left them.
 * @param of gives the state of a number */
export const look = (part, of = stateOf) => Promise.all(copiesOf(part).map(async (copy) => {
  const store = await copy.find(), list = await store?.list();
  if (!list) {
    const left = await store?.paths() ?? [];
    store?.close();
    return { number: null, wrong: left.map((path) => `${path} is there without a list`), large: [] };
  }
  const paths = await store.paths(), files = new Map(await Promise.all(paths.map(async (path) => [path, await wholeOf(store, path, list.files.get(path) ?? NaN)]))), one = store.asOneValue();
  store.close();
  const unlisted = [...list.files.keys()].filter((path) => !files.has(path)).map((path) => `${path} is listed and not there`);
  return { number: list.savedAt, wrong: [...unlisted, ...wrongIn(files, of(list.savedAt))], large: paths.filter((path) => one.has(path) && list.files.get(path) > IN_ONE) };
}));
