// `leafpeek.files`: the few small files that a plugin keeps. What is the same wherever it runs stands here: the names, the limits, one thing at a time, and the sentences for what is refused. Where the files lie is each place's own:
// in a web page LeafPeek has them (shut-in/files.ts), in Node a folder of the disk (files-on-disk.ts), and in a test the memory (files-in-memory.ts). tests/plugin-files.json holds these rules and those of LeafPeek's core
// (rust/web/src/shut_in/own_files.rs) to the same cases.
import { ROOM } from "../../library/src/reader/plugins/allowed.js";
import { OF_WINDOWS } from "./manifest.js";
import type { FileError, FileReason, FileRecord, PluginFiles } from "./own-files.js";

/** What a plugin wants of its files, looked at. */
export type Wanted =
  | { does: "list" }
  | { does: "read" | "remove"; name: string }
  | { does: "move"; name: string; to: string }
  | { does: "write" | "append"; name: string; bytes: Uint8Array<ArrayBuffer> };

/** Why nothing came of it. LeafPeek's core has the same words, but for "open" and "at the end", which the kit says by itself. */
const WHY = {
  "no name": 'a file\'s name is one word with an ending, such as "list.json": it has the letters a to z, digits, _ and -, begins with a letter or a digit, and has at most 100 letters. It has no capital letters, since Windows and a Mac take "List.json" and "list.json" for one file, and no folder',
  "name of Windows": "Windows keeps this name for itself, also with an ending, as con, nul and com1",
  "a database": 'a name that ends in ".sqlite3" is kept for databases, also with "-journal", "-wal" or "-shm" behind it. Nothing is written into such a file here, and no file gets or loses this ending when it is moved. Nothing has changed',
  "too large": "a file has at most 1,000,000 bytes, and this one would have more. The old one is still there",
  "no room": "there is no room for it: a plugin's files have at most 5,000,000 bytes together, and all that LeafPeek keeps in a browser has a limit too. Remove what is no longer needed. Nothing has changed",
  "too many": "a plugin has at most 200 files, and there is no room for another. Remove what is no longer needed",
  "not there": "there is no file of this name",
  "there already": "there is a file of the new name already, and it stays as it is",
  "open": "the plugin has this database open. Wait for its close() first. Nothing has changed",
  "other capitals": "there is a file already whose name differs from this one only in capital letters, which Windows and a Mac take for the same. Nothing has changed",
  "at the end": "it was given up: LeafPeek ends, and the plugin has saved as much as LeafPeek takes in 10 seconds. Nothing has changed",
  "failed": "LeafPeek could not do it. Nothing has changed",
} as const satisfies Record<Exclude<FileReason, "no text">, string>;
export type Refused = keyof typeof WHY;

export const sentenceOn = (why: Refused): string => WHY[why];

/** An error for the plugin: the sentence for its author, and the reason for the plugin itself. */
export const fileError = (sentence: string, reason: FileReason): FileError => Object.assign(new Error(sentence), { reason });

export interface Came {
  refused?: Refused;
  /** Of a file that was read; null when there is none. */
  bytes?: Uint8Array | null;
  files?: readonly FileRecord[];
}

/** Where the files lie. It is asked for one thing at a time. */
export type Folder = (wanted: Wanted) => Promise<Came>;

/** Bytes of one file, and files of one plugin. */
const LARGEST = 1_000_000, MOST = 200;
const LONGEST_NAME = 100;

/** Why this can be no name of a file, or null. */
export function wrongName(name: unknown): Refused | null {
  if (typeof name !== "string" || name.length > LONGEST_NAME || !/^[a-z0-9][a-z0-9_-]*(\.[a-z0-9_-]+)+$/.test(name)) return "no name";
  return OF_WINDOWS.test(name.slice(0, name.indexOf("."))) ? "name of Windows" : null;
}

/** By this ending LeafPeek knows which room a file counts in. */
const isDatabase = (name: string): boolean => name.endsWith(".sqlite3");
/** Also the names of what SQLite lays beside a database. They count in the same room, so no small file may have one. */
export const isKeptForDatabases = (name: string): boolean => /\.sqlite3(-journal|-wal|-shm)?$/.test(name);

