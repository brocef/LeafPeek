// `leafpeek.files`, the same cases in each place where a plugin runs: in a test, on a disk as under `leafpeek run`, and in a web page, where the test plays LeafPeek. rust/web/src/shut_in/tests.rs holds LeafPeek's core to the same.
import * as fs from "node:fs";
import { tmpdir } from "node:os";
import * as path from "node:path";
import { join } from "node:path";
import { setFlagsFromString } from "node:v8";
import { runInNewContext } from "node:vm";
import { afterEach, describe, expect, test, vi } from "vitest";
import { FILES_COUNT_OVER, GUARD_COUNTS_OVER, Allowed, READER_COUNTS_OVER, ROOM } from "../../library/src/reader/plugins/allowed.js";
import { type Folder, filesIn, refusal, wrongName } from "../src/files.js";
import { inMemory } from "../src/files-in-memory.js";
import { type Disk, onDisk } from "../src/files-on-disk.js";
import type { FileError, PluginFiles } from "../src/own-files.js";
import { FilesOfLeafPeek } from "../src/shut-in/files.js";
import { event, play, playInTurn, state } from "../src/testing.js";
import { RUN } from "./database-places.js";

type Came = true | string | number | null | { name: string; size: number }[];
interface Step { does: "list" | "read" | "write" | "append" | "move" | "remove"; name?: string; to?: string; size?: number; came: Came }
interface Cases { largest: number; room: number; names: Record<"taken" | "no name" | "name of Windows" | "a database", string[]>; runs: { what: string; there: Record<string, number>; folders?: string[]; steps: Step[]; left: Record<string, number> }[] }
const cases: Cases = JSON.parse(fs.readFileSync(new URL("../../../tests/plugin-files.json", import.meta.url), "utf8"));

const folders: string[] = [];
afterEach(() => { for (const folder of folders.splice(0)) fs.rmSync(folder, { recursive: true, force: true, maxRetries: 10 }); });
/** A folder that is not there yet, as a plugin's is before its first file. With files it is there. */
function onADisk(there: Record<string, Uint8Array> = {}): string {
  const folder = fs.mkdtempSync(join(tmpdir(), "leafpeek-kit-files-")), its = join(folder, "its own");
  folders.push(folder);
  if (Object.keys(there).length > 0) fs.mkdirSync(its);
  for (const [name, bytes] of Object.entries(there)) fs.writeFileSync(join(its, name), bytes);
  return its;
}
const disk = { fs, path, windows: process.platform === "win32", run: RUN } as unknown as Disk;
const never = (): never => { throw new Error("it waits"); };

/** Plays LeafPeek at the other end, which has the files, with what the guard and the reader let through. */
function page(folder: Folder, clock = { now: 0 }, after: (does: () => void, milliseconds: number) => void = never) {
  const sees = [new Allowed(GUARD_COUNTS_OVER, () => clock.now), new Allowed(READER_COUNTS_OVER, () => clock.now)], sent: unknown[] = [], log: string[] = [];
  const passes = (data: unknown): void => { for (const one of sees) expect(one.refuses(data, 0)).toBeNull(); sent.push(data); };
  const plugins: FilesOfLeafPeek = new FilesOfLeafPeek({
    now: () => clock.now, after, room: ROOM, log: (line) => log.push(line),
    send(message, bytes) {
      passes(JSON.stringify(message));
      if (bytes) passes(bytes);
      const { type: _, bytes: size, ...wanted } = message as { type: "file"; does: string; bytes?: number };
      expect(bytes?.byteLength).toBe(size);
      void folder({ ...wanted, ...(bytes && { bytes: new Uint8Array(bytes) }) } as never).then(({ refused, bytes: read, files }) => {
        for (const one of sees) one.answered();
        plugins.answered({ file: JSON.stringify({ refused, files, ...(read !== undefined && { there: read !== null }) }), ...(read && { bytes: new Uint8Array(read).buffer }) });
      });
    },
  });
  return { folder: plugins.folder, sent, log, plugins };
}

/** With these files, and with these folders in files' places. */
type Made = (there?: Record<string, Uint8Array>, folders?: string[]) => Folder;
const PLACES: [string, Made][] = [
  ["in a test", (there = {}, folders) => inMemory(new Map(Object.entries(there)), new Set(folders))],
  ["on a disk", (there, folders = []) => { const folder = onADisk(there); for (const name of folders) fs.mkdirSync(join(folder, name), { recursive: true }); return onDisk(disk, folder, never); }],
  ["in a page", (there = {}, folders) => page(inMemory(new Map(Object.entries(there)), new Set(folders))).folder],
];
/** Why it was refused, in the word that a plugin gets. */
const reasonOf = (given: Promise<unknown>): Promise<unknown> => given.then(() => "nothing was refused", (error: Error & { reason?: unknown }) => error.reason);

