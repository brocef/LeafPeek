// Who may use how much of the room that LeafPeek has in a player's browser, and what is held back when it runs out (docs/browser-reader.md, "Who gives up room first"). LeafPeek's program has the same order for single writes
// (rust/host/src/plugins/room.rs), and tests/room.json holds both to the same cases.
//
// **What belongs together is held back together,** so that what is kept of it is always of one moment: all databases of a plugin with the files that SQLite lays beside them, or all that a plugin from a file has.
import type { HeldBack } from "./messages.js";

export interface Most {
  bytes: number;
  files: number;
}

/** The rows of the order. The first gives up room first. Each may grow only as long as all files together stay within its numbers. */
export const ROWS = {
  /** What plugins from files have, their code too. */
  "from files": { bytes: 180_000_000, files: 1800 },
  /** The databases of LeafPeek's own plugins, and whatever else has more than 1 MB. */
  databases: { bytes: 180_000_000, files: 2200 },
  /** New small pictures of items, by which LeafPeek knows them again. */
  pictures: { bytes: 200_000_000, files: 2000 },
  /** Settings, sessions and other small files of LeafPeek and its own plugins. Beyond this nothing at all is saved. */
  small: { bytes: 220_000_000, files: 2200 },
} as const satisfies Record<string, Most>;
export type Row = keyof typeof ROWS;
/** What all plugins from files may have together, besides. */
export const FROM_FILES: Most = { bytes: 50_000_000, files: 200 };
/** Bytes of the largest file that counts as small. */
export const SMALL = 1_000_000;

/** They can hold other players' names, so they are not kept. */
const LOGS = "logs/";
export const isKept = (path: string): boolean => !path.startsWith(LOGS);

const DATABASE = /\.sqlite3(-journal|-wal|-shm)?$/;
const PICTURE = /^items\/.+\.png$/, LIST_OF_PICTURES = "items/seen.json";

/** @param size the larger of what is kept of the file and what it has now */
export function rowOf(path: string, size: number): Row {
  if (path.startsWith("loaded/")) return "from files";
  if (DATABASE.test(path) || size > SMALL) return "databases";
  return PICTURE.test(path) ? "pictures" : "small";
}

/** The folder of the plugin that a path lies in, such as `plugin-data/market_analyzer`, or null. */
const folderOf = (path: string): string | null => /^(?:plugin-data|loaded)\/[^/]+(?=\/)/.exec(path)?.[0] ?? null;

type Sizes = ReadonlyMap<string, number>;

/** What is saved or held back as one. */
interface Whole {
  row: Row;
  /** Of LeafPeek's own files no plugin. */
  plugin: string | null;
  paths: string[];
  now: Most;
  kept: Most;
}

export interface Plan {
  /** Not even the small files fit: then nothing is saved. */
  full: boolean;
  /** The files as they are kept after this save, with their sizes. */
  files: Map<string, number>;
  /** Each path that is held back, with the size that is kept of it. Null where nothing is. */
  held: Map<string, number | null>;
  /** The same for the player. */
  heldBack: HeldBack[];
}

const plus = (one: Most, other: Most): Most => ({ bytes: one.bytes + other.bytes, files: one.files + other.files });
const less = (one: Most, other: Most): Most => ({ bytes: one.bytes - other.bytes, files: one.files - other.files });
const within = (one: Most, most: Most): boolean => one.bytes <= most.bytes && one.files <= most.files;
const NOTHING: Most = { bytes: 0, files: 0 };
export const sumOf = (sizes: Iterable<number>): Most => {
  const sum = { ...NOTHING };
  for (const size of sizes) [sum.bytes, sum.files] = [sum.bytes + size, sum.files + 1];
  return sum;
};

/** What a save may keep. Only sizes are looked at. What does not grow is always kept as it is now, also where there is too much already: whoever takes something away must never be held back.
 * @param now the files that LeafPeek has
 * @param kept those of the last save */
export function plan(now: Sizes, kept: Sizes): Plan {
  const wholes = new Map<string, Whole>();
  for (const path of new Set([...now.keys(), ...kept.keys()])) {
    const has = now.get(path), had = kept.get(path), row = rowOf(path, Math.max(has ?? 0, had ?? 0)), folder = folderOf(path);
    const together = row === "from files" || row === "databases"; // so a large file that got another name does not count as a new one, whose old one goes
    const name = `${row} ${together ? folder : path}`;
    const whole = wholes.get(name) ?? { row, plugin: folder && folder.slice(folder.indexOf("/") + 1), paths: [], now: NOTHING, kept: NOTHING };
    whole.paths.push(path);
    if (has !== undefined) whole.now = plus(whole.now, { bytes: has, files: 1 });
    if (had !== undefined) whole.kept = plus(whole.kept, { bytes: had, files: 1 });
    wholes.set(name, whole);
  }
  const all = [...wholes.values()], growing = new Set(all.filter((one) => !within(one.now, one.kept))), strangers = (one: Whole) => one.row === "from files";
  const before = (one: Whole) => (growing.has(one) ? one.kept : one.now), add = (ones: Whole[]) => ones.map(before).reduce(plus, NOTHING);
  let sum = add(all), ofStrangers = add(all.filter(strangers));

  const small = [...growing].filter(({ row }) => row === "small").map(({ now, kept }) => less(now, kept)).reduce(plus, NOTHING);
  sum = plus(sum, small);
  const full = !within(small, NOTHING) && !within(sum, ROWS.small), held = new Map<string, number | null>(), heldBack: HeldBack[] = [];
  const hold = (path: string) => held.set(path, kept.get(path) ?? null);
  for (const row of ["pictures", "databases", "from files"] as const) {
    for (const one of [...growing].filter((one) => one.row === row).sort((one, other) => (one.paths[0]! < other.paths[0]! ? -1 : 1))) {
      const more = less(one.now, one.kept), then = plus(sum, more), theirs = plus(ofStrangers, more);
      if (within(then, ROWS[row]) && (!strangers(one) || within(theirs, FROM_FILES))) {
        sum = then;
        if (strangers(one)) ofStrangers = theirs;
        continue;
      }
      one.paths.forEach(hold);
      if (!heldBack.some(({ what, plugin }) => what === row && plugin === one.plugin)) heldBack.push({ what: row, plugin: one.plugin });
    }
  }
  // The list names each picture. Kept without one of them, it would say for ever that LeafPeek has that picture already
  if (heldBack.some(({ what }) => what === "pictures")) hold(LIST_OF_PICTURES);

  const files = new Map([...now].filter(([path]) => !held.has(path)));
  for (const [path, size] of held) if (size !== null) files.set(path, size);
  return { full, files, held, heldBack };
}
