// A plugin's databases under `leafpeek run`, in the plugin's folder beside its small files (files-on-disk.ts). What LeafPeek's reader looks at in a browser is looked at here too, as far as the kit itself can go wrong
// (rust/web/src/shut_in/own_files/database.rs).
//
// **The file is never changed where it lies.** A copy of it gets the changed parts, is flushed to the disk, and then takes its name. So whoever looks finds the old file or the new one, whenever the program ends.
//
// **Which version lies there** is known by the file's size and the time of its last change. Another program's change shows by them, and then nothing is written over.
import { ROOM } from "../../library/src/reader/plugins/allowed.js";
import type { DatabasePlace, Lies, Piece, PieceCame, Stands } from "./database-place.js";
import { PART } from "./database-program.js";
import { type About, type After, type Disk, FULL, NEW, codeOf, folderOnDisk, inTheWay } from "./files-on-disk.js";
import { sentenceOn } from "./files.js";

const MOST_FILES = 200;
/** Milliseconds from one write to the next one that goes by itself: each writes the whole file. And so many times as long as the last one took, so that a slow disk is not kept busy. */
const [BETWEEN, TIMES_AS_LONG] = [5000, 10];
/** Milliseconds from a change to its write, when there was none for a while. */
const SOON = 1000;

/** A file as it was seen last, or as it was made. */
interface Seen { size: number; changed: number; version: number }

export interface OfDisk {
  disk: Disk;
  folder: string;
  after: After;
  /** A clock in milliseconds that never goes back. */
  now(): number;
  /** SQLite's. */
  program: DatabasePlace["program"];
  /** Bytes that the folder may come to by a database, for a plugin that comes with LeafPeek. Null for any other, whose databases count among its small files (rust/host/src/plugins/room.rs). */
  room: number | null;
}