describe.each(PLACES)("files %s", (_, made) => {
  const x = (size: number) => new Uint8Array(size).fill(120);
  let reason: unknown;
  async function done(files: PluginFiles, { does, name = "", to = "", size = 0 }: Omit<Step, "came">): Promise<Came> {
    reason = undefined;
    try {
      if (does === "list") return [...(await files.list())];
      if (does === "read") return (await files.readBytes(name))?.length ?? null;
      await (does === "write" || does === "append" ? files[does](name, x(size)) : does === "move" ? files.move(name, to) : files.remove(name));
      return true;
    } catch (error) {
      reason = (error as FileError).reason;
      return (error as Error).message;
    }
  }
  /** What a plugin's author reads. */
  const SAYS: Record<string, string> = {
    "no name": "one word with an ending", "name of Windows": "Windows keeps this name", "too large": "at most 1,000,000 bytes", "no room": "there is no room for it", "too many": "at most 200 files", "not there": "there is no file of this name", "there already": "there is a file of the new name already",
    "failed": "Nothing has changed", "a database": 'a name that ends in "\\.sqlite3" is kept for databases',
  };

  test.each(cases.runs)("$what", async ({ there, folders, steps, left }) => {
    const { files } = filesIn(made(Object.fromEntries(Object.entries(there).map(([name, size]) => [name, x(size)])), folders));
    for (const { came, ...step } of steps) {
      const now = await done(files, step);
      if (typeof came === "string") expect(now, JSON.stringify(step)).toMatch(new RegExp(`^leafpeek\\.files${came === "failed" ? "(\\.[a-zA-Z]+)?" : `\\.${step.does}`}: .*${SAYS[came]}`)); // the disk's own refusals name no function
      else expect(now, JSON.stringify(step)).toEqual(came);
      expect(reason, JSON.stringify(step)).toBe(typeof came === "string" ? came : undefined);
    }
    expect(Object.fromEntries((await files.list()).map(({ name, size }) => [name, size]))).toEqual(left);
  });

  test("200 at most", async () => {
    const { files } = filesIn(made());
    for (let number = 0; number < 200; number += 1) await files.write(`${number}.txt`, "x");
    await expect(files.write("another.txt", "x")).rejects.toThrow(SAYS["too many"]);
    expect(await reasonOf(files.write("another.txt", "x"))).toBe("too many");
    await files.write("7.txt", "xx");
    await files.remove("8.txt");
    await files.append("another.txt", "x");
  });

  test("a text comes back just as it was written, and bytes too", async () => {
    const { files } = filesIn(made()), text = "\ufeffKerning \ud55c\n\r\n\0 \u{1f341}";
    await files.write("a.txt", text);
    expect(await files.read("a.txt")).toBe(text);
    await files.write("empty.txt", "");
    expect([await files.read("empty.txt"), await files.read("none.txt"), await files.readBytes("none.txt")]).toEqual(["", null, null]);
    await files.write("b.bin", new Uint8Array([1, 255, 0, 9]).subarray(1, 3));
    expect(await files.readBytes("b.bin")).toEqual(new Uint8Array([255, 0]));
    await expect(files.read("b.bin")).rejects.toThrow(/the file is no text\. leafpeek\.files\.readBytes gives its bytes/);
    expect(await reasonOf(files.read("b.bin"))).toBe("no text");
  });

  test("what is called without waiting is done in its order, with what was given then, and an error stops nothing after it", async () => {
    const { files, done } = filesIn(made()), bytes = new Uint8Array([49]);
    const refused = files.write("no name", "x").catch((error: Error) => error.message);
    void files.write("a.txt", bytes);
    bytes[0] = 50;
    void files.append("a.txt", bytes);
    const missing = files.move("none.txt", "b.txt").catch((error: Error) => error.message);
    void files.move("a.txt", "b.txt").then(() => files.append("b.txt", "3"));
    await done();
    expect(await files.read("b.txt")).toBe("123");
    expect([await refused, await missing]).toEqual([expect.stringContaining("one word"), "leafpeek.files.move: there is no file of this name"]);
  });
});

test("the limits are those of the cases", () => expect([ROOM, FILES_COUNT_OVER]).toEqual([cases.room, 10]));

