// Who may use how much of the room that LeafPeek has in a player's browser, and what is held back when it runs out (docs/browser-reader.md, "Who gives up room first"). LeafPeek's program has the same order for single writes
// (rust/host/src/plugins/room.rs), and tests/room.json holds both to the same cases.
//
// **What belongs together is held back together,** so that what is kept of it is always of one moment: all databases of a plugin with the files that SQLite lays beside them, or all that a plugin from a file has.
import type { HeldBack } from "./messages.js";

export interface Most {
  bytes: number;
  files: number;
}

/** The rows of the order. The first gives up room first. Those of LeafPeek's own may grow only as long as all of LeafPeek's own files stay within their numbers, as if there were no plugin from a file. */
export const ROWS = {
  /** What plugins from files have, their code too, but for LeafPeek's note of what one could not keep. It may grow only as long as **all** files, LeafPeek's own among them, stay within these numbers, and theirs within `FROM_FILES`. */
  "from files": { bytes: 180_000_000, files: 1800 },
  /** The databases of LeafPeek's own plugins, by their names. */
  databases: { bytes: 180_000_000, files: 2200 },
  /** New small pictures of items, by which LeafPeek knows them again. */
  pictures: { bytes: 200_000_000, files: 2000 },
  /** Settings, sessions and all other files of LeafPeek and its own plugins, whatever their size. Beyond this nothing at all is saved.
   *
   * What one step changes in two files must lie in one row. Else a save could keep one half of it, such as that the running session is gone, and hold back the other, that it is in the list of ended ones. */
  small: { bytes: 220_000_000, files: 2200 },
} as const satisfies Record<string, Most>;
export type Row = keyof typeof ROWS;
/** What all plugins from files may have together, besides. */
export const FROM_FILES: Most = { bytes: 50_000_000, files: 200 };
/** The most of everything, whatever its row. The rows do not reach it by themselves: it is there so that a fault in one of them cannot fill the browser without end. */
export const ALL: Most = { bytes: 270_000_000, files: 2400 };

/** They can hold other players' names, so they are not kept. */
const LOGS = "logs/";
export const isKept = (path: string): boolean => !path.startsWith(LOGS);

/** The sum of LeafPeek's own files, by which its rows are measured. */
export const ownOf = (files: Sizes): Most => sumOf([...files].filter(([path]) => rowOf(path) !== "from files").map(([, size]) => size));

/** What LeafPeek notes of a plugin from a file: since when nothing of its database was kept (rust/web/src/shut_in.rs). It is LeafPeek's own and stands by itself. Held back with all that the plugin has, it would be missing just where it
 * is needed: when there is no room. */
const NOT_KEPT = /^loaded\/[^/]+\/data\.not-kept\.json$/;
const DATABASE = /\.sqlite3(-journal|-wal|-shm)?$/;
const PICTURE = /^items\/.+\.png$/, LIST_OF_PICTURES = "items/seen.json";

export function rowOf(path: string): Row {
  if (path.startsWith("loaded/") && !NOT_KEPT.test(path)) return "from files";
  if (DATABASE.test(path)) return "databases";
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
  /** Not even LeafPeek's own small files fit: then nothing is saved. */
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
    const has = now.get(path), had = kept.get(path), row = rowOf(path), folder = folderOf(path);
    const together = row === "from files" || row === "databases"; // so a database that got another name does not count as a new one, whose old one goes
    const name = `${row} ${together ? folder : path}`;
    const whole = wholes.get(name) ?? { row, plugin: folder && folder.slice(folder.indexOf("/") + 1), paths: [], now: NOTHING, kept: NOTHING };
    whole.paths.push(path);
    if (has !== undefined) whole.now = plus(whole.now, { bytes: has, files: 1 });
    if (had !== undefined) whole.kept = plus(whole.kept, { bytes: had, files: 1 });
    wholes.set(name, whole);
  }
  const all = [...wholes.values()], growing = new Set(all.filter((one) => !within(one.now, one.kept))), strangers = (one: Whole) => one.row === "from files";
  const already = (one: Whole) => (growing.has(one) ? one.kept : one.now), add = (ones: Whole[]) => ones.map(already).reduce(plus, NOTHING);
  let own = add(all.filter((one) => !strangers(one))), theirs = add(all.filter(strangers));
  const fits = (row: Row): boolean => {
    const both = plus(own, theirs);
    return within(both, ALL) && (row === "from files" ? within(both, ROWS[row]) && within(theirs, FROM_FILES) : within(own, ROWS[row]));
  };

  const small = [...growing].filter(({ row }) => row === "small").map(({ now, kept }) => less(now, kept)).reduce(plus, NOTHING);
  own = plus(own, small);
  const full = !within(small, NOTHING) && !fits("small"), held = new Map<string, number | null>(), heldBack: HeldBack[] = [];
  const hold = (path: string) => held.set(path, kept.get(path) ?? null);
  for (const row of ["pictures", "databases", "from files"] as const) {
    for (const one of [...growing].filter((one) => one.row === row).sort((one, other) => (one.paths[0]! < other.paths[0]! ? -1 : 1))) {
      const more = less(one.now, one.kept), before = [own, theirs] as const;
      if (strangers(one)) theirs = plus(theirs, more);
      else own = plus(own, more);
      if (fits(row)) continue;
      [own, theirs] = before;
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
