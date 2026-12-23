// The volume with the reader's newest two versions (container/reader.ts), and starts that end midway. test/database/keep-reader.test.ts has two
// starts at once, and test/container/ the real volume, a full disk and the proxy beside it.
import { once } from "node:events";
import { cpSync, fsyncSync, openSync, readdirSync, renameSync, statSync, writeFileSync } from "node:fs";
import { join, relative } from "node:path";
import { Worker } from "node:worker_threads";
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { lockVolume } from "../../container/reader.ts";
import { StartProblem } from "../../shared/start.ts";
import { Program } from "../program.ts";
import { STARTS, Volume } from "../volume.ts";
import type { Met } from "../watch-reader.ts";

vi.mock(import("node:fs"), { spy: true });
const actual = await vi.importActual<typeof import("node:fs")>("node:fs");

let volume: Volume;
beforeAll(async () => { volume = await Volume.open(); });
beforeEach(() => volume.reset());
afterAll(() => volume?.[Symbol.dispose]());

const list = (text: string) => writeFileSync(join(volume.path, ".started"), text);

describe("the volume", () => {
  it("holds the two versions that started last", async () => {
    expect([volume.listed, volume.there]).toEqual([["B", "A"], ["A", "B"]]);
    await volume.start("C");
    expect([volume.listed, volume.there]).toEqual([["C", "B"], ["B", "C"]]);
    expect(["B", "C"].map(volume.isWhole, volume)).toEqual([true, true]);
  });

  it("counts the start and not the version's number: after going back, the older one is the newest", async () => {
    await volume.start("A");
    expect(volume.listed).toEqual(["A", "B"]);
    await volume.start("C");
    expect([volume.listed, volume.there]).toEqual([["C", "A"], ["A", "C"]]);
  });

  it("is written to as little as can be: the same version again leaves every file as it is", async () => {
    const files = () => readdirSync(join(volume.path, "B")).map((name) => statSync(join(volume.path, "B", name))).map(({ ino, mtimeMs }) => [ino, mtimeMs]);
    const before = files();
    await volume.start("B");
    expect(files()).toEqual(before);
    expect([volume.listed, volume.there]).toEqual([["B", "A"], ["A", "B"]]);
  });

  it("loses nothing to an update that fails at its migration, which never counts as started; the next good start removes it", async () => {
    await expect(volume.start("C", () => Promise.reject(new Error("the migration failed")))).rejects.toThrow("the migration failed");
    expect([volume.listed, volume.there]).toEqual([["B", "A"], ["A", "B", "C"]]);
    expect(["A", "B"].map(volume.isWhole, volume)).toEqual([true, true]);
    await volume.start("D");
    expect([volume.listed, volume.there]).toEqual([["D", "B"], ["B", "D"]]);
  });

  it("has the new version whole before the database is changed, and still every other", async () => {
    let found: unknown;
    await volume.start("C", async () => { found = [volume.isWhole("C"), volume.isWhole("A"), volume.listed]; });
    expect(found).toEqual([true, true, ["B", "A"]]);
  });

  it("stays as it is when an image brings no version", async () => {
    await volume.start("none");
    expect([volume.listed, volume.there]).toEqual([["B", "A"], ["A", "B"]]);
  });

  it.each(["", "[", '{"A":1}', '["../../A", 3]', "null"])("removes nothing when the list of what started cannot be read: %j", async (text) => {
    list(text);
    await volume.start("C");
    expect([volume.listed, volume.there]).toEqual([["C"], ["A", "B", "C"]]);
    await volume.start("D");
    expect([volume.listed, volume.there]).toEqual([["D", "C"], ["C", "D"]]);
  });

  it("takes no image that holds two versions", async () => {
    const other = volume.image("two");
    for (const version of ["C", "D"]) cpSync(volume.image(version), other, { recursive: true });
    await expect(volume.start("two")).rejects.toThrow("more than one version");
    expect(volume.there).toEqual(["A", "B"]);
  });
});