test("the names that no file can have are the same everywhere", () => {
  for (const name of cases.names.taken) expect(wrongName(name), JSON.stringify(name)).toBeNull();
  for (const why of ["no name", "name of Windows"] as const) for (const name of cases.names[why]) expect(wrongName(name), JSON.stringify(name)).toBe(why);
  for (const name of cases.names["a database"]) {
    expect(wrongName(name), name).toBeNull();
    for (const does of ["write", "append"] as const) expect(refusal({ does, name, bytes: new Uint8Array(1) }, []), name).toBe("a database");
  }
  for (const name of cases.names.taken) expect(refusal({ does: "write", name, bytes: new Uint8Array(1) }, []), name).toBeNull();
  for (const name of [undefined, null, 5, ["a.txt"], { toString: () => "a.txt" }]) expect(wrongName(name)).toBe("no name");
});

test("what is no text and no bytes is an error that says what is taken", async () => {
  const { files } = filesIn(inMemory(new Map()));
  for (const wrong of [{ a: 1 }, undefined, 5, [1, 2], new ArrayBuffer(4)]) await expect(files.write("a.json", wrong as never)).rejects.toThrow("leafpeek.files.write takes a text, such as one of JSON.stringify, or a Uint8Array");
  await expect(filesIn(undefined).files.list()).rejects.toThrow("the plugin has no place for files here");
  expect(await reasonOf(filesIn(undefined).files.list())).toBe("failed");
  // A newer LeafPeek can have a word that this kit does not know, and a place can break in a way of its own
  expect(await reasonOf(filesIn(async () => ({ refused: "a new word" as never })).files.list())).toBe("failed");
  expect(await reasonOf(filesIn(async () => { throw new Error("it broke"); }).files.list())).toBe("failed");
  // A wrong argument is the author's mistake
  expect(await reasonOf(files.write("a.json", 5 as never))).toBeUndefined();
});

