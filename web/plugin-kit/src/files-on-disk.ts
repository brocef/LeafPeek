// A plugin's files under `leafpeek run`, where the kit writes into the plugin's folder by itself: messages there are lines of text, and LeafPeek takes no files through them.
import { type Folder, fileError, refusal, wrongName } from "./files.js";
import type { FileRecord } from "./own-files.js";

interface About { isFile(): boolean; isDirectory(): boolean; size: number }
/** What is used of Node's `fs` and `path`. */
export interface Disk {
  fs: {
    lstatSync(path: string): About;
    mkdirSync(path: string, how: { recursive: true }): void;
    readdirSync(path: string): string[];
    readFileSync(path: string): Uint8Array;
    renameSync(from: string, to: string): void;
    rmSync(path: string, how: { force: true }): void;
    writeFileSync(path: string, bytes: Uint8Array, how: { flag: "wx"; flush: true }): void;
  };
  path: { join(...parts: string[]): string };
}

/** What stands behind a file's name while it is written. No file of a plugin's can be called so. A "~" alone would be the copy that some editors leave beside a file. */
const NEW = "~new";
/** On Windows a virus scanner or an editor can hold a file for a moment. Nobody tells when it lets go, so it is tried again, in milliseconds. */
const [TRIES, PAUSE] = [40, 50];
const codeOf = (error: unknown): string => String((error as { code?: unknown } | null)?.code ?? "");
const HELD = ["EPERM", "EACCES", "EBUSY"];
/** The disk is full, or what the computer's user may have of it. */
const FULL = ["ENOSPC", "EDQUOT"];
const inTheWay = (): Error => Object.assign(new Error("a folder has this name"), { code: "EISDIR" });

/** @param after calls it so many milliseconds later */
export function onDisk({ fs, path }: Disk, folder: string, after: (does: () => void, milliseconds: number) => void): Folder {
  const at = (name: string): string => path.join(folder, name);

  /** Those that have a name that a plugin can give. A person can have put others there. */
  function list(): FileRecord[] {
    let names: string[];
    try {
      names = fs.readdirSync(folder);
    } catch (error) {
      if (codeOf(error) === "ENOENT") return []; // the first file makes it
      throw error;
    }
    return names.filter((name) => !wrongName(name)).sort().map((name) => ({ name, about: fs.lstatSync(at(name)) })).filter(({ about }) => about.isFile()).map(({ name, about: { size } }) => ({ name, size }));
  }

  /** Whether something lies there, of a person's perhaps, that Windows and a Mac take for a file of this name. It would be written over. */
  function hasOtherCapitals(name: string): boolean {
    try {
      return fs.readdirSync(folder).some((other) => other !== name && other.toLowerCase() === name);
    } catch (error) {
      if (codeOf(error) === "ENOENT") return false;
      throw error;
    }
  }

  async function patiently(does: () => void): Promise<void> {
    for (let tried = 1; ; tried += 1) {
      try {
        return does();
      } catch (error) {
        if (tried === TRIES || !HELD.includes(codeOf(error))) throw error;
      }
      await new Promise<void>((over) => after(over, PAUSE));
    }
  }

  const isFolder = (name: string): boolean => {
    try {
      return fs.lstatSync(at(name)).isDirectory();
    } catch {
      return false; // nothing lies there
    }
  };

  /** Windows says of a folder in the way what it says of a file that somebody holds, and no waiting helps there. */
  const rename = (from: string, to: string): Promise<void> => patiently(() => {
    try {
      fs.renameSync(at(from), at(to));
    } catch (error) {
      throw isFolder(to) ? inTheWay() : error;
    }
  });

  /** What a program left that was ended in the middle of a write. */
  function clear(): void {
    try {
      for (const name of fs.readdirSync(folder)) if (name.endsWith(NEW) && !wrongName(name.slice(0, -NEW.length))) fs.rmSync(at(name), { force: true });
    } catch {
      // There is no folder yet, or somebody holds the file. It is no file of the plugin's, and the next write takes it away
    }
  }

  async function replace(name: string, bytes: Uint8Array): Promise<void> {
    fs.mkdirSync(folder, { recursive: true });
    // Whatever lies there goes, and only a file that is new is written: through a link the bytes would land in another folder
    await patiently(() => fs.rmSync(at(name + NEW), { force: true }));
    try {
      fs.writeFileSync(at(name + NEW), bytes, { flag: "wx", flush: true });
      await rename(name + NEW, name);
    } catch (error) {
      fs.rmSync(at(name + NEW), { force: true });
      throw error;
    }
  }

  clear();
  return async (wanted) => {
    try {
      // Not one that is missing: a plugin would take what it kept for gone. One with other capital letters is another name, also where the disk does not tell them apart
      if (wanted.does !== "list" && isFolder(wanted.name) && fs.readdirSync(folder).includes(wanted.name)) throw inTheWay();
      const there = list(), refused = refusal(wanted, there);
      if (refused) return { refused };
      const makes = wanted.does === "move" ? wanted.to : wanted.does === "write" || wanted.does === "append" ? wanted.name : null;
      if (makes !== null && hasOtherCapitals(makes)) return { refused: "other capitals" };
      const read = (name: string): Uint8Array | null => (there.some((one) => one.name === name) ? new Uint8Array(fs.readFileSync(at(name))) : null);
      switch (wanted.does) {
        case "list": return { files: there };
        case "read": return { bytes: read(wanted.name) };
        case "write": await replace(wanted.name, wanted.bytes); break;
        case "append": { // whole as well, since a program that is ended in the middle would leave half of it
          const old = read(wanted.name) ?? new Uint8Array(), bytes = new Uint8Array(old.length + wanted.bytes.length);
          bytes.set(old);
          bytes.set(wanted.bytes, old.length);
          await replace(wanted.name, bytes);
          break;
        }
        case "move": await rename(wanted.name, wanted.to); break;
        case "remove": if (there.some(({ name }) => name === wanted.name)) await patiently(() => fs.rmSync(at(wanted.name), { force: true }));
      }
      return {};
    } catch (error) {
      const code = codeOf(error);
      if (!code) throw error;
      throw fileError(`leafpeek.files: the disk refuses it (${code}). Nothing has changed`, FULL.includes(code) ? "no room" : "failed"); // Node's own words have the whole path in them
    }
  };
}