describe("a full disk", () => {
  /** Lets the disk be full from this file of the next start on, counted from 1; the file is written in part. */
  const fullAt = (file: number) => {
    let left = file;
    vi.mocked(writeFileSync).mockImplementation((path, content, options) => {
      if (path !== join(volume.path, ".new") || --left > 0) return actual.writeFileSync(path, content, options);
      actual.writeFileSync(path, "a part of it");
      throw Object.assign(new Error("no space left on device"), { code: "ENOSPC" });
    });
    return { [Symbol.dispose]: () => void vi.mocked(writeFileSync).mockReset() };
  };
  const failed = (version: string, change?: () => Promise<void>) => volume.start(version, change).then(() => "it started", (error) => error);

  it("ends the start with what to do; the database is not changed, and nothing of the new version stays to take up the room", async () => {
    const change = vi.fn(async () => undefined);
    {
      using _ = fullAt(3);
      const error = await failed("C", change);
      expect(error).toBeInstanceOf(StartProblem);
      expect(error.message).toMatch(/^There is no room on the disk for the reader's files\. .*room/);
    }
    expect(change).not.toHaveBeenCalled();
    expect(readdirSync(volume.path).sort()).toEqual([".lock", ".started", "A", "B"]);
    expect([volume.listed, volume.isWhole("A"), volume.isWhole("B")]).toEqual([["B", "A"], true, true]);
    await volume.start("C");
    expect([volume.listed, volume.there, volume.isWhole("C")]).toEqual([["C", "B"], ["B", "C"], true]);
  });

  it.each(["A", "B"])("removes nothing of %s, which has started, when there is no room to repair it", async (version) => {
    writeFileSync(join(volume.path, version, "c.py"), "damaged");
    using _ = fullAt(1);
    expect(await failed(version)).toBeInstanceOf(StartProblem);
    expect([volume.listed, volume.there]).toEqual([["B", "A"], ["A", "B"]]);
    expect(readdirSync(join(volume.path, version))).toHaveLength(5);
    expect(volume.isWhole(version === "A" ? "B" : "A")).toBe(true);
  });

  it.each(["", '["C"]'])("removes only what this start made, when the list does not name two versions: %j", async (text) => {
    list(text);
    writeFileSync(join(volume.path, "B", "c.py"), "damaged");
    using _ = fullAt(1);
    expect(await failed("B")).toBeInstanceOf(StartProblem); // open pages may use it, though the list does not say so
    expect(await failed("D")).toBeInstanceOf(StartProblem);
    expect([volume.there, volume.isWhole("A"), readdirSync(join(volume.path, "B")).length]).toEqual([["A", "B"], true, 5]);
  });

  it("also removes what an earlier update left that never started, so that the next try has its room", async () => {
    await using cut = volume.run("C", "-", 6, "kill");
    await cut.ended;
    expect(volume.there).toEqual(["A", "B", "C"]);
    using _ = fullAt(2);
    expect(await failed("D")).toBeInstanceOf(StartProblem);
    expect([volume.listed, volume.there, volume.isWhole("A"), volume.isWhole("B")]).toEqual([["B", "A"], ["A", "B"], true, true]);
  });
});

it("a power cut leaves no damaged file in its place: each is on the disk before it is renamed, and the folders before the version counts as started", async () => {
  vi.clearAllMocks();
  await volume.start("C");
  const short = (path: unknown) => relative(volume.path, String(path)).replaceAll("\\", "/") || "the volume";
  const order = (one: typeof renameSync | typeof openSync | typeof writeFileSync | typeof fsyncSync) => vi.mocked(one as typeof renameSync).mock.invocationCallOrder;
  const flushes = new Set(order(fsyncSync));
  const done = [
    ...vi.mocked(writeFileSync).mock.calls.map(([path, , options], at) => ({ at: order(writeFileSync)[at]!, what: `${short(path)} ${JSON.stringify(options)}` })),
    ...vi.mocked(renameSync).mock.calls.map(([, to], at) => ({ at: order(renameSync)[at]!, what: `renamed to ${short(to)}` })),
    // A folder is flushed by the very next call after it is opened.
    ...vi.mocked(openSync).mock.calls.map(([path], at) => ({ at: order(openSync)[at]!, what: `flushed ${short(path)}` })).filter(({ at, what }) => /^flushed (C|the volume)$/.test(what) && flushes.has(at + 1)),
  ].sort((a, b) => a.at - b.at).map(({ what }) => what);
  const files = ["a.wasm", "b.data", "c.py", "c.py.br", "worker.js"].flatMap((name) => ['.new {"flush":true}', `renamed to C/${name}`]);
  const all = [...files, "flushed C", "flushed the volume", '.new {"flush":true}', "renamed to .started", "flushed the volume"];
  expect(done).toEqual(process.platform === "win32" ? all.filter((what) => !what.startsWith("flushed")) : all); // Windows cannot flush a folder
});

describe("the lock", () => {
  it("lets one start work at a time: another waits, says why when it gives up, and goes on when the first is done", async () => {
    const first = lockVolume(volume.path, 0);
    expect(() => lockVolume(volume.path, 50)).toThrow(StartProblem);
    expect(() => lockVolume(volume.path, 50)).toThrow(/^Another start of the app still works on the reader's files\./);
    first.free();
    lockVolume(volume.path, 0).free();
  });

  it("is held until it is freed or the program ends, also when the program keeps nothing of it", async () => {
    await using program = new Program(process.execPath, ["--expose-gc", "--input-type=module", "-e", `
      import { lockVolume } from ${JSON.stringify(new URL("../../container/reader.ts", import.meta.url).href)};
      const [to] = process.argv.slice(1);
      lockVolume(to, 0);
      setImmediate(() => { // here nothing refers to it any more
        gc();
        try { lockVolume(to, 0); console.log("it was lost"); } catch { console.log("it is held"); }
      });`, volume.path]);
    expect(await program.ended, program.output).toBe(0);
    expect(program.output).toContain("it is held");
  });

  it("is free again after a start that failed", async () => {
    await expect(volume.start("C", () => Promise.reject(new Error("the migration failed")))).rejects.toThrow();
    lockVolume(volume.path, 0).free();
  });
});

/** Reads the files of these versions from now on; the function that it gives stops that, and tells what was met. On Windows nothing reads: a file
 * that a program has open cannot be replaced there in the same way, and a start only ever works in a Linux container. */
async function watch(watcher: Worker | undefined, versions: string[]): Promise<() => Promise<Met["wrong"]>> {
  if (!watcher) return async () => [];
  watcher.postMessage(volume.files(versions));
  await once(watcher, "message");
  return async () => {
    watcher.postMessage("stop");
    const [met] = await once(watcher, "message") as [Met];
    return met.wrong;
  };
}

it.each(STARTS)("$name: ended by force at each of its steps, while a program reads; the next start puts right what is left", async ({ version, damaged, steps, read, after }) => {
  const watcher = process.platform === "win32" ? undefined : new Worker(new URL("../watch-reader.ts", import.meta.url));
  try {
    const begin = () => { volume.reset(); if (damaged) volume.damage(); };
    begin();
    await using whole = volume.run(version, "-");
    expect(await whole.ended, whole.output).toBe(0);
    expect([volume.listed, volume.there, after.map(volume.isWhole, volume)]).toEqual([after, [...after].sort(), [true, true]]);
    expect(whole.output).toContain(`it serves after ${steps} steps`);

    for (let at = 1; at <= steps; at += 1) {
      for (const next of [version, "D"]) {
        begin();
        const met = await watch(watcher, read);
        const where = `ended at step ${at} of ${steps}, then ${next}`;
        await using cut = volume.run(version, "-", at, "kill");
        await cut.ended;
        expect(cut.output, where).toMatch(new RegExp(`step ${at}: .*\\n$`));
        const before = volume.listed;
        // What started last is whole at every step, but for the version that is damaged and not yet put right.
        expect(before.filter((one) => !volume.isWhole(one) && !(damaged && one === "B")), where).toEqual([]);
        if (next === "D") expect(await met(), where).toEqual([]); // D's start may rightly remove what is read here
        await volume.start(next);
        if (next !== "D") expect(await met(), where).toEqual([]);
        const now = [next, ...before.filter((one) => one !== next)].slice(0, 2);
        expect([volume.listed, volume.there, volume.isWhole(next)], where).toEqual([now, [...now].sort(), true]);
      }
    }
  } finally {
    await watcher?.terminate();
  }
}, 120_000);