describe("on a disk", () => {
  const all = (folder: string) => fs.readdirSync(folder).sort();

  test("the old file stays until the new one is there whole, and nothing is left of one that failed", async () => {
    const folder = onADisk(), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    for (const [name, broken] of [["writeFileSync", (at: string) => { fs.writeFileSync(at, "ha"); throw Object.assign(new Error(`ENOSPC: ${at}`), { code: "ENOSPC" }); }], ["renameSync", () => { throw Object.assign(new Error("x"), { code: "EIO" }); }]] as const) {
      const { files } = filesIn(onDisk({ ...disk, fs: { ...fs, [name]: broken } } as unknown as Disk, folder, never));
      for (const does of ["write", "append"] as const) await expect(files[does]("a.txt", "half")).rejects.toThrow(/^leafpeek\.files: the disk refuses it \((ENOSPC|EIO)\)\. Nothing has changed$/);
      expect(await reasonOf(files.write("a.txt", "half"))).toBe(name === "writeFileSync" ? "no room" : "failed"); // a full disk, and one that is broken
      expect([all(folder), fs.readFileSync(join(folder, "a.txt"), "utf8")]).toEqual([["a.txt"], "old"]);
    }
  });

  test("what another run has not finished is no file of the plugin's, and no write of this one touches it", async () => {
    const folder = onADisk(), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    fs.writeFileSync(join(folder, "a.txt~new-2-theirs-1"), "ha");
    expect([await files.list(), await files.read("a.txt")]).toEqual([[{ name: "a.txt", size: 3 }], "old"]);
    await files.write("a.txt", "new");
    expect([all(folder), await files.read("a.txt"), fs.readFileSync(join(folder, "a.txt~new-2-theirs-1"), "utf8")]).toEqual([["a.txt", "a.txt~new-2-theirs-1"], "new", "ha"]);
  });

  test("an unfinished file that somebody holds stays until the next write, and the write before it is done all the same", async () => {
    const folder = onADisk(), held = vi.fn((): void => { throw Object.assign(new Error("held"), { code: "EPERM" }); });
    let holds = true;
    const { files } = filesIn(onDisk({ ...disk, fs: { ...fs, rmSync: (at: string, how: object) => (holds ? held() : fs.rmSync(at, how)), renameSync: (from: string, to: string) => (holds ? held() : fs.renameSync(from, to)) } } as unknown as Disk, folder, (does) => does()));
    await expect(files.write("a.txt", "one")).rejects.toThrow("(EPERM)");
    expect(all(folder)).toEqual(["a.txt~new-1-ours-1"]);
    holds = false;
    await files.write("b.txt", "two");
    expect(all(folder)).toEqual(["b.txt"]);
  });

  test("the folder is written down after each new name, where the system can, and a disk that cannot refuses nothing", async () => {
    for (const windows of [false, true]) {
      const folder = onADisk(), steps: string[] = [], opened = new Map<number, string>();
      const openSync = (at: string, how: number) => { const its = fs.openSync(at, how); opened.set(its, at); return its; }, closeSync = (its: number) => { opened.delete(its); fs.closeSync(its); };
      const fsyncSync = (its: number) => { steps.push(opened.get(its) === folder ? "folder" : "file"); throw Object.assign(new Error("not here"), { code: "EINVAL" }); };
      const { files } = filesIn(onDisk({ ...disk, windows, fs: { ...fs, openSync, closeSync, fsyncSync, renameSync: (from: string, to: string) => { steps.push("name"); fs.renameSync(from, to); } } } as unknown as Disk, folder, never));
      await files.write("a.txt", "x");
      await files.move("a.txt", "b.txt");
      expect([steps, opened.size, await files.read("b.txt")]).toEqual([windows || process.platform === "win32" ? ["name", "name"] : ["name", "folder", "name", "folder"], 0, "x"]);
    }
  });

  test("what runs left that have ended is gone at the next start, and nothing else", async () => {
    const folder = onADisk();
    fs.mkdirSync(folder);
    for (const name of ["a.txt", "a.txt~new", "b.txt~new-7-gone-3", "b.txt~new-1-before-3", "b.txt~new-2-theirs-3", "b.txt~new-1-ours-9", "b.txt~new-7", "a.txt~", "Notes~new", "Notes~new-7-gone-3"]) fs.writeFileSync(join(folder, name), "x");
    onDisk(disk, folder, never);
    expect(all(folder)).toEqual(["Notes~new", "Notes~new-7-gone-3", "a.txt", "a.txt~", "b.txt~new-1-ours-9", "b.txt~new-2-theirs-3", "b.txt~new-7"]);
    onDisk(disk, join(folder, "none"), never); // no folder yet, and none is made
    expect(all(folder)).toHaveLength(7);
  });

  /** On Windows only some accounts may make a link to a file. */
  const links = (() => { const folder = onADisk(); fs.mkdirSync(folder); try { fs.symlinkSync(join(folder, "x"), join(folder, "y")); return true; } catch { return false; } })();
  test.skipIf(!links)("nothing is written through a link that lies where the new file is made", async () => {
    const folder = onADisk(), outside = join(folder, "..", "outside.txt"), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    fs.writeFileSync(outside, "somebody's");
    fs.symlinkSync(outside, join(folder, "a.txt~new-1-ours-2"));
    await expect(files.append("a.txt", "er")).rejects.toThrow("(EEXIST)");
    await files.append("a.txt", "er");
    expect([all(folder), await files.read("a.txt"), fs.readFileSync(outside, "utf8")]).toEqual([["a.txt"], "older", "somebody's"]);
  });

  test.skipIf(!links)("a link in a file's place is refused like a folder, and never taken for a file that is missing", async () => {
    const folder = onADisk(), outside = join(folder, "..", "outside.txt"), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "x");
    fs.writeFileSync(outside, "somebody's");
    fs.symlinkSync(outside, join(folder, "link.txt"));
    fs.symlinkSync(join(folder, "nothing"), join(folder, "nowhere.txt"));
    for (const name of ["link.txt", "nowhere.txt"]) {
      for (const does of [() => files.read(name), () => files.readBytes(name), () => files.write(name, "y"), () => files.append(name, "y"), () => files.remove(name), () => files.move(name, "b.txt"), () => files.move("a.txt", name), () => files.move("none.txt", name)]) {
        await expect(does()).rejects.toThrow(/^leafpeek\.files: a link or something else that is no file has this name\. Nothing has changed$/);
        expect(await reasonOf(does())).toBe("failed");
      }
    }
    expect([await files.list(), all(folder), fs.readFileSync(outside, "utf8")]).toEqual([[{ name: "a.txt", size: 1 }], ["a.txt", "link.txt", "nowhere.txt"], "somebody's"]);
  });

  /** On Windows nothing can be opened without following a link. */
  test.skipIf(!links || process.platform === "win32")("nothing is read through a link that comes after the look", async () => {
    const folder = onADisk(), outside = join(folder, "..", "outside.txt"), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    fs.writeFileSync(outside, "somebody's");
    const openSync = (at: string, how: number) => { fs.rmSync(at); fs.symlinkSync(outside, at); return fs.openSync(at, how); };
    const { files: late } = filesIn(onDisk({ ...disk, fs: { ...fs, openSync } } as unknown as Disk, folder, never));
    await expect(late.read("a.txt")).rejects.toThrow("the disk refuses it (ELOOP)");
    await files.remove("a.txt").catch(() => fs.rmSync(join(folder, "a.txt")));
    await files.write("a.txt", "old");
    await expect(late.append("a.txt", "er")).rejects.toThrow("the disk refuses it (ELOOP)");
    expect(fs.readFileSync(outside, "utf8")).toBe("somebody's");
  });

  test("what comes after the look and is no file is refused too, and every file that was opened is closed", async () => {
    const folder = onADisk(), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    const open = new Set<number>();
    const openSync = (at: string, how: number) => { const its = fs.openSync(at, how); open.add(its); return its; }, closeSync = (its: number) => { open.delete(its); fs.closeSync(its); };
    const watched = (more: object) => filesIn(onDisk({ ...disk, fs: { ...fs, openSync, closeSync, ...more } } as unknown as Disk, folder, never)).files;
    await expect(watched({ fstatSync: () => ({ isFile: () => false, isDirectory: () => false }) }).read("a.txt")).rejects.toThrow("something else that is no file");
    await expect(watched({ readFileSync: () => { throw Object.assign(new Error("x"), { code: "EIO" }); } }).read("a.txt")).rejects.toThrow("(EIO)");
    expect([await watched({}).read("a.txt"), open.size]).toEqual(["old", 0]);
  });

  test.each(["openSync", "readFileSync", "readdirSync"] as const)("a file that another program holds is waited for when it is read, not taken for missing (%s)", async (name) => {
    const folder = onADisk();
    await filesIn(onDisk(disk, folder, never)).files.write("a.txt", "old");
    let held = 0;
    const holds = (...given: unknown[]) => { if ((held -= 1) >= 0) throw Object.assign(new Error("held"), { code: "EBUSY" }); return (fs[name] as (...given: unknown[]) => unknown)(...given); }, waits = vi.fn((does: () => void) => does());
    const { files } = filesIn(onDisk({ ...disk, fs: { ...fs, [name]: holds } } as unknown as Disk, folder, waits));
    held = 3;
    expect([await files.read("a.txt"), waits.mock.calls.length]).toEqual(["old", 3]);
    held = 1000;
    await expect(files.read("a.txt")).rejects.toThrow("the disk refuses it (EBUSY)");
  });

  test("a file that goes between two looks at the folder is not there, and the others are", async () => {
    const folder = onADisk(), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "old");
    const readdirSync = (at: string) => [...fs.readdirSync(at), "gone.txt"];
    const { files: others } = filesIn(onDisk({ ...disk, fs: { ...fs, readdirSync } } as unknown as Disk, folder, never));
    expect([await others.list(), await others.read("gone.txt"), await others.read("a.txt")]).toEqual([[{ name: "a.txt", size: 3 }], null, "old"]);
  });

  test("a file that another program holds for a moment is waited for, and one that it keeps is told", async () => {
    const folder = onADisk();
    let held = 3;
    const renameSync = (from: string, to: string) => { if ((held -= 1) >= 0) throw Object.assign(new Error("held"), { code: "EPERM" }); fs.renameSync(from, to); }, waits = vi.fn((does: () => void) => does());
    const { files } = filesIn(onDisk({ ...disk, windows: true, fs: { ...fs, renameSync } } as unknown as Disk, folder, waits));
    await files.write("a.txt", "x");
    expect([waits.mock.calls.length, all(folder)]).toEqual([3, ["a.txt"]]);
    held = 1000;
    await expect(files.write("a.txt", "y")).rejects.toThrow("(EPERM)");
    expect(await files.read("a.txt")).toBe("x");
  });

  test.each(["EPERM", "EACCES"])("what the computer's user may not do (%s) is refused at once, and waited for on Windows alone, which says the same of a file that is held", async (code) => {
    const folder = onADisk();
    await filesIn(onDisk(disk, folder, never)).files.write("a.txt", "old");
    for (const windows of [false, true]) {
      const waits = vi.fn((does: () => void) => does()), no = () => { throw Object.assign(new Error("no"), { code }); };
      const { files } = filesIn(onDisk({ ...disk, windows, fs: { ...fs, openSync: no, renameSync: no } } as unknown as Disk, folder, waits));
      for (const does of [() => files.read("a.txt"), () => files.write("a.txt", "x"), () => files.move("a.txt", "b.txt")]) {
        waits.mockClear();
        await expect(does()).rejects.toThrow(`the disk refuses it (${code})`);
        expect(waits.mock.calls.length > 0).toBe(windows);
      }
    }
    expect([all(folder), fs.readFileSync(join(folder, "a.txt"), "utf8")]).toEqual([["a.txt"], "old"]);
  });

  test.skipIf(!links)("a folder that is a link to nothing, such as to a disk that is not there, is refused and not taken for an empty one", async () => {
    const folder = onADisk(), elsewhere = join(folder, "..", "elsewhere"), { files } = filesIn(onDisk(disk, folder, never));
    fs.symlinkSync(elsewhere, folder, "junction"); // Windows has to be told that it leads to a folder while there is none. Other systems pass this over
    for (const does of [() => files.read("a.txt"), () => files.list(), () => files.write("a.txt", "x"), () => files.remove("a.txt")]) {
      await expect(does()).rejects.toThrow(/^leafpeek\.files: the plugin's folder is a link to nothing\. Nothing has changed$/);
      expect(await reasonOf(does())).toBe("failed");
    }
    expect(fs.existsSync(elsewhere)).toBe(false);
    fs.mkdirSync(elsewhere); // the disk is back
    await files.write("a.txt", "x");
    expect([await files.read("a.txt"), all(elsewhere)]).toEqual(["x", ["a.txt"]]);
  });

  test("a file of a person's whose name differs only in capital letters is not written over", async () => {
    const folder = onADisk(), { files } = filesIn(onDisk(disk, folder, never));
    await files.write("a.txt", "x");
    fs.writeFileSync(join(folder, "Notes.txt"), "a person's");
    for (const does of [() => files.write("notes.txt", "x"), () => files.append("notes.txt", "x"), () => files.move("a.txt", "notes.txt")]) await expect(does()).rejects.toThrow("differs from this one only in capital letters");
    expect(await reasonOf(files.write("notes.txt", "x"))).toBe("other capitals");
    expect([await files.read("notes.txt"), all(folder), fs.readFileSync(join(folder, "Notes.txt"), "utf8")]).toEqual([null, ["Notes.txt", "a.txt"], "a person's"]);
  });

  test("folders and files with other names, which a person put there, are none of the plugin's", async () => {
    const folder = onADisk();
    // As Windows says it of a folder in the way, and as this system does
    const renameSync = (from: string, to: string) => { if (fs.existsSync(to) && fs.lstatSync(to).isDirectory()) throw Object.assign(new Error("no"), { code: "EPERM" }); fs.renameSync(from, to); };
    const { files } = filesIn(onDisk(disk, folder, never)), { files: onWindows } = filesIn(onDisk({ ...disk, windows: true, fs: { ...fs, renameSync } } as unknown as Disk, folder, never));
    await files.write("a.txt", "x");
    fs.mkdirSync(join(folder, "b.txt"));
    fs.writeFileSync(join(folder, "Notes.txt"), "x");
    expect(await files.list()).toEqual([{ name: "a.txt", size: 1 }]);
    for (const one of [files, onWindows]) {
      await expect(one.write("b.txt", "x")).rejects.toThrow("the disk refuses it (EISDIR)");
      await expect(one.move("a.txt", "b.txt")).rejects.toThrow("the disk refuses it (EISDIR)");
    }
    expect(all(folder)).toEqual(["Notes.txt", "a.txt", "b.txt"]);
    // A folder whose name differs in capital letters lies in nobody's place, also on a disk that takes the two for one
    fs.mkdirSync(join(folder, "Kept.txt"));
    expect(await files.read("kept.txt")).toBeNull();
  });
});

