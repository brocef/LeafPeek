// The volume with the reader's newest two versions (container/reader.ts), and starts that end midway. test/database/keep-reader.test.ts has two
// starts at once, and test/container/ the real volume, a full disk and the proxy beside it.
import { once } from "node:events";
import { copyFileSync, cpSync, existsSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { Worker } from "node:worker_threads";
import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { lockVolume } from "../../container/reader.ts";
import { StartProblem } from "../../shared/start.ts";
import { Program } from "../program.ts";
import { STARTS, Volume } from "../volume.ts";
import type { Met } from "../watch-reader.ts";

vi.mock(import("node:fs"), { spy: true });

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

it("a full disk ends the start with what to do; the database is not changed, and nothing of the version before is touched", async () => {
  const change = vi.fn(async () => undefined);
  vi.mocked(copyFileSync).mockImplementationOnce((_, to) => {
    writeFileSync(to, "a part of it");
    throw Object.assign(new Error("no space left on device"), { code: "ENOSPC" });
  });
  const failed = await volume.start("C", change).catch((error) => error);
  expect(failed).toBeInstanceOf(StartProblem);
  expect(failed.message).toMatch(/^There is no room on the disk for the reader's files\. .*room/);
  expect(change).not.toHaveBeenCalled();
  expect(existsSync(join(volume.path, ".new"))).toBe(false); // it would take up the room that is left
  expect([volume.listed, volume.isWhole("A"), volume.isWhole("B")]).toEqual([["B", "A"], true, true]);
  await volume.start("C");
  expect([volume.listed, volume.there, volume.isWhole("C")]).toEqual([["C", "B"], ["B", "C"], true]);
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