export function databasesOnDisk({ disk, folder, after, now, program, room }: OfDisk): DatabasePlace {
  const { fs } = disk, { at, aboutOf, look, patiently } = folderOnDisk(disk, folder, after);
  const { O_RDONLY, O_RDWR, O_CREAT, O_EXCL, O_NOFOLLOW = 0, O_NONBLOCK = 0, COPYFILE_EXCL, COPYFILE_FICLONE } = fs.constants;
  const seen = new Map<string, Seen>(), taken = new Map<string, NonNullable<Stands["taken"]>>();
  /** The file of the last hand-over, from the moment before it gets its name. If that ends with an error, it is known by this whether it has it all the same. */
  let made: (Seen & { name: string; number: number }) | null = null;
  let last = 0, gathers: { first: Piece; pieces: Uint8Array[]; came: number } | null = null;
  let wrote: { at: number; took: number } | null = null;

  const isSame = (about: About, one: Pick<Seen, "size" | "changed">): boolean => about.size === one.size && about.mtimeMs === one.changed;

  /** The version of what lies there, which is a new one where it is not the one that was seen last. */
  function versionOf(name: string, about: About | undefined | null): number | null {
    if (!about) return null;
    const before = seen.get(name);
    if (before && isSame(about, before)) return before.version;
    if (made?.name === name && isSame(about, made)) {
      seen.set(name, made);
      taken.set(name, { number: made.number, version: made.version });
      return made.version;
    }
    seen.set(name, { size: about.size, changed: about.mtimeMs, version: (last += 1) });
    return last;
  }

  /** What lies at the name, and what the file may become. */
  async function lies(name: string): Promise<{ about: About | undefined; mayBecome: number }> {
    const { names, lies: all } = await patiently(look), about = all.find((one) => one.name === name)?.about;
    if (about && !about.isFile()) throw inTheWay(about);
    if (!about && names.some((other) => other.toLowerCase() === name)) throw new Error(sentenceOn("other capitals"));
    // As in a browser, as far as this folder goes: what else LeafPeek and other plugins keep is not counted here
    const files = all.filter((one) => one.about.isFile()), others = files.reduce((sum, one) => (one.name === name ? sum : sum + one.about.size), 0);
    return { about, mayBecome: !about && files.length >= MOST_FILES ? 0 : Math.max((room ?? ROOM) - others, about?.size ?? 0) };
  }

  async function stands(name: string): Promise<Stands> {
    const { about, mayBecome } = await lies(name), version = versionOf(name, about), its = taken.get(name);
    return { version, mayBecome, ...(its && { taken: its }) };
  }

  /** The parts of these pieces, each at its place in the file. */
  function putIn(file: number, { size }: Piece, pieces: readonly Uint8Array[]): void {
    fs.ftruncateSync(file, size);
    for (const piece of pieces) {
      const number = (place: number): number => new DataView(piece.buffer, piece.byteOffset).getUint32(place * 4, true), many = number(0), first = 4 + many * 4;
      for (let part = 0; part < many; part += 1) {
        const from = first + part * PART, until = Math.min(from + PART, piece.length), to = number(part + 1) * PART;
        for (let done = from; done < until;) done += fs.writeSync(file, piece, done, until - done, to + done - from);
      }
    }
  }

  /** Writes the new file beside the old one, and gives it its name. */
  async function writes(piece: Piece, pieces: readonly Uint8Array[]): Promise<PieceCame> {
    const { name, number, version } = piece, fresh = at(name + NEW);
    fs.mkdirSync(folder, { recursive: true });
    // Whatever lies there goes, and only a file that is new is written: through a link the bytes would land in another folder
    await patiently(() => fs.rmSync(fresh, { force: true }));
    try {
      // Where the disk can, such a copy takes no time and no room, and only what is then changed in it is written
      if (version !== null) await patiently(() => fs.copyFileSync(at(name), fresh, COPYFILE_EXCL | COPYFILE_FICLONE));
      const file = fs.openSync(fresh, O_RDWR | O_NOFOLLOW | (version === null ? O_CREAT | O_EXCL : 0));
      try {
        putIn(file, piece, pieces);
        fs.fsyncSync(file);
      } finally {
        fs.closeSync(file);
      }
      const about = aboutOf(fresh); // once it is closed: Windows may set the time only then
      if (!about) return { refused: "failed" };
      made = { name, number, version: (last += 1), size: about.size, changed: about.mtimeMs };
      // The old one is looked at before each try, since somebody can have changed it while the new one was written, or while it was waited for
      const isOld = await patiently(() => {
        if (versionOf(name, aboutOf(at(name))) !== version) return false;
        fs.renameSync(fresh, at(name));
        return true;
      });
      if (!isOld) return { refused: "another version" };
      const { version: is, mayBecome } = await stands(name);
      return { ...(is !== null && { version: is }), mayBecome };
    } finally {
      fs.rmSync(fresh, { force: true }); // nothing lies there once it has its name
    }
  }

  return {
    program, after, stands,
    every: () => (wrote ? Math.max(SOON, wrote.at + Math.max(BETWEEN, TIMES_AS_LONG * wrote.took) - now()) : SOON),
    async read(name): Promise<Lies> {
      const { about, mayBecome } = await lies(name);
      if (!about) return { bytes: null, version: null, mayBecome };
      return patiently(() => {
        const file = fs.openSync(at(name), O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
        try {
          const before = fs.fstatSync(file);
          if (!before.isFile()) throw inTheWay(before);
          const bytes = fs.readFileSync(file);
          if (!isSame(fs.fstatSync(file), { size: bytes.length, changed: before.mtimeMs })) throw new Error("another program is writing this file");
          return { bytes, version: versionOf(name, before), mayBecome: Math.max(mayBecome, bytes.length) };
        } finally {
          fs.closeSync(file);
        }
      });
    },
    async change(piece) {
      const { name, number, version, size, parts, before, bytes } = piece, begun = gathers;
      gathers = null;
      if (before === 0) {
        const is = await stands(name);
        if (version !== is.version) return { refused: "another version" };
        if (size > is.mayBecome) return { refused: "no room" };
        if (number <= (is.taken?.number ?? 0)) return { refused: "failed" };
      } else if (begun?.came !== before || begun.first.number !== number || begun.first.name !== name) return { refused: "failed" };
      const all = before === 0 ? { first: piece, pieces: [], came: 0 } : begun!;
      all.pieces.push(bytes);
      all.came += new DataView(bytes.buffer, bytes.byteOffset).getUint32(0, true);
      if (all.came < parts) {
        gathers = all;
        return {};
      }
      const from = now();
      try {
        return await writes(all.first, all.pieces);
      } catch (error) {
        const code = codeOf(error);
        return { refused: FULL.includes(code) ? "no room" : code ? `the disk refuses it: ${code}` : "failed" }; // Node's own words have the whole path in them. Whether the file has its name already, the kit asks next
      } finally {
        wrote = { at: now(), took: now() - from };
      }
    },
    // The kit's line in the log says it. LeafPeek takes nothing about files from a plugin in Node
    gaveUp: async () => undefined,
    // Whoever develops a plugin can start it anew
    startAnew: async () => false,
  };
}
