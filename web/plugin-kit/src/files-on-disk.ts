// A plugin's files under `leafpeek run`, where the kit writes into the plugin's folder by itself: messages there are lines of text, and LeafPeek takes no files through them.
import { type Folder, fileError, isKeptForDatabases, refusal, wrongName } from "./files.js";
import type { FileRecord } from "./own-files.js";

export interface About { isFile(): boolean; isDirectory(): boolean; size: number; mtimeMs: number }
/** What is used of Node's `fs` and `path`. */
export interface Disk {
  fs: {
    closeSync(file: number): void;
    /** Windows has neither O_NOFOLLOW nor O_NONBLOCK. */
    constants: { O_RDONLY: number; O_RDWR: number; O_CREAT: number; O_EXCL: number; O_NOFOLLOW?: number; O_NONBLOCK?: number; COPYFILE_EXCL: number; COPYFILE_FICLONE: number };
    copyFileSync(from: string, to: string, how: number): void;
    fstatSync(file: number): About;
    fsyncSync(file: number): void;
    ftruncateSync(file: number, size: number): void;
    lstatSync(path: string): About;
    mkdirSync(path: string, how: { recursive: true }): void;
    readdirSync(path: string): string[];
    openSync(path: string, how: number): number;
    readFileSync(file: number): Uint8Array;
    renameSync(from: string, to: string): void;
    rmSync(path: string, how: { force: true }): void;
    writeFileSync(path: string, bytes: Uint8Array, how: { flag: "wx"; flush: true }): void;
    writeSync(file: number, bytes: Uint8Array, from: number, length: number, at: number): number;
  };
  path: { join(...parts: string[]): string };
  windows: boolean;
  /** By these two a run's unfinished files are told from those of another one. */
  run: {
    /** The number that the system gave this program. */
    number: number;
    /** Letters and digits by chance: the system gives a number again once its program has ended, and another computer that uses the same folder has the same numbers. */
    name: string;
    /** Whether a program with this number runs on this computer. */
    isThere(number: number): boolean;
  };
}

/** What stands behind a file's name while it is written. No file of a plugin's can be called so. A "~" alone would be the copy that some editors leave beside a file. */
const NEW = "~new";
/** The name of an unfinished file: the file's own, and the run that writes it. Before 2 January 2027 nothing stood behind "~new". */
const UNFINISHED = /^(.+)~new(?:-(\d+)-([0-9a-z]+)-\d+)?$/;
/** A virus scanner or an editor can hold a file for a moment, on Windows above all. Nobody tells when it lets go, so it is tried again, in milliseconds. */
const [TRIES, PAUSE] = [40, 50];
export const codeOf = (error: unknown): string => String((error as { code?: unknown } | null)?.code ?? "");
const HELD = ["EBUSY"];
/** With these Windows says the same. Elsewhere they say that the computer's user may not do it, and no waiting helps there. */
const HELD_ON_WINDOWS = [...HELD, "EPERM", "EACCES"];
/** The disk is full, or what the computer's user may have of it. */
export const FULL = ["ENOSPC", "EDQUOT"];
/** What lies in a file's place. */
export const inTheWay = (about: About): Error => (about.isDirectory() ? Object.assign(new Error("a folder has this name"), { code: "EISDIR" }) : fileError("leafpeek.files: a link or something else that is no file has this name. Nothing has changed", "failed"));

export type After = (does: () => void, milliseconds: number) => void;

/** What the plugin's small files and its databases (databases-on-disk.ts) do alike in the plugin's folder.
 * @param after calls it so many milliseconds later */
export function folderOnDisk({ fs, path, windows, run }: Disk, folder: string, after: After) {
  const at = (name: string): string => path.join(folder, name);
  const held = windows ? HELD_ON_WINDOWS : HELD;

  /** What lies there, and nothing that a link leads to. Null for nothing. */
  function aboutOf(place: string): About | null {
    try {
      return fs.lstatSync(place);
    } catch (error) {
      if (codeOf(error) === "ENOENT") return null;
      throw error;
    }
  }

  /** All names in the folder, and what lies at those that a plugin can give. A person can have put others there. */
  function look(): { names: string[]; lies: { name: string; about: About }[] } {
    let names: string[];
    try {
      names = fs.readdirSync(folder);
    } catch (error) {
      if (codeOf(error) !== "ENOENT") throw error;
      // A link to nothing, as to a disk that is not there, would else look as if the plugin had kept nothing
      if (aboutOf(folder)?.isDirectory() === false) throw fileError("leafpeek.files: the plugin's folder is a link to nothing. Nothing has changed", "failed");
      return { names: [], lies: [] }; // the first file makes it
    }
    const lies = names.filter((name) => !wrongName(name)).sort().flatMap((name) => {
      const about = aboutOf(at(name));
      return about ? [{ name, about }] : [];
    });
    return { names, lies };
  }

  async function patiently<Result>(does: () => Result): Promise<Result> {
    for (let tried = 1; ; tried += 1) {
      try {
        return does();
      } catch (error) {
        if (tried === TRIES || !held.includes(codeOf(error))) throw error;
      }
      await new Promise<void>((over) => after(over, PAUSE));
    }
  }

  let many = 0;
  /** Unfinished files of this run that could not be removed, since somebody holds them. */
  const left = new Set<string>();
  function remove(unfinished: string): void {
    try {
      fs.rmSync(unfinished, { force: true });
      left.delete(unfinished);
    } catch {
      left.add(unfinished); // it is no file of the plugin's, and is tried again with the next one
    }
  }

  /**
   * Makes a new file beside the others, and gives what `makes` gives, which also gives the file its own name. What is unfinished then goes.
   *
   * **Its name is its own,** and no other write has it. Otherwise a second LeafPeek on this folder could lay its half written file where this one is about to take its own from.
   * @param makes gets the path, where nothing may lie yet: through a link the bytes would land in another folder
   */
  async function beside<Result>(name: string, makes: (unfinished: string) => Promise<Result>): Promise<Result> {
    fs.mkdirSync(folder, { recursive: true });
    for (const one of [...left]) remove(one);
    const unfinished = at(`${name}${NEW}-${run.number}-${run.name}-${(many += 1)}`);
    try {
      return await makes(unfinished);
    } finally {
      remove(unfinished);
    }
  }

  /** What runs left that were ended in the middle of a write. What a run writes that goes on stays. */
  function clear(): void {
    let names: string[] = [];
    try {
      names = fs.readdirSync(folder);
    } catch {
      return; // there is no folder yet
    }
    for (const name of names) {
      const [, its, number, by] = UNFINISHED.exec(name) ?? [];
      if (its === undefined || wrongName(its)) continue;
      const goesOn = number !== undefined && (by === run.name || (Number(number) !== run.number && run.isThere(Number(number))));
      if (!goesOn) remove(at(name));
    }
  }

  /** Has the system write down which names the folder has, after a file got one. Without it a power cut can bring the old file back. Windows cannot be asked for it, nor can some disks, and the file has its name in any case. */
  function flush(): void {
    if (windows) return;
    try {
      const its = fs.openSync(folder, fs.constants.O_RDONLY);
      try {
        fs.fsyncSync(its);
      } finally {
        fs.closeSync(its);
      }
    } catch {
      // as said above
    }
  }

  return { at, aboutOf, look, patiently, beside, clear, flush };
}