/** Why nothing may come of this beside the files that are there, or null. What only becomes smaller always has room. `room`: bytes that all of them may have together. */
export function refusal(wanted: Wanted, there: readonly FileRecord[], room = ROOM): Refused | null {
  if (wanted.does === "list") return null;
  const wrong = wrongName(wanted.name) ?? (wanted.does === "move" ? wrongName(wanted.to) : null);
  if (wrong) return wrong;
  // A database may get another one's name. Nothing else gets a name that is kept for them, and a database keeps its ending
  if (wanted.does === "move" && (isDatabase(wanted.name) !== isKeptForDatabases(wanted.to) || isDatabase(wanted.name) !== isDatabase(wanted.to))) return "a database";
  if ("bytes" in wanted && isKeptForDatabases(wanted.name)) return "a database";
  const old = there.find(({ name }) => name === wanted.name);
  if (wanted.does === "move") return !old ? "not there" : there.some(({ name }) => name === wanted.to) ? "there already" : null;
  if (wanted.does !== "write" && wanted.does !== "append") return null;
  const before = old?.size ?? 0, size = (wanted.does === "append" ? before : 0) + wanted.bytes.length;
  if (size > LARGEST) return "too large";
  if (size > before && there.reduce((sum, one) => sum + one.size, size - before) > room) return "no room";
  return !old && there.length >= MOST ? "too many" : null;
}

/** These two are the browser's and Node's, and are taken before a plugin's names go. */
const { TextEncoder, TextDecoder } = globalThis as unknown as {
  TextEncoder: new () => { encode(text: string): Uint8Array<ArrayBuffer> };
  TextDecoder: new (label: string, how: { fatal: boolean; ignoreBOM: boolean }) => { decode(bytes: Uint8Array): string };
};
const encoded = new TextEncoder();
/** Gives back just what was written, also a mark at the beginning. */
const decoded = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });

export interface FilesInTurn {
  files: PluginFiles;
  /** Does this once all that was called before is done, and lets nothing else begin meanwhile. */
  inTurn<Result>(does: () => Promise<Result>): Promise<Result>;
  /** Is kept once all that was called is done, also what is called meanwhile. */
  done(): Promise<void>;
}

/** @param folder where they lie; without one every function is an error
 * @param isOpen whether the plugin has this database open, whose file nobody may move or remove then */
export function filesIn(folder: Folder | undefined, isOpen: (name: string) => boolean = () => false): FilesInTurn {
  let last: Promise<unknown> = Promise.resolve();

  function inTurn<Result>(does: () => Promise<Result>): Promise<Result> {
    const before = last, comes = (async () => { await before; return does(); })();
    last = comes.then(() => undefined, () => undefined); // and not what it gave, which can be a whole database: that would stay until the next call
    return comes;
  }

  async function asks(from: keyof PluginFiles, wanted: Wanted): Promise<Came> {
    // A newer LeafPeek can have a word that this kit does not know
    const fails = (why: Refused): FileError => (Object.hasOwn(WHY, why) ? fileError(`leafpeek.files.${from}: ${WHY[why]}`, why) : fails("failed"));
    // What is wrong whatever lies there is told without asking
    const wrong = refusal(wanted, []);
    if (wrong && wrong !== "not there") throw fails(wrong);
    if ((wanted.does === "remove" && isOpen(wanted.name)) || (wanted.does === "move" && (isOpen(wanted.name) || isOpen(wanted.to)))) throw fails("open");
    if (!folder) throw fileError(`leafpeek.files.${from}: the plugin has no place for files here`, "failed");
    const came = await inTurn(() => folder(wanted)).catch((error: unknown) => { throw error instanceof Error && "reason" in error ? error : fileError(error instanceof Error ? error.message : String(error), "failed"); });
    if (came.refused) throw fails(came.refused);
    return came;
  }

  /** A copy of what a plugin gives: it may change its own before the turn of this comes. */
  function bytesOf(from: string, content: unknown): Uint8Array<ArrayBuffer> {
    if (typeof content === "string") return encoded.encode(content);
    if (content instanceof Uint8Array) return new Uint8Array(content);
    throw new TypeError(`leafpeek.files.${from} takes a text, such as one of JSON.stringify, or a Uint8Array`);
  }

  const read = async (from: "read" | "readBytes", name: string): Promise<Uint8Array | null> => (await asks(from, { does: "read", name })).bytes ?? null;
  return {
    files: {
      async read(name) {
        const bytes = await read("read", name);
        if (bytes === null) return null;
        try {
          return decoded.decode(bytes);
        } catch {
          throw fileError("leafpeek.files.read: the file is no text. leafpeek.files.readBytes gives its bytes, and leafpeek.files.move can put it aside", "no text");
        }
      },
      readBytes: (name) => read("readBytes", name),
      async write(name, content) { await asks("write", { does: "write", name, bytes: bytesOf("write", content) }); },
      async append(name, content) { await asks("append", { does: "append", name, bytes: bytesOf("append", content) }); },
      async move(name, to) { await asks("move", { does: "move", name, to }); },
      async remove(name) { await asks("remove", { does: "remove", name }); },
      list: async () => (await asks("list", { does: "list" })).files ?? [],
    },
    inTurn,
    async done() {
      let seen: Promise<unknown> | undefined;
      while (seen !== last) {
        await (seen = last);
        // What a plugin calls after this one, as after an `await` of its own, comes some promises later
        for (let step = 0; step < 20; step += 1) await null;
      }
    },
  };
}
