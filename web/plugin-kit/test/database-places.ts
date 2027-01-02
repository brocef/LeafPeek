// Where the tests of a plugin's database put the other end: in memory, as in a developer's tests, in a folder of the disk, as with Node, and in LeafPeek's own reader (`leafpeek-dev kit-reader`), which is asked as a page asks it.
import { spawn, spawnSync } from "node:child_process";
import { hash } from "node:crypto";
import * as fs from "node:fs";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import * as path from "node:path";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { notForTests } from "../../../tools/build-store.mjs";
import { type OfDatabases, DatabasesOfPlugin } from "../src/database.js";
import type { DatabasePlace, Piece, PieceCame } from "../src/database-place.js";
import { databasesInMemory } from "../src/databases-in-memory.js";
import { databasesOnDisk } from "../src/databases-on-disk.js";
import { inMemory } from "../src/files-in-memory.js";
import { type Disk, onDisk } from "../src/files-on-disk.js";
import { type FilesInTurn, type Folder, filesIn } from "../src/files.js";

const TREE = fileURLToPath(new URL("../../..", import.meta.url)), STORE = join(TREE, "web", "plugin-kit", "built", "plugin-store.wasm");
/** Why there is no program for the tests, where that is so. */
export const NO_STORE: string | null = notForTests();
/** SQLite's program, or null where this computer has not built it, or has only an older one. */
export const store: Uint8Array | null = NO_STORE === null ? readFileSync(STORE) : null;
if (NO_STORE !== null) writeSync(2, `\nThe tests of a plugin's database are LEFT OUT. ${NO_STORE}\n\n`); // Vitest shows no reason for what it skips

/** The end at which the files lie. */
export interface End {
  folder: Folder;
  place: Omit<DatabasePlace, "program" | "after">;
  /** What somebody else does. */
  write(name: string, bytes: Uint8Array): Promise<void>;
  remove(name: string): Promise<void>;
  look(name: string): Promise<Uint8Array | null>;
  /** The plugin begins anew, and its files stay. */
  nextRun(): Promise<void>;
}

const never = (): never => { throw new Error("this end does not do it"); };

export function inTheMemory(room?: number): End {
  const files = new Map<string, Uint8Array>();
  const made = () => databasesInMemory(files, { program: never, after: never, room });
  const end: End = {
    folder: inMemory(files, new Set(), room),
    place: made(),
    write: async (name, bytes) => void files.set(name, new Uint8Array(bytes)),
    remove: async (name) => void files.delete(name),
    look: async (name) => files.get(name)?.slice() ?? null,
    nextRun: async () => void (end.place = made()),
  };
  return end;
}

/** How the kit tells this run's unfinished files from those of another one. Besides this run only the program with the number 2 goes on. */
export const RUN = { number: 1, name: "ours", isThere: (number: number): boolean => number <= 2 };

/** A folder of the disk, as with Node.
 * @param its what stands in the place of Node's own functions for files, whether it is Windows, a clock for the pace, and the room that a plugin of LeafPeek's own has for its databases */
export function onTheDisk(its: { fs?: object; windows?: boolean; now?: () => number; room?: number } = {}): End & { at: string; stop(): void } {
  const around = mkdtempSync(join(tmpdir(), "leafpeek-kit-databases-")), at = join(around, "its own");
  const disk = { fs: { ...fs, ...its.fs }, path, windows: its.windows ?? process.platform === "win32", run: RUN } as unknown as Disk, room = its.room ?? null;
  // A file that somebody holds is waited for, and here that is over at once
  const after = (does: () => void): void => does();
  const made = () => ({ folder: onDisk(disk, at, after, room !== null), place: databasesOnDisk({ disk, folder: at, after, now: its.now ?? (() => 0), sum: (bytes) => hash("sha256", bytes, "buffer"), program: never, room }) });
  const end = {
    at, ...made(),
    write: async (name: string, bytes: Uint8Array) => { fs.mkdirSync(at, { recursive: true }); fs.writeFileSync(join(at, name), bytes); },
    remove: async (name: string) => rmSync(join(at, name), { force: true }),
    look: async (name: string) => (existsSync(join(at, name)) ? new Uint8Array(readFileSync(join(at, name))) : null),
    nextRun: async () => void Object.assign(end, made()),
    stop: () => rmSync(around, { recursive: true, force: true, maxRetries: 10 }),
  };
  return end;
}

const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo"), CARGO = existsSync(own) ? own : "cargo";
const IN_RUST = { cwd: join(TREE, "rust"), env: { ...process.env, CARGO_NET_OFFLINE: "true" } }; // no test asks the internet
export const hasCargo = spawnSync(CARGO, ["--version"], { ...IN_RUST, stdio: "ignore" }).status === 0;
export const NO_CARGO = "there is no cargo on this computer, which builds LeafPeek's reader";
/** Builds the program, which can take minutes the first time, and tells where it lies. */
export function buildReader(): string {
  const done = spawnSync(CARGO, ["build", "--profile", "books", "-p", "leafpeek-dev", "--message-format", "json-render-diagnostics"], { ...IN_RUST, encoding: "utf8", maxBuffer: Infinity });
  if (done.status !== 0) throw new Error(done.stderr);
  const program = done.stdout.split("\n").filter((line) => line !== "").map((line) => JSON.parse(line)).find(({ target, executable }) => target?.name === "leafpeek-dev" && executable)?.executable;
  if (!program) throw new Error("cargo does not say where it put leafpeek-dev");
  return program;
}

/** LeafPeek's reader, as one program for many tests. `anew` empties it.
 * @param program what `buildReader` built. It is started itself and not by `cargo run`, which would wait for any build that goes on beside the tests */