describe("in a page", () => {
  test("only as much goes over as the guard lets through, however much a plugin saves", async () => {
    const clock = { now: 0 }, waited: number[] = [];
    // The waiting is over at once, and the clock is put forward by it
    const { folder, sent } = page(inMemory(new Map()), clock, (does, milliseconds) => { waited.push(milliseconds); clock.now += milliseconds; does(); });
    const { files } = filesIn(folder);
    for (let round = 0; round < 3; round += 1) for (let number = 0; number < 200; number += 1) await files.write(`${number}.txt`, "x".repeat(1000));
    for (let round = 0; round < 40; round += 1) await files.write("0.txt", "x".repeat(1_000_000));
    expect(sent).toHaveLength(2 * 640);
    expect(waited.length).toBeGreaterThan(2);
    expect(Math.max(...waited)).toBeLessThan(10_300);
    const quick = page(inMemory(new Map())); // where waiting is an error
    const { files: few } = filesIn(quick.folder);
    for (let number = 0; number < 200; number += 1) await few.write(`${number}.txt`, "x".repeat(1000));
  });

  test("a plugin that has saved as often as it may still has room at its end, and is told of what no longer fits", async () => {
    const clock = { now: 0 }, waits: number[] = [], { folder, log, plugins } = page(inMemory(new Map()), clock, (_, milliseconds) => void waits.push(milliseconds)), { files } = filesIn(folder);
    for (let number = 0; number < 213; number += 1) await files.write("0.txt", "x");
    clock.now = 100;
    const late = files.write("late.txt", "x"); // it waits, and nobody's clock goes on
    await vi.waitFor(() => expect(waits).toEqual([10_101]));
    plugins.ends();
    await late;
    const lasts = await Promise.allSettled(Array.from({ length: 20 }, (_, number) => files.write(`${number}.txt`, "last")));
    const [well, wrong] = ["fulfilled", "rejected"].map((how) => lasts.filter(({ status }) => status === how));
    expect([well!.length, wrong!.length, log.length, waits.length]).toEqual([14, 6, 6, 1]); // 228 in all
    expect((wrong![0] as PromiseRejectedResult).reason.message).toMatch(/^leafpeek\.files\.write: it was given up: LeafPeek ends/);
    expect((wrong![0] as PromiseRejectedResult).reason.reason).toBe("at the end");
    expect(log[0]).toMatch(/^leafpeek\.files\.write was given up, and nothing has changed/);
  });

  test("at its end a plugin waits for room that comes in time", async () => {
    const clock = { now: 0 }, { folder, plugins, log } = page(inMemory(new Map()), clock, (does, milliseconds) => { clock.now += milliseconds; does(); }), { files } = filesIn(folder);
    for (let number = 0; number < 213; number += 1) await files.write("0.txt", "x");
    clock.now = 9000;
    plugins.ends();
    await files.write("a.txt", "x".repeat(1_000_000));
    await files.write("b.txt", "x".repeat(1_000_000)); // 1.2 seconds later
    expect([log, clock.now]).toEqual([[], 10_201]);
  });

  test("an answer that nobody waits for does nothing", () => {
    const files = new FilesOfLeafPeek({ send: never, now: () => 0, after: never, room: ROOM, log: never });
    files.answered({ file: "{}" });
  });
});

