// A plugin's databases in a test: they lie in memory beside its files. What LeafPeek's reader looks at is looked at here too, as far as the kit itself can go wrong (rust/web/src/shut_in/own_files/database.rs).
import { ROOM } from "../../library/src/reader/plugins/allowed.js";
import type { DatabasePlace, Piece, Stands } from "./database-place.js";
import { PART } from "./database-program.js";

const MOST_FILES = 200;

/** The file with these parts in it. `pieces`: as they are handed over. */
export function putIn(old: Uint8Array, size: number, pieces: readonly Uint8Array[]): Uint8Array {
  const file = new Uint8Array(size);
  file.set(old.subarray(0, size));
  for (const piece of pieces) {
    const number = (at: number): number => new DataView(piece.buffer, piece.byteOffset).getUint32(at * 4, true), many = number(0), bytes = piece.subarray(4 + many * 4);
    for (let at = 0; at < many; at += 1) file.set(bytes.subarray(at * PART, (at + 1) * PART), number(at + 1) * PART);
  }
  return file;
}

/** @param files where they lie. A file that somebody changes has to become another array of bytes, by which it is known that it is another version
 * @param of `folders`: the names at which a folder lies in a file's place */
export function databasesInMemory(files: Map<string, Uint8Array>, { program, after, room = ROOM, folders = new Set() }: Pick<DatabasePlace, "program" | "after"> & { room?: number; folders?: ReadonlySet<string> }): DatabasePlace {
  const versions = new WeakMap<Uint8Array, number>(), taken = new Map<string, NonNullable<Stands["taken"]>>();
  let last = 0, gathers: { first: Piece; pieces: Uint8Array[]; came: number } | null = null;
  function versionOf(name: string): number | null {
    const file = files.get(name);
    if (file && !versions.has(file)) versions.set(file, (last += 1));
    return file ? versions.get(file)! : null;
  }
  function mayBecome(name: string): number {
    const old = files.get(name)?.length, others = [...files].reduce((sum, [other, { length }]) => (other === name ? sum : sum + length), 0);
    return old === undefined && files.size >= MOST_FILES ? 0 : Math.max(room - others, old ?? 0);
  }
  return {
    program,
    after,
    async read(name) {
      if (folders.has(name)) throw new Error("a folder lies there");
      return { bytes: files.get(name)?.slice() ?? null, version: versionOf(name), mayBecome: mayBecome(name) };
    },
    async change(piece) {
      const { name, number, version, size, parts, before, bytes } = piece, begun = gathers;
      gathers = null;
      if (before === 0) {
        if (version !== versionOf(name)) return { refused: "another version" };
        if (size > mayBecome(name)) return { refused: "no room" };
        if (number <= (taken.get(name)?.number ?? 0)) return { refused: "failed" };
      } else if (begun?.came !== before || begun.first.number !== number || begun.first.name !== name) return { refused: "failed" };
      const all = before === 0 ? { first: piece, pieces: [], came: 0 } : begun!;
      all.pieces.push(bytes);
      all.came += new DataView(bytes.buffer, bytes.byteOffset).getUint32(0, true);
      if (all.came < parts) {
        gathers = all;
        return {};
      }
      // Somebody else may have changed something since the first piece
      if (version !== versionOf(name)) return { refused: "another version" };
      if (size > mayBecome(name)) return { refused: "no room" };
      files.set(name, putIn(files.get(name) ?? new Uint8Array(), size, all.pieces));
      const now = versionOf(name)!;
      taken.set(name, { number, version: now });
      return { version: now, mayBecome: mayBecome(name) };
    },
    stands: async (name) => ({ version: versionOf(name), mayBecome: mayBecome(name), ...(taken.has(name) && { taken: taken.get(name)! }) }),
    gaveUp: async () => undefined,
    startAnew: async () => false,
  };
}