export function inTheReader(program: string): End & { touch(name: string): Promise<void>; anew(): Promise<void>; stop(): void } {
  const child = spawn(program, ["kit-reader"], { ...IN_RUST, stdio: ["pipe", "pipe", "inherit"] });
  const waits: { comes: (answer: { told: any; bytes: Uint8Array }) => void; fails: (error: Error) => void }[] = [];
  let came: Buffer[] = [], size = 0, over: Error | null = null;
  child.stdout.on("data", (bytes: Buffer) => {
    came.push(bytes);
    size += bytes.length;
    for (;;) {
      if (size < 8) return;
      if (came[0]!.length < 8) came = [Buffer.concat(came)];
      const text = came[0]!.readUInt32LE(0), whole = 8 + text + came[0]!.readUInt32LE(4);
      if (size < whole) return;
      const all = Buffer.concat(came);
      came = [all.subarray(whole)];
      size -= whole;
      waits.shift()!.comes({ told: JSON.parse(all.toString("utf8", 8, 8 + text)), bytes: new Uint8Array(all.subarray(8 + text, whole)) });
    }
  });
  child.on("close", (code, signal) => { over = new Error(`the reader has ended, with ${signal ?? code}`); for (const { fails } of waits.splice(0)) fails(over); });
  child.stdin.on("error", () => undefined); // `close` tells it
  function ask(what: object, bytes: Uint8Array = new Uint8Array()): Promise<{ told: any; bytes: Uint8Array }> {
    if (over) return Promise.reject(over);
    const text = Buffer.from(JSON.stringify(what)), sizes = Buffer.alloc(8);
    sizes.writeUInt32LE(text.length, 0);
    sizes.writeUInt32LE(bytes.length, 4);
    child.stdin.write(Buffer.concat([sizes, text, bytes]));
    return new Promise((comes, fails) => waits.push({ comes, fails }));
  }
  const database = async (does: string, more: object, bytes?: Uint8Array) => {
    const { told, bytes: read } = await ask({ type: "file", does, ...more }, bytes), { refused, version = null, may_become: mayBecome, there, taken } = told;
    return { refused, version, mayBecome, there, taken, read };
  };
  return {
    async folder(wanted) {
      const bytes = "bytes" in wanted ? wanted.bytes : undefined, { told, bytes: read } = await ask({ type: "file", ...wanted, bytes: bytes?.length }, bytes);
      return { refused: told.refused, files: told.files, bytes: told.there ? read : null };
    },
    place: {
      async read(name) {
        const { refused, there, read, version, mayBecome } = await database("read", { name });
        if (refused) throw new Error(refused);
        return { bytes: there ? read : null, version, mayBecome };
      },
      async change({ bytes, ...piece }) {
        const { refused, version, mayBecome } = await database("change", { ...piece, bytes: bytes.length }, bytes);
        return { ...(refused && { refused }), ...(version !== null && { version }), ...(mayBecome !== undefined && { mayBecome }) };
      },
      async stands(name, wants) {
        const { refused, version, mayBecome, taken } = await database("stands", { name, wants });
        if (refused) throw new Error(refused);
        return { version, mayBecome, ...(taken && { taken }) };
      },
      gaveUp: async (name) => void (await database("gave_up", { name })),
      startAnew: async (name) => (await ask({ type: "file", does: "start_anew", name })).told.will,
    },
    write: async (name, bytes) => void (await ask({ test: "write", name }, bytes)),
    remove: async (name) => void (await ask({ test: "remove", name })),
    look: async (name) => { const { told, bytes } = await ask({ test: "look", name }); return told.there ? bytes : null; },
    nextRun: async () => void (await ask({ test: "run" })),
    touch: async (name) => void (await ask({ test: "touch", name })),
    anew: async () => void (await ask({ test: "anew" })),
    stop: () => void child.stdin.end(), // it ends with its input
  };
}

export interface Kit {
  databases: DatabasesOfPlugin;
  files: FilesInTurn;
  log: string[];
  /** Calls everything that waits for a time, as if it were over. */
  timeIsOver(): void;
  /** In milliseconds, what waits. */
  waits(): number[];
}

/** The kit as it runs in a plugin. `change`: what becomes of each piece in place of handing it over, which `hands` does. */
export function kitAt(end: End, { now = () => 1_800_000_000_000, change, stands, every, ...more }: {
  now?: () => number; change?: (piece: Piece, hands: () => Promise<PieceCame>) => Promise<PieceCame>; stands?: DatabasePlace["stands"]; every?: DatabasePlace["every"];
} & Partial<OfDatabases> = {}): Kit {
  let later: { does: () => void; milliseconds: number }[] = [];
  const log: string[] = [];
  const place: DatabasePlace = {
    program: async () => store!,
    after: (does, milliseconds) => void later.push({ does, milliseconds }),
    ...(every && { every }),
    read: (name) => end.place.read(name),
    change: (piece) => (change ? change(piece, () => end.place.change(piece)) : end.place.change(piece)),
    stands: (name, wants) => (stands ?? end.place.stands)(name, wants),
    gaveUp: (name) => end.place.gaveUp(name),
    startAnew: (name) => end.place.startAnew(name),
  };
  let databases: DatabasesOfPlugin | undefined;
  const files = filesIn(end.folder, (name) => databases!.isOpen(name));
  databases = new DatabasesOfPlugin({ place, files, now, log: (line) => log.push(line), ...more });
  return {
    databases, files, log,
    timeIsOver() { const due = later; later = []; for (const { does } of due) does(); },
    waits: () => later.map(({ milliseconds }) => milliseconds),
  };
}