/**
 * The plugin's small files.
 * @param apart whether the plugin's databases have a room of their own, and take nothing from that of its small files
 */
export function onDisk(disk: Disk, folder: string, after: After, apart = false): Folder {
  const { fs } = disk, { at, aboutOf, look, patiently, beside, clear, flush } = folderOnDisk(disk, folder, after);

  /** Windows says of a folder in the way what it says of a file that somebody holds, and no waiting helps there. */
  const rename = (from: string, to: string): Promise<void> => patiently(() => {
    try {
      fs.renameSync(from, at(to));
      flush();
    } catch (error) {
      const about = aboutOf(at(to));
      throw about?.isDirectory() ? inTheWay(about) : error;
    }
  });

  /**
   * The bytes of a file. Since the look a link can have been put in its place, which leads to somebody else's file: it is not followed, and nothing else but a file is read. O_NONBLOCK is for a pipe, which would keep whoever opens it waiting.
   * **Windows cannot be told so.** There a link that comes in the moment between the look and the opening is followed. Only some accounts may make one there, and who can do so in this folder can read the file without LeafPeek.
   */
  const read = (name: string): Promise<Uint8Array> => patiently(() => {
    const { O_RDONLY, O_NOFOLLOW = 0, O_NONBLOCK = 0 } = fs.constants, file = fs.openSync(at(name), O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    try {
      const about = fs.fstatSync(file);
      if (!about.isFile()) throw inTheWay(about);
      return new Uint8Array(fs.readFileSync(file));
    } finally {
      fs.closeSync(file);
    }
  });

  const replace = (name: string, bytes: Uint8Array): Promise<void> => beside(name, async (unfinished) => {
    fs.writeFileSync(unfinished, bytes, { flag: "wx", flush: true });
    await rename(unfinished, name);
  });

  clear();
  return async (wanted) => {
    try {
      const { names, lies } = await patiently(look), there = lies.filter(({ about }) => about.isFile()).map(({ name, about: { size } }) => ({ name, size }));
      // Not one that is missing: a plugin would take what it kept for gone. One with other capital letters is another name, also where the disk does not tell them apart
      const strange = lies.find(({ name, about }) => !about.isFile() && wanted.does !== "list" && (name === wanted.name || (wanted.does === "move" && name === wanted.to)));
      if (strange) throw inTheWay(strange.about);
      const refused = refusal(wanted, apart && "bytes" in wanted ? there.filter(({ name }) => !isKeptForDatabases(name)) : there);
      if (refused) return { refused };
      const makes = wanted.does === "move" ? wanted.to : wanted.does === "write" || wanted.does === "append" ? wanted.name : null;
      // Something of a person's perhaps, that Windows and a Mac take for a file of this name. It would be written over
      if (makes !== null && names.some((other) => other !== makes && other.toLowerCase() === makes)) return { refused: "other capitals" };
      const isThere = (name: string): boolean => there.some((one) => one.name === name);
      switch (wanted.does) {
        case "list": return { files: there };
        case "read": return { bytes: isThere(wanted.name) ? await read(wanted.name) : null };
        case "write": await replace(wanted.name, wanted.bytes); break;
        case "append": { // whole as well, since a program that is ended in the middle would leave half of it
          const old = isThere(wanted.name) ? await read(wanted.name) : new Uint8Array(), bytes = new Uint8Array(old.length + wanted.bytes.length);
          bytes.set(old);
          bytes.set(wanted.bytes, old.length);
          await replace(wanted.name, bytes);
          break;
        }
        case "move": await rename(at(wanted.name), wanted.to); break;
        case "remove": if (isThere(wanted.name)) await patiently(() => fs.rmSync(at(wanted.name), { force: true }));
      }
      return {};
    } catch (error) {
      const code = codeOf(error);
      if (!code) throw error;
      throw fileError(`leafpeek.files: the disk refuses it (${code}). Nothing has changed`, FULL.includes(code) ? "no room" : "failed"); // Node's own words have the whole path in them
    }
  };
}
