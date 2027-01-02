// A plugin's databases under `leafpeek run`, in the plugin's folder beside its small files (files-on-disk.ts). What LeafPeek's reader looks at in a browser is looked at here too, as far as the kit itself can go wrong
// (rust/web/src/shut_in/own_files/database.rs).
//
// **The file is never changed where it lies.** A copy of it gets the changed parts, is flushed to the disk, and then takes its name. So whoever looks finds the old file or the new one, whenever the program ends.
//
// **Which version lies there** is known by the file's size and the time of its last change. Where the time alone is another one, as after a backup or a virus scanner, the bytes are compared. Another program's change shows by that, and then
// nothing is written over. While another SQLite is in the middle of a change, which its journal beside the file tells, nothing is decided: it is waited for, as for a file that somebody holds.
import { ROOM } from "../../library/src/reader/plugins/allowed.js";
import type { DatabasePlace, Lies, Piece, PieceCame, Stands } from "./database-place.js";
import { JOURNALS } from "./database-opening.js";
import { PART } from "./database-program.js";
import { type About, type After, type Disk, FULL, codeOf, folderOnDisk, inTheWay } from "./files-on-disk.js";
import { sentenceOn } from "./files.js";

const MOST_FILES = 200;
/** Milliseconds from one write to the next one that goes by itself: each writes the whole file. And so many times as long as the last one took, so that a slow disk is not kept busy. */
const [BETWEEN, TIMES_AS_LONG] = [5000, 10];
/** Milliseconds from a change to its write, when there was none for a while. */
const SOON = 1000;

/** How often a file is made anew because the old one got another time meanwhile. */
const TRIES = 3;
/** Why nothing was written, in the plugin's log. */
const [IN_USE, FULL_DISK] = ["another program has begun to change this file", "the disk is full"];

/** A file as it was seen last, or as it was made. `sums`: a checksum for each of its parts, one behind the other, or null where they are not known. */
interface Seen { size: number; changed: number; version: number; sums: Uint8Array | null }

/** The parts of these pieces, each with its number in the file. */
function* partsOf(pieces: readonly Uint8Array[]): Generator<[part: number, bytes: Uint8Array]> {
  for (const piece of pieces) {
    const number = (place: number): number => new DataView(piece.buffer, piece.byteOffset).getUint32(place * 4, true), many = number(0), first = 4 + many * 4;
    for (let part = 0; part < many; part += 1) yield [number(part + 1), piece.subarray(first + part * PART, first + (part + 1) * PART)];
  }
}

export interface OfDisk {
  disk: Disk;
  folder: string;
  after: After;
  /** A clock in milliseconds that never goes back. */
  now(): number;
  /** A checksum, always of the same length. */
  sum(bytes: Uint8Array): Uint8Array;
  /** SQLite's. */
  program: DatabasePlace["program"];
  /** Bytes that the folder may come to by a database, for a plugin that comes with LeafPeek. Null for any other, whose databases count among its small files (rust/host/src/plugins/room.rs). */
  room: number | null;
}