describe("a plugin with files", () => {
  const counts = async ({ files, on, draw, end }: Parameters<import("../src/index.js").Plugin>[0]) => {
    let count = Number((await files.read("count.txt")) ?? 0);
    on("died", async () => { count += 1; await files.write("count.txt", String(count)); });
    draw(() => [{ type: "stat", label: "x", value: { number: count } }]);
    end(() => { void files.write("ended.txt", "yes"); }); // nobody waits for it but the kit
  };

  test("has read them before it hears of anything, and finds them the next time", async () => {
    const first = await playInTurn(counts, [event("died"), state(), event("died"), state(), { type: "goodbye" }]);
    await first.ended;
    expect([first.drawings.map((drawing) => (drawing?.panel[0] as { value: object } | undefined)?.value), first.files, first.log]).toEqual([[undefined, { number: 1 }, undefined, { number: 2 }, undefined], { "count.txt": "2", "ended.txt": "yes" }, []]);
    const next = await playInTurn(counts, [state()], { files: first.files });
    expect(next.last!.panel).toMatchObject([{ value: { number: 2 } }]);
  });

  test("is told what fails when nobody waited for it, and one that cannot start says why", async () => {
    const { log } = await playInTurn(({ files, on }) => on("died", () => files.write("A.txt", "x") as never), [event("died")]);
    expect(log[0]).toContain("Error: leafpeek.files.write: a file's name is one word");
    await expect(playInTurn(async ({ files }) => { await files.read("../x.json"); }, [])).rejects.toThrow("leafpeek.files.read: a file's name");
  });

  test("gives its functions until its own is over, and not later", async () => {
    let later: () => void = () => undefined;
    await playInTurn(async (leafpeek) => { await null; leafpeek.draw(() => []); later = () => leafpeek.on("died", () => undefined); }, [state()]);
    expect(later).toThrow("leafpeek.on is called after the plugin has started");
  });

  test("needs playInTurn when it is async, and a test's own files have names that a plugin can give", () => {
    expect(() => play(counts, [state()])).toThrow("await playInTurn(plugin, messages)");
    expect(() => play(() => undefined, [], { files: { "../x": "" } })).toThrow(`the test's files: "../x" cannot be the name`);
    const { files } = play(() => undefined, [], { files: { "a.txt": "x", "b.bin": new Uint8Array([255]) } });
    expect(files).toEqual({ "a.txt": "x", "b.bin": new Uint8Array([255]) });
  });
});