export function databasesOnDisk({ disk, folder, after, now, sum, program, room }: OfDisk): DatabasePlace {
  const { fs } = disk, { at, aboutOf, look, patiently, beside, flush } = folderOnDisk(disk, folder, after);
  const { O_RDONLY, O_RDWR, O_CREAT, O_EXCL, O_NOFOLLOW = 0, O_NONBLOCK = 0, COPYFILE_EXCL, COPYFILE_FICLONE } = fs.constants;
  const seen = new Map<string, Seen>(), taken = new Map<string, NonNullable<Stands["taken"]>>();
  /** The file of the last hand-over, from the moment before it gets its name. If that ends with an error, it is known by this whether it has it all the same. */
  let made: (Seen & { name: string; number: number }) | null = null;
  let last = 0, gathers: { first: Piece; pieces: Uint8Array[]; came: number } | null = null;
  let wrote: { at: number; took: number } | null = null;

  const isSame = (about: About, one: Pick<Seen, "size" | "changed">): boolean => about.size === one.size && about.mtimeMs === one.changed;

  /** The checksums of a file after these parts were put in. A file whose last part is a short one, as only an old SQLite elsewhere makes it, has none. */
  function sumsOf(size: number, old: Uint8Array | null, parts: Iterable<[number, Uint8Array]>): Uint8Array | null {
    if (!old || size % PART !== 0) return null;
    const long = sum(new Uint8Array()).length, sums = new Uint8Array((size / PART) * long);
    sums.set(old.subarray(0, sums.length));
    for (const [part, bytes] of parts) sums.set(sum(bytes), part * long);
    return sums;
  }
  function* allOf(file: Uint8Array): Generator<[number, Uint8Array]> {
    for (let part = 0; part * PART < file.length; part += 1) yield [part, file.subarray(part * PART, (part + 1) * PART)];
  }
  const sumsOfAll = (file: Uint8Array): Uint8Array | null => sumsOf(file.length, new Uint8Array(), allOf(file));

  /** All of a file, as it was at one moment. */
  function whole(name: string): { about: About; bytes: Uint8Array } {
    const file = fs.openSync(at(name), O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    try {
      const about = fs.fstatSync(file);
      if (!about.isFile()) throw inTheWay(about);
      const bytes = fs.readFileSync(file);
      if (!isSame(fs.fstatSync(file), { size: bytes.length, changed: about.mtimeMs })) throw new Error("another program is writing this file");
      return { about, bytes };
    } finally {
      fs.closeSync(file);
    }
  }

  /** Whether the file still has the bytes that it had, though its time is another one. */
  function hasSameBytes(name: string, now: About, { size, sums }: Seen): boolean {
    if (!sums || now.size !== size) return false;
    const { about, bytes } = whole(name);
    if (!isSame(about, { size, changed: now.mtimeMs })) throw new Error("another program is writing this file");
    return sumsOfAll(bytes)!.every((one, place) => one === sums[place]);
  }

  /** An error, which `patiently` waits for, while another SQLite is in the middle of a change. What the file holds then may be taken back, and what is written over it would be lost or spoil it. */
  function looksForJournals(name: string): void {
    if (JOURNALS.some((ending) => (aboutOf(at(name + ending))?.size ?? 0) > 0)) throw Object.assign(new Error(IN_USE), { code: "EBUSY" });
  }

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
    looksForJournals(name);
    if (before && hasSameBytes(name, about, before)) {
      before.changed = about.mtimeMs; // so they are compared once
      return before.version;
    }
    seen.set(name, { size: about.size, changed: about.mtimeMs, version: (last += 1), sums: null });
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
    const { mayBecome } = await lies(name), version = await patiently(() => versionOf(name, aboutOf(at(name)))), its = taken.get(name);
    return { version, mayBecome, ...(its && { taken: its }) };
  }

  /** Puts these parts into the file, each at its place. */
  function putIn(file: number, { size }: Piece, pieces: readonly Uint8Array[]): void {
    fs.ftruncateSync(file, size);
    for (const [part, bytes] of partsOf(pieces)) {
      for (let done = 0; done < bytes.length;) {
        const more = fs.writeSync(file, bytes, done, bytes.length - done, part * PART + done);
        if (more <= 0) throw Object.assign(new Error("the disk takes no more bytes, and does not say why"), { code: "EIO" });
        done += more;
      }
    }
  }

  /** Writes the new file beside the old one, and gives it its name. */
  async function writes(piece: Piece, pieces: readonly Uint8Array[]): Promise<PieceCame> {
    const { name, number, version } = piece;
    for (let tried = 1; tried <= TRIES; tried += 1) {
      const became = await beside(name, async (unfinished) => {
        await patiently(() => looksForJournals(name));
        const before = seen.get(name), from = before?.changed;
        // Where the disk can, such a copy takes no time and no room, and only what is then changed in it is written
        if (version !== null) await patiently(() => fs.copyFileSync(at(name), unfinished, COPYFILE_EXCL | COPYFILE_FICLONE));
        const file = fs.openSync(unfinished, O_RDWR | O_NOFOLLOW | (version === null ? O_CREAT | O_EXCL : 0));
        try {
          putIn(file, piece, pieces);
          fs.fsyncSync(file);
        } finally {
          fs.closeSync(file);
        }
        const about = aboutOf(unfinished); // once it is closed: Windows may set the time only then
        if (!about) return "gone";
        made = { name, number, version: (last += 1), size: about.size, changed: about.mtimeMs, sums: sumsOf(piece.size, version === null ? new Uint8Array() : (before?.sums ?? null), partsOf(pieces)) };
        // The old one is looked at before each try, since somebody can have changed it while the new one was written, or while it was waited for
        return patiently(() => {
          looksForJournals(name);
          if (versionOf(name, aboutOf(at(name))) !== version) return "another version";
          // Somebody wrote in it and it has its old bytes again. The copy can be of the time between
          if (version !== null && seen.get(name)?.changed !== from) return "moved";
          fs.renameSync(unfinished, at(name));
          flush();
          return "done";
        });
      });
      if (became === "another version") return { refused: became };
      if (became === "gone") return { refused: "failed" };
      if (became === "moved") continue;
      const { version: is, mayBecome } = await stands(name);
      return { ...(is !== null && { version: is }), mayBecome };
    }
    return { refused: IN_USE };
  }

  return {
    program, after, stands,
    every: () => (wrote ? Math.max(SOON, wrote.at + Math.max(BETWEEN, TIMES_AS_LONG * wrote.took) - now()) : SOON),
    async read(name): Promise<Lies> {
      const { about, mayBecome } = await lies(name);
      if (!about) return { bytes: null, version: null, mayBecome };
      return patiently(() => {
        const { about, bytes } = whole(name), version = versionOf(name, about);
        seen.get(name)!.sums ??= sumsOfAll(bytes);
        return { bytes, version, mayBecome: Math.max(mayBecome, bytes.length) };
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
        if (error instanceof Error && error.message === IN_USE) return { refused: IN_USE };
        const code = codeOf(error);
        // A full disk is not the limit that "no room" speaks of, at which no other change is taken. Here each change stays in the open database, and all of them are tried again
        return { refused: FULL.includes(code) ? FULL_DISK : code ? `the disk refuses it: ${code}` : "failed" }; // Node's own words have the whole path in them. Whether the file has its name already, the kit asks next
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