describe("the databases in a page", () => {
  /** Plays LeafPeek, which takes everything and has as much as it is told. */
  function kept(keptBack?: number) {
    const clock = { now: 0 }, sees = [new Allowed(GUARD_COUNTS_OVER, () => clock.now), new Allowed(READER_COUNTS_OVER, () => clock.now)], asked: string[] = [], waits: (() => void)[] = [];
    const files: FilesOfLeafPeek = new FilesOfLeafPeek({
      now: () => clock.now, after: (does) => void waits.push(does), room: ROOM, log: () => undefined, keptBack,
      send(message, bytes) {
        for (const one of sees) { expect(one.refuses(JSON.stringify(message), 0)).toBeNull(); if (bytes) expect(one.refuses(bytes, 0)).toBeNull(); }
        asked.push(message.does);
        void Promise.resolve().then(() => {
          for (const one of sees) one.answered();
          files.answered({ file: JSON.stringify({ version: 1, may_become: ROOM }) });
        });
      },
    });
    const place = files.databases(new ArrayBuffer(8)), piece = (number: number) => ({ name: "a.sqlite3", number, version: 1, size: ROOM, parts: 1, before: 0, bytes: new Uint8Array(1_000_000) });
    return { files, place, asked, waits, clock, piece };
  }

  test("at the goodbye there is still room for all of a database, however much the plugin changed before", async () => {
    const { files, place, asked, piece } = kept(ROOM);
    let taken = 0;
    const many = (async () => { for (let number = 1; number <= 20; number += 1) { const came = await place.change(piece(number)); if (came.refused) return came.refused; taken += 1; } return null; })();
    for (let turn = 0; turn < 200; turn += 1) await Promise.resolve();
    expect([taken, asked.length]).toEqual([10, 10]); // the eleventh waits
    files.ends();
    expect([await many, taken]).toEqual(["at the end", 15]); // five more: as much as the database can have
    await expect(place.stands("a.sqlite3")).rejects.toThrow("there is no time left for it");
  });

  test("nobody keeps the bytes of a file that was read, also while nothing more is asked for: a database is as large as 120 MB", async () => {
    const reads: WeakRef<ArrayBuffer>[] = [];
    const files: FilesOfLeafPeek = new FilesOfLeafPeek({ now: () => 0, after: never, room: ROOM, log: never, send: () => queueMicrotask(() => {
      const bytes = new ArrayBuffer(1_000_000);
      reads.push(new WeakRef(bytes));
      files.answered({ file: '{"there": true, "version": 1, "may_become": 5000000}', bytes });
    }) });
    const place = files.databases(new ArrayBuffer(8)), { inTurn } = filesIn(files.folder);
    expect((await inTurn(() => place.read("a.sqlite3"))).bytes).toHaveLength(1_000_000);
    setFlagsFromString("--expose-gc");
    const collect = runInNewContext("gc") as () => void;
    for (let round = 0; round < 5; round += 1) { await new Promise((goes) => setImmediate(goes)); collect(); }
    expect(reads.map((one) => one.deref())).toEqual([undefined]);
  });

  test("how the file stands comes with the last hand-over that was taken, by which the kit knows after a lost answer that nothing is lost", async () => {
    const files: FilesOfLeafPeek = new FilesOfLeafPeek({ now: () => 0, after: never, room: ROOM, log: never, send: () => queueMicrotask(() => files.answered({ file: '{"version": 7, "size": 1, "may_become": 9, "taken": {"number": 3, "version": 7}}' })) });
    expect(await files.databases(new ArrayBuffer(8)).stands("a.sqlite3")).toEqual({ version: 7, mayBecome: 9, taken: { number: 3, version: 7 } });
  });

  test("with what is kept back for small files alone there would not be", async () => {
    const { files, place, piece } = kept();
    let taken = 0;
    void (async () => { for (let number = 1; number <= 20; number += 1) if (!(await place.change(piece(number))).refused) taken += 1; })();
    for (let turn = 0; turn < 200; turn += 1) await Promise.resolve();
    expect(taken).toBe(14);
    files.ends();
    for (let turn = 0; turn < 200; turn += 1) await Promise.resolve();
    expect(taken).toBe(15);
  });

  test("what LeafPeek refuses is an error for all but a piece, whose word the kit looks at", async () => {
    const files: FilesOfLeafPeek = new FilesOfLeafPeek({ now: () => 0, after: never, room: ROOM, log: never, send: () => queueMicrotask(() => files.answered({ file: '{"refused": "no database"}' })) });
    const place = files.databases(new ArrayBuffer(8));
    for (const asks of [() => place.read("a"), () => place.stands("a"), () => place.gaveUp("a"), () => place.startAnew("a")]) await expect(asks()).rejects.toThrow("LeafPeek refused it: no database");
    expect(await place.change({ name: "a", number: 1, version: null, size: 1, parts: 1, before: 0, bytes: new Uint8Array(1) })).toEqual({ refused: "no database" });
  });
});
