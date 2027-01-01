// @vitest-environment node
// What of LeafPeek's folder is kept, and when (src/reader/keeping.ts), with a made-up folder, store and clock. tests/browser/store.test.mjs has the real store.
import { createHash } from "node:crypto";
import { beforeEach, describe, expect, it, type Mock, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { FILE_TOO_LARGE, Keeping, MOST_KEPT } from "../../src/reader/keeping.js";
import type { Keeping as Told } from "../../src/reader/messages.js";
import { Pair } from "../../src/reader/pair.js";
import { Silent } from "../../src/reader/silent.js";
import { cut, IN_ONE, type List, PART, type Store } from "../../src/reader/store.js";
import { MadeUpFolder } from "./made-up-folder.js";
import { bytes, MadeUpStore, Place, settled, text } from "./made-up-store.js";

/** Milliseconds, for the clock and the date alike. */
let now: number;

let folder: MadeUpFolder, store: MadeUpStore, told: Told[], keeping: Keeping;
const state = () => told.at(-1)!;
/** A step of LeafPeek so many milliseconds later. */
async function step(later = 0): Promise<void> {
  now += later;
  keeping.look();
  await settled();
}
/** What a search for the store finds. */
let find: Mock<() => Promise<Store | null>>;
const make = (open: () => Promise<Store> = async () => store) => new Keeping({ open, find }, folder, 1, (one) => told.push(one), () => now, () => now);

beforeEach(() => {
  [now, folder, store, told] = [1_000_000, new MadeUpFolder(() => now), new MadeUpStore(), []];
  find = vi.fn(async () => null);
  keeping = make();
});

it("saves at once when it is asked to, although no save is due", async () => {
  await keeping.load();
  folder.put("a", "one");
  await step(1000);
  folder.put("a", "two");
  await step(1);
  expect(store.all()).toEqual({ a: "one" });
  keeping.soon();
  await settled();
  expect(store.all()).toEqual({ a: "two" });
});

describe("loading", () => {
  it("begins empty in a new browser, and says so", async () => {
    await keeping.load();
    expect(state()).toEqual({ state: "on", why: null, lost: [], other: null, empty: true, heldBack: [], files: 0, bytes: 0, savedAt: null });
    await step(5000);
    expect(store.save).not.toHaveBeenCalled(); // nothing to keep, nothing to save
    folder.put("a", "one");
    await step(1);
    expect(state()).toMatchObject({ empty: false, savedAt: now });
  });

  it("puts everything back, and saves nothing of it again", async () => {
    store.fill({ "settings/core.yaml": "font: auto", "plugin-data/a/b.sqlite3": "rows" });
    await keeping.load();
    expect(folder.all()).toEqual(store.all());
    expect(state()).toMatchObject({ state: "on", empty: false, files: 2, bytes: 14, savedAt: 5 });
    await step(5000);
    expect(store.save).not.toHaveBeenCalled();
  });

  it.each([["is gone", () => void store.files.delete("b")], ["is cut short", () => void store.files.set("b", bytes("tw"))], ["cannot be read", () => void store.unreadable.add("b")]])(
    "changes nothing when a file %s, until the player answers", async (_, harm) => {
      store.fill({ a: "one", b: "two", c: "three" });
      harm();
      const before = store.all(), done = vi.fn();
      const loading = keeping.load().then(done);
      await settled();
      expect(state()).toMatchObject({ state: "damaged", lost: ["b"], files: 3 });
      await step(60_000);
      expect([done.mock.calls.length, folder.all(), store.save.mock.calls.length, store.all()]).toEqual([0, { a: "one", c: "three" }, 0, before]); // the good ones are there already, and LeafPeek does not run yet
      keeping.goOn("without the lost files");
      await loading;
      expect(state()).toMatchObject({ state: "on", lost: [], empty: false });
      expect(folder.all()).toEqual({ a: "one", c: "three" });
      await step(1);
      expect(store.all()).toEqual({ a: "one", c: "three" });
      expect([...store.held!.files.keys()]).toEqual(["a", "c"]); // else it would be damaged again the next time
    });

  it.each([["none", null], ["one that is none", { format: 1, savedAt: 5, files: "?" } as unknown as List]])("files with %s as their list are damaged, and never an empty beginning", async (_, list) => {
    store.fill({ a: "one", b: "two" });
    store.held = list;
    const loading = keeping.load();
    await settled();
    expect(state()).toMatchObject({ state: "damaged", lost: ["a", "b"], files: 2 });
    keeping.goOn("without the lost files");
    await loading;
    expect([folder.all(), state().empty]).toEqual([{}, false]);
    await step(1);
    expect([store.all(), store.held!.files.size]).toEqual([{}, 0]);
  });

  it("names a file that is not listed, and takes it away only when the player says so", async () => {
    store.fill({ a: "one", b: "two" });
    store.held!.files.delete("b");
    const loading = keeping.load();
    await settled();
    expect(state()).toMatchObject({ state: "damaged", lost: ["b"], files: 2 });
    expect(store.all()).toEqual({ a: "one", b: "two" });
    keeping.goOn("without the lost files");
    await loading;
    await step(1);
    expect([folder.all(), store.all(), state().state]).toEqual([{ a: "one" }, { a: "one" }, "on"]);
  });

  it("keeps nothing from then on when the player chose so, and leaves the store as it is", async () => {
    store.fill({ a: "one", b: "two" });
    store.unreadable.add("b");
    const loading = keeping.load();
    await settled();
    keeping.goOn("keep nothing");
    await loading;
    folder.put("a", "new");
    await step(60_000);
    expect(await keeping.last()).toBeNull();
    expect([state().state, store.save.mock.calls.length, store.all()]).toEqual(["off", 0, { a: "one", b: "two" }]);
  });

  it.each([2, undefined as unknown as number])("never touches what a newer LeafPeek keeps, by its format %s", async (format) => {
    store.fill({ a: "one" });
    store.held!.format = format;
    const loading = keeping.load();
    await settled();
    expect(state().state).toBe("newer");
    keeping.goOn("keep nothing");
    await loading;
    folder.put("a", "new");
    await step(60_000);
    await keeping.last();
    expect([state().state, folder.files.size, store.save.mock.calls.length, store.held!.format]).toEqual(["off", 1, 0, format]);
  });

  it("goes on without a store that does not open, and says why", async () => {
    keeping = make(() => Promise.reject(new DOMException("The user denied permission", "SecurityError")));
    await keeping.load();
    expect(state()).toMatchObject({ state: "off", why: "The user denied permission. LeafPeek has changed nothing of what was kept before. Reload the page to try again" });
    folder.put("a", "one");
    await step(60_000);
    expect(await keeping.last()).toBeNull();
  });

  it("keeps nothing when the folder takes only a part of it: that part must not replace the whole", async () => {
    store.fill({ a: "one", b: "two" });
    const { take } = folder, whole = take.getMockImplementation()!;
    take.mockImplementationOnce(whole).mockImplementationOnce(() => { throw new Error("no memory"); });
    await keeping.load();
    expect([folder.files.size, told.map(({ state }) => state)]).toEqual([0, ["off"]]); // and "b" is not called damaged
    await step(60_000);
    expect([state().state, state().why, store.all()]).toEqual(["off", "no memory. LeafPeek has changed nothing of what was kept before. Reload the page to try again", { a: "one", b: "two" }]);
  });

  it("keeps nothing when the browser stops answering while the files are read, and does not call them damaged", async () => {
    store.fill({ a: "one", b: "two" });
    store.read = async () => { throw new Silent(); };
    await keeping.load();
    await step(60_000);
    expect([state().state, state().lost, state().why, store.all()]).toEqual(["off", [], expect.stringContaining("LeafPeek has changed nothing"), { a: "one", b: "two" }]);
  });

  it("names no file as damaged when the browser ends the connection while they are read", async () => {
    store.fill({ a: "one", b: "two", c: "three" });
    const { read } = store, before = store.all(), over = new DOMException("The database connection is closing.", "InvalidStateError");
    store.read = async (path, size, take) => {
      if (path === "a") return read(path, size, take);
      store.list = async () => { throw over; };
      throw new DOMException("Internal error.", "UnknownError"); // and `lost()` does not tell of it yet
    };
    await keeping.load();
    await step(60_000);
    expect([told.map(({ state, lost }) => [state, lost]), state().why]).toEqual([[["off", []]], "The database connection is closing. LeafPeek has changed nothing of what was kept before. Reload the page to try again"]);
    expect([folder.files.size, store.save.mock.calls.length, store.all()]).toEqual([0, 0, before]);
  });

  it("puts nothing back that somebody deletes while it is read, and asks nothing about it", async () => {
    store.fill({ a: "one", b: "two" });
    const read = store.read;
    store.read = async (path, size, take) => { if (path === "b") [store.gone, store.unreadable] = ["deleted", new Set(["b"])]; return read(path, size, take); };
    await keeping.load();
    expect(state()).toMatchObject({ state: "off", why: "the browser has deleted what was kept, or lost it" });
    expect([told.length, folder.all(), store.close.mock.calls.length]).toEqual([1, {}, 1]);
    folder.put("c", "three");
    await step(5000);
    expect([await keeping.last(), store.save.mock.calls.length]).toEqual([null, 0]);
  });

  it("puts nothing back that somebody deletes while the player is asked", async () => {
    store.fill({ a: "one", b: "two" });
    store.files.delete("b");
    const loading = keeping.load();
    await settled();
    expect(state().state).toBe("damaged");
    store.gone = "deleted";
    keeping.goOn("without the lost files");
    await loading;
    expect([state().state, folder.all()]).toEqual(["off", {}]);
  });

  it.each(["list", "paths"] as const)("keeps nothing when the store opens but its %s cannot be read, and leaves what is there as it is", async (what) => {
    store.fill({ a: "one" });
    vi.spyOn(store, what).mockRejectedValue(new Error("the disk does not answer"));
    await keeping.load();
    folder.put("b", "new");
    await step(60_000);
    expect(await keeping.last()).toBeNull();
    expect([state().state, state().why, store.save.mock.calls.length, store.all()]).toEqual(["off", "the disk does not answer. LeafPeek has changed nothing of what was kept before. Reload the page to try again", 0, { a: "one" }]);
  });
});

describe("saving", () => {
  beforeEach(async () => { await keeping.load(); });

  it("saves what changed, takes away what is gone, and lists everything", async () => {
    folder.put("a", "one");
    folder.put("b", "two");
    await step(1);
    folder.put("b", "TWO");
    folder.files.delete("a");
    folder.put("c", "three");
    await step(1000);
    expect([...store.save.mock.lastCall![0].keys()]).toEqual(["b", "c"]);
    expect([store.all(), state().savedAt]).toEqual([{ b: "TWO", c: "three" }, now]);
    expect(store.held).toEqual({ format: 1, savedAt: now, files: new Map([["b", 3], ["c", 5]]) });
  });

  it("gives each save another time than the one before it, also when the computer's clock went back", async () => {
    folder.put("a", "one");
    await step(1);
    const first = state().savedAt;
    folder.put("a", "two");
    keeping.soon(); // in the same millisecond
    await settled();
    expect([store.held!.savedAt, state().savedAt, store.all()]).toEqual([first! + 1, first! + 1, { a: "two" }]);
  });

  it.each(["walk", "read"] as const)("lets whoever runs LeafPeek know when it breaks over a save, by its %s, and does not call the save a failed one", async (call) => {
    folder.put("a", "one");
    const broke = new Broke("a.rs:1:2", ""), told_before = told.length;
    now += 1000;
    for (const save of [() => keeping.look(), () => keeping.soon()]) {
      vi.spyOn(folder, call).mockImplementationOnce(() => { throw broke; });
      expect(save).toThrow(broke);
    }
    vi.spyOn(folder, call).mockImplementationOnce(() => { throw broke; });
    await expect(keeping.last()).rejects.toBe(broke);
    expect([told.length, keeping.on, store.save.mock.calls.length]).toEqual([told_before, true, 0]);
    expect([await keeping.last(), store.all()]).toEqual([null, { a: "one" }]);
  });

  it("never the logs", async () => {
    folder.put("logs/core.log", "Somebody");
    await step(1000);
    expect(store.save).not.toHaveBeenCalled();
    folder.put("a", "one");
    await step(1000);
    expect([store.all(), [...store.held!.files.keys()], state().files]).toEqual([{ a: "one" }, ["a"], 1]);
  });

  it("at most once a second, and with a pause of ten times what the last one took", async () => {
    folder.put("a", "1");
    await step(1);
    folder.put("a", "2");
    await step(500);
    expect(store.all()).toEqual({ a: "1" });
    store.waits = true;
    await step(500);
    folder.put("a", "3");
    await step(300); // one is under way
    expect(store.save).toHaveBeenCalledTimes(2);
    store.waits = false;
    store.settle();
    await settled();
    expect(store.all()).toEqual({ a: "2" }); // the copy was taken when it began
    await step(2600); // 2.9 seconds after its beginning
    expect(store.save).toHaveBeenCalledTimes(2);
    await step(100);
    expect(store.all()).toEqual({ a: "3" });
  });

  it("a computer that slept for an hour in the middle of a save stops the saving for 30 seconds, and not for ten hours", async () => {
    folder.put("a", "1");
    store.waits = true;
    await step(1);
    await step(29_999);
    expect(state().state).toBe("on");
    folder.put("a", "2");
    await step(3_570_001);
    expect(state()).toMatchObject({ state: "failing", why: "the browser has not finished the last save", savedAt: null });
    store.waits = false;
    store.settle();
    await settled();
    expect(state()).toMatchObject({ state: "on", why: null });
    await step(29_999);
    expect(store.all()).toEqual({ a: "1" });
    await step(1);
    expect(store.all()).toEqual({ a: "2" });
  });

  it("a file that changes once more in the very millisecond of the look, and keeps its size, is not missed", async () => {
    folder.put("a", "1");
    await step(0);
    folder.put("a", "2");
    await step(1000);
    expect(store.all()).toEqual({ a: "2" });
  });

  it("a file that takes the name of another one with the same size and time is not missed", async () => {
    store.fill({ now: "BBBB", old: "AAAA" });
    await keeping.load(); // both are put back in the same millisecond
    const [one, other] = folder.walk().files;
    expect([one!.size, one!.changed]).toEqual([other!.size, other!.changed]);
    folder.files.delete("old");
    folder.move("now", "old");
    await step(5000);
    expect(store.all()).toEqual({ old: "BBBB" });
  });

  it("a save that failed is said, tried again after 10 seconds with all that changed, and then forgotten", async () => {
    folder.put("a", "one");
    store.refuses = new DOMException("Failed to write blobs", "DataError");
    await step(1);
    expect(state()).toMatchObject({ state: "failing", why: "Failed to write blobs", savedAt: null });
    folder.put("b", "two");
    store.refuses = null;
    await step(9999);
    expect(store.save).toHaveBeenCalledOnce();
    await step(1);
    expect([store.all(), state().state, state().why]).toEqual([{ a: "one", b: "two" }, "on", null]);
  });

  const NO_ROOM = "there is no more room for this site: the disk is nearly full, or the browser allows no more";
  it.each([
    ["no room, without words", new DOMException("", "QuotaExceededError"), NO_ROOM],
    ["no room, with words", new DOMException("The current transaction exceeded its quota limitations.", "QuotaExceededError"), NO_ROOM],
    ["a value or key too large, as Chromium 159 says it", new DOMException("The serialized keys and/or value are too large (size=140000035 bytes, max=133169152 bytes).", "UnknownError"), FILE_TOO_LARGE],
    ["a value too large, as Firefox 159 says it", new DOMException("IDBObjectStore.put: The structured clone is too large (size=2000000048 bytes, max=1092616192 bytes).", "UnknownError"), FILE_TOO_LARGE],
    ["anything else, with words", new DOMException("Internal error committing transaction.", "UnknownError"), "Internal error committing transaction."],
    ["anything else, without words", new DOMException("", "UnknownError"), "the browser gave no reason (UnknownError)"],
    ["nothing at all", null, "the browser gave no reason"],
  ])("a save that the browser refuses says why in plain words: %s", async (_, error, why) => {
    store.save.mockRejectedValueOnce(error);
    folder.put("a", "one");
    await step(1);
    expect(state()).toMatchObject({ state: "failing", why });
    expect(await keeping.last()).toBeNull(); // the next try works
    expect([state().state, state().why, store.all()]).toEqual(["on", null, { a: "one" }]);
  });

  it.each([["is made after all", null, { state: "on", why: null }], ["fails after all", new DOMException("", "QuotaExceededError"), { state: "failing", why: NO_ROOM }]])(
    "a save without an answer for 30 seconds is told, and when it %s, that is told instead", async (_, refuses, then) => {
      folder.put("a", "one");
      store.waits = true;
      await step(1);
      await step(29_999);
      expect(state().state).toBe("on");
      await step(1);
      expect(state()).toMatchObject({ state: "failing", why: "the browser has not finished the last save" });
      store.refuses = refuses;
      store.settle();
      await settled();
      expect(state()).toMatchObject(then);
      expect([store.save.mock.calls.length, store.all()]).toEqual([1, refuses ? {} : { a: "one" }]);
    });

  it("a folder that cannot be read is a save that failed", async () => {
    folder.put("a", "one");
    folder.read.mockImplementationOnce(() => { throw new Error("ENOENT"); });
    await step(1);
    expect(state()).toMatchObject({ state: "failing", why: "ENOENT" });
    await step(10_000);
    expect(store.all()).toEqual({ a: "one" });
  });

  it.each([["bytes", (n: number) => folder.files.set("big", { data: { length: MOST_KEPT.bytes + n } as Uint8Array, changed: now, version: 99, made: 99, parts: [] })],
    ["files", (n: number) => { for (let one = 0; one < MOST_KEPT.files + n; one++) folder.put(`f${one}`, ""); }]] as const)("too many %s: nothing more is saved until it is less", async (what, fill) => {
    folder.put("a", "one");
    await step(1);
    fill(1);
    await step(1000);
    expect(state().state).toBe("full");
    expect(state()[what]).toBeGreaterThan(MOST_KEPT[what]);
    expect(store.all()).toEqual({ a: "one" });
    expect(await keeping.last()).toMatch(/as much as LeafPeek keeps/);
    for (const path of [...folder.files.keys()]) if (path !== "a") folder.files.delete(path);
    folder.put("a", "two");
    await step(1000);
    expect([state().state, store.all()]).toEqual(["on", { a: "two" }]);
  });

});

describe("a store that has no room any more", () => {
  const DB = "plugin-data/market_analyzer/scans.sqlite3", SETTINGS = "settings/core.yaml", MB = 1_000_000;
  const RECORDS = [{ what: "databases", plugin: "market_analyzer" }];
  const lies = () => store.bytesOf(DB);
  /** Records of three parts, each full of one letter. */
  const records = (letters: string, last = PART) => Uint8Array.from([...letters].flatMap((letter, n) => Array<number>(n === letters.length - 1 ? last : PART).fill(letter.charCodeAt(0))));
  const letters = (data = lies()) => data && [...Array(Math.ceil(data.length / PART)).keys()].map((n) => String.fromCharCode(data[n * PART])).join("");

  /** Another large file takes the rest: only 18 parts and 100 bytes are left for the records and the settings. It holds nothing but zeros, and is made only where it is read. */
  const LARGE = 180 * MB - 18 * PART - 100;
  const start = async () => {
    await keeping.load();
    folder.write(DB, records("a".repeat(17)));
    folder.put(SETTINGS, "one");
    folder.files.set("large", { data: { length: LARGE, slice: (from: number, to: number) => new Uint8Array(to - from) } as Uint8Array, changed: now, version: 1, made: 1, parts: [] });
    await step(1);
    expect(state()).toMatchObject({ state: "on", heldBack: [] });
  };

  it("is held back by itself and stays as it was last, whole; all else is saved, and it comes back by itself with everything", async () => {
    await start();
    folder.write(DB, records(`b${"a".repeat(18)}`)); // one part has other bytes, and two are new
    folder.put(SETTINGS, "two");
    await step(1000);
    expect(state()).toMatchObject({ state: "on", heldBack: RECORDS });
    expect([letters(), store.held!.files.get(DB), text(store.bytesOf(SETTINGS))]).toEqual(["a".repeat(17), 17 * PART, "two"]);
    expect(folder.holdBack).toHaveBeenLastCalledWith([[DB, 17 * PART]]);

    // It goes on changing, and nothing is saved for that
    const saves = store.save.mock.calls.length;
    folder.write(DB, records(`bc${"a".repeat(18)}`));
    await step(1000);
    expect([store.save.mock.calls.length, folder.holdBack.mock.calls.length]).toEqual([saves, 1]);

    folder.files.delete("large");
    await step(1000);
    expect(letters()).toBe(`bc${"a".repeat(18)}`);
    expect(state()).toMatchObject({ state: "on", heldBack: [], bytes: 20 * PART + 3 });
    // Only what had changed since its own last save was given
    const [changed] = store.save.mock.calls.at(-1)!;
    expect([...changed.get(DB)!.parts.keys()]).toEqual([0, 1, 17, 18, 19]);
    expect(folder.holdBack).toHaveBeenLastCalledWith([]);
  });

  it("the last save of LeafPeek says that all is well, since the player knows what is held back", async () => {
    await start();
    folder.write(DB, records("b".repeat(20)));
    folder.put(SETTINGS, "three");
    expect(await keeping.last()).toBeNull();
    expect([letters(), text(store.bytesOf(SETTINGS))]).toEqual(["a".repeat(17), "three"]);
  });

  it("is saved whole when another program has the files meanwhile, whose numbers say nothing of its last save", async () => {
    await start();
    folder.write(DB, records("b".repeat(20)));
    await step(1000);
    const large = folder.files.get("large")!;
    folder.files.delete("large");
    folder.anew();
    folder.files.set("large", large);
    folder.put(SETTINGS, "two");
    await step(1000); // a save of the new program, with the records still held back
    expect([letters(), text(store.bytesOf(SETTINGS)), folder.holdBack.mock.calls.length]).toEqual(["a".repeat(17), "two", 2]);
    folder.files.delete("large");
    await step(1000);
    expect([letters(), state().heldBack]).toEqual(["b".repeat(20), []]);
  });

  it("a new one that never had room is not listed, and nothing is damaged at the next visit", async () => {
    await start();
    const other = "plugin-data/debugger/new.sqlite3";
    folder.write(other, records("c".repeat(20)));
    folder.put(SETTINGS, "two");
    await step(1000);
    expect([store.held!.files.has(other), store.bytesOf(other), text(store.bytesOf(SETTINGS))]).toEqual([false, undefined, "two"]);
    expect(folder.holdBack).toHaveBeenLastCalledWith([[other, null]]);
    expect(state().heldBack).toEqual([{ what: "databases", plugin: "debugger" }]);
  });

  it("stays when LeafPeek deletes it in memory together with one that grew, as with a damaged one that is put aside", async () => {
    await start();
    const aside = "plugin-data/market_analyzer/scans-damaged.sqlite3";
    folder.move(DB, aside);
    folder.write(DB, records("n".repeat(3)));
    folder.put(SETTINGS, "two");
    await step(1000);
    expect([letters(), store.bytesOf(aside), text(store.bytesOf(SETTINGS))]).toEqual(["a".repeat(17), undefined, "two"]);
    folder.files.delete("large");
    await step(1000);
    expect([letters(), letters(store.bytesOf(aside))]).toEqual(["nnn", "a".repeat(17)]);
  });

  it("is held back from the first save of the next visit on, when it was over the limit already", async () => {
    await start();
    folder.write(DB, records("b".repeat(20)));
    folder.put(SETTINGS, "two");
    await step(1000);
    keeping.close();
    // The next visit begins with what is kept, to which another file was added meanwhile, as by an older LeafPeek that let more in
    const next = new MadeUpFolder(() => now), more = 5 * PART;
    store.files.set("added", new Uint8Array(more));
    store.held = { ...store.held!, files: new Map([...store.held!.files, ["added", more]]) };
    next.files.set("large", folder.files.get("large")!);
    [folder, store.close] = [next, vi.fn()];
    const read = store.read;
    store.read = async (path, size, take) => { if (path !== "large") return read(path, size, take); take(0, new Uint8Array(1)); return true; };
    const took = folder.take;
    folder.take = vi.fn((path: string, size: number, at: number, given: Uint8Array) => { if (path !== "large") took(path, size, at, given); else folder.files.set("large", { data: { length: LARGE } as Uint8Array, changed: now, version: 1, made: 1, parts: [] }); });
    keeping = make();
    await keeping.load();
    expect(state()).toMatchObject({ state: "on", heldBack: [], lost: [] });
    folder.write(DB, records("c".repeat(18)));
    folder.put(SETTINGS, "three");
    await step(1000);
    expect([letters(), text(store.bytesOf(SETTINGS)), state().heldBack]).toEqual(["a".repeat(17), "three", RECORDS]);
  });

  it("is listed with the size that lies there, when the last save of it seemed to have failed", async () => {
    await start();
    folder.write(DB, records("b".repeat(18)));
    const { save } = store, other = store;
    store.save = vi.fn(async (...given: Parameters<typeof save>) => { await save(...given); throw new Error("the connection was lost"); });
    await step(1000);
    expect(state().state).toBe("failing");
    [store.save, store.gone] = [save, "closed"];
    find.mockImplementation(async () => { other.gone = null; return other; });
    await step(1);
    folder.write(DB, records("c".repeat(20)));
    folder.put(SETTINGS, "two");
    await step(10_000);
    expect([state().state, state().heldBack, letters(), store.held!.files.get(DB), text(store.bytesOf(SETTINGS))]).toEqual(["on", RECORDS, "b".repeat(18), 18 * PART, "two"]);
  });

  it("a session that ends meanwhile is in the list at the next visit, also where the list passes 1 MB", async () => {
    await start();
    const LIST = "plugin-data/progression_tracker/sessions.jsonl", FULL = "plugin-data/progression_tracker/sessions-1.jsonl", CURRENT = "plugin-data/progression_tracker/current.json";
    folder.write(DB, records("b".repeat(20)));
    folder.write(LIST, new Uint8Array(999_900).fill(65));
    folder.put(CURRENT, "it runs");
    await step(1000);
    expect([state().heldBack, text(store.bytesOf(CURRENT))]).toEqual([RECORDS, "it runs"]);
    // As the Tracker does it: the full list gets a number, the line begins a new one, and then the session's own file goes
    folder.write(FULL, new Uint8Array(999_900).fill(65));
    folder.write(LIST, new Uint8Array(400).fill(66));
    folder.files.delete(CURRENT);
    await step(1000);
    expect([state().heldBack, ...[FULL, LIST].map((path) => [store.held!.files.get(path), store.bytesOf(path)!.at(-1)]), store.bytesOf(CURRENT)]).toEqual([RECORDS, [999_900, 65], [400, 66], undefined]);
  });

  it("a save that failed while it was held back loses nothing of it", async () => {
    await start();
    folder.write(DB, records("b".repeat(20)));
    folder.put(SETTINGS, "between");
    await step(1000);
    expect(state().heldBack).toEqual(RECORDS);
    folder.put(SETTINGS, "two");
    store.refuses = new Error("not now");
    await step(1000);
    expect(state()).toMatchObject({ state: "failing", heldBack: [] }); // whoever hears of it would say that everything else is saved
    store.refuses = null;
    folder.files.delete("large");
    await step(10_000);
    expect([letters(), text(store.bytesOf(SETTINGS)), state().state]).toEqual(["b".repeat(20), "two", "on"]);
  });
});

describe("a store whose connection the browser has ended", () => {
  const TAKEN_AWAY = "the browser has deleted what was kept, or lost it";
  /** Another connection to what the first one holds. */
  let other: MadeUpStore;
  beforeEach(async () => {
    await keeping.load();
    folder.put("a", "one");
    folder.put("b", "two");
    await step(1);
    other = new MadeUpStore();
    [other.held, other.files] = [store.held, store.files];
    folder.put("a", "ONE");
  });
  /** How often `lost()` said that it is deleted. The pair deletes the other copy when it says so (pair.ts). */
  let deletionsHeard: number;
  beforeEach(() => {
    deletionsHeard = 0;
    store.lost = () => { if (store.gone === "deleted") deletionsHeard++; return store.gone; };
  });
  const lose = (how: "closed" | "deleted") => { [store.gone, store.refuses] = [how, new Error("The database connection is closing.")]; };

  it("goes on through another one when the newest save still lies there, as after one write that failed", async () => {
    store.refuses = new Error("Internal error committing transaction."); // it can come before the end of the connection is told
    await step(1000);
    expect(state()).toMatchObject({ state: "failing", why: "Internal error committing transaction." });
    lose("closed");
    find.mockResolvedValue(other);
    await step(1000);
    await step(9000);
    expect([state().state, other.all(), [...other.save.mock.lastCall![0].keys()]]).toEqual(["on", { a: "ONE", b: "two" }, ["a"]]);
    expect(find).toHaveBeenCalledOnce();
  });

  it.each([["there is none any more", () => null], ["it holds nothing", () => new MadeUpStore()],
    ["it holds an older save", () => { other.held = { ...other.held!, savedAt: 7 }; return other; }]])("writes nothing back when %s, since the player may have cleared the site's data", async (_, found) => {
    lose("closed");
    const there = found();
    find.mockResolvedValue(there);
    await step(1000);
    expect(state()).toMatchObject({ state: "off", why: TAKEN_AWAY });
    await step(60_000);
    expect(await keeping.last()).toBeNull();
    expect(store.save).toHaveBeenCalledOnce();
    if (there) expect([there.save.mock.calls.length, there.close.mock.calls.length]).toEqual([0, 1]);
  });

  it.each(["closed", "deleted"] as const)("notices at the next look that it is %s, though no file has changed and no save is due", async (how) => {
    await step(1000);
    expect(store.save).toHaveBeenCalledTimes(2);
    lose(how);
    await step(1);
    expect(state()).toMatchObject({ state: "off", why: TAKEN_AWAY });
  });

  it("does not even look when it was told of the deleting", async () => {
    lose("deleted");
    find.mockResolvedValue(other);
    await step(1000);
    expect([state().state, state().why, find.mock.calls.length, other.save.mock.calls.length]).toEqual(["off", TAKEN_AWAY, 0, 0]);
  });

  it("writes everything anew when the save that failed is there all the same", async () => {
    store.refuses = new Error("the connection was lost");
    await step(1000);
    const tried = now;
    lose("closed");
    other.held = { format: 1, savedAt: tried, files: new Map([["a", 3], ["b", 3]]) };
    find.mockResolvedValue(other);
    await step(1);
    expect(state()).toMatchObject({ state: "failing", savedAt: tried });
    folder.files.delete("b");
    await step(10_000);
    expect([state().state, other.all()]).toEqual(["on", { a: "ONE" }]);
  });

  it("goes on with whichever of the saves that failed is there, and takes away a file that only that one knew", async () => {
    folder.put("c", "new");
    store.refuses = new Error("the connection was lost");
    await step(1000);
    const first = now;
    await step(10_000); // tried again, in vain
    lose("closed");
    other.files.set("c", bytes("new"));
    other.held = { format: 1, savedAt: first, files: new Map([["a", 3], ["b", 3], ["c", 3]]) };
    find.mockResolvedValue(other);
    folder.files.delete("c");
    await step(1);
    expect(state()).toMatchObject({ state: "failing", savedAt: first });
    await step(10_000);
    expect([state().state, other.all(), [...other.held.files.keys()]]).toEqual(["on", { a: "ONE", b: "two" }, ["a", "b"]]);
  });

  it("does not take a save that failed for the newest once a later one was made", async () => {
    const REFUSED = store.refuses = new Error("the disk is full");
    await step(1000);
    const failed = now;
    expect(state().why).toBe(REFUSED.message);
    store.refuses = null;
    await step(10_000);
    expect(state()).toMatchObject({ state: "on", savedAt: now });
    lose("closed");
    other.held = { ...other.held!, savedAt: failed };
    find.mockResolvedValue(other);
    await step(1000);
    expect(state()).toMatchObject({ state: "off", why: TAKEN_AWAY });
  });

  it("closes the lost one when it has another in its place", async () => {
    lose("closed");
    find.mockResolvedValue(other);
    await step(1000);
    expect([store.close.mock.calls.length, other.close.mock.calls.length, state().state]).toEqual([1, 0, "on"]);
  });

  const FINDS: [string, () => MadeUpStore | null][] = [["holds the newest save", () => other], ["holds an older one", () => { other.held = { ...other.held!, savedAt: 7 }; return other; }], ["is not there", () => null]];
  it.each(FINDS)(
    "gives up when it is deleted while the search goes on, though the one that is found %s, and passes that on", async (_, found) => {
      lose("closed");
      const there = found();
      find.mockImplementation(async () => { store.gone = "deleted"; return there; });
      await step(1000);
      expect(state()).toMatchObject({ state: "off", why: TAKEN_AWAY });
      await step(60_000);
      expect([other.save.mock.calls.length, other.close.mock.calls.length]).toEqual([0, there ? 1 : 0]);
      expect(deletionsHeard).toBeGreaterThan(0);
    });

  it("looks again after 10 seconds when the browser does not open it", async () => {
    lose("closed");
    find.mockRejectedValueOnce(new Error("Internal error opening backing store")).mockResolvedValue(other);
    await step(1000);
    expect(state()).toMatchObject({ state: "failing", why: "Internal error opening backing store" });
    await step(9999);
    expect(find).toHaveBeenCalledOnce();
    await step(1);
    await step(0);
    expect([state().state, other.all()]).toEqual(["on", { a: "ONE", b: "two" }]);
  });

  it.each([["by itself", () => undefined], ["by a look whose search is still under way", () => { now += 1000; keeping.look(); }]])("the last save says that nothing is kept any more when that is found out only %s, also when it is asked again", async (_, look) => {
    lose("closed");
    look();
    expect(await keeping.last()).toBe(TAKEN_AWAY);
    expect(state().state).toBe("off");
    expect(await keeping.last()).toBe(TAKEN_AWAY);
  });

  it("the last save says nothing when somebody has deleted all, before it or in the middle of it, and writes nothing back", async () => {
    lose("deleted");
    expect([await keeping.last(), state().state, await keeping.last(), store.save.mock.calls.length]).toEqual([null, "off", null, 1]);
  });

  it.each(["before anybody has looked", "after a look"])("the last save waits until the other copy is deleted too, %s: the reader ends after it, and would cut that off", async (when) => {
    let done: () => void = () => undefined;
    store.cleared = () => new Promise((end) => (done = end));
    lose("deleted");
    if (when === "after a look") await step(1);
    const over = vi.fn(), last = keeping.last().then(over);
    await settled();
    expect(over).not.toHaveBeenCalled();
    done();
    await last;
    expect(state().state).toBe("off");
  });

  it("nor when that happens while it saves", async () => {
    store.save.mockImplementationOnce(async () => { lose("deleted"); throw store.refuses; });
    expect([await keeping.last(), state().state, await keeping.last(), find.mock.calls.length]).toEqual([null, "off", null, 0]);
  });

  it("the last save finds it too", async () => {
    lose("closed");
    find.mockRejectedValueOnce(new Error("Internal error opening backing store")).mockResolvedValue(other);
    expect(await keeping.last()).toBe("Internal error opening backing store");
    expect(await keeping.last()).toBeNull();
    expect(other.all()).toEqual({ a: "ONE", b: "two" });
  });
});

describe("the last save", () => {
  beforeEach(async () => { await keeping.load(); });

  it("is made whether it is due or not, after the one under way", async () => {
    folder.put("a", "1");
    store.waits = true;
    keeping.look();
    now += 1;
    folder.put("a", "2");
    const last = keeping.last();
    await settled();
    expect(store.save).toHaveBeenCalledTimes(1); // two at once could end in the wrong order
    store.waits = false;
    store.settle();
    expect(await last).toBeNull();
    expect(store.all()).toEqual({ a: "2" });
  });

  it("says why it could not be made, and can be asked again at once", async () => {
    folder.put("a", "1");
    store.refuses = new Error("the disk is full");
    expect(await keeping.last()).toBe("the disk is full");
    store.refuses = null;
    expect(await keeping.last()).toBeNull();
    expect(store.all()).toEqual({ a: "1" });
  });
});

it("saves once when a copy is behind, though no file has changed", async () => {
  store.fill({ a: "one" });
  await keeping.load();
  store.isBehind = true;
  store.save.mockImplementationOnce(async (_changed, _gone, list) => { [store.isBehind, store.held] = [false, list]; });
  await step(1);
  await step(5000);
  expect([store.save.mock.calls.length, store.save.mock.lastCall![0].size, state().state, [...store.held!.files.keys()]]).toEqual([1, 0, "on", ["a"]]);
});

/** Bytes of which no two parts are alike. */
const large = (seed: number, size = 100_000) => new Uint8Array(size).map((_, at) => (Math.imul(at + 1, 2_654_435_761) >>> 24) ^ (Math.imul((at >> 12) + seed, 40_503) >>> 8));
/** With this part changed. */
const other = (data: Uint8Array, number: number) => data.map((byte, at) => (Math.floor(at / PART) === number ? byte ^ 255 : byte));
const sums = (files: Iterable<[string, Uint8Array]>) => Object.fromEntries([...files].sort(([one], [two]) => (one < two ? -1 : 1)).map(([path, data]) => [path, `${data.length} ${createHash("sha256").update(data).digest("hex").slice(0, 12)}`]));
const inFolder = () => sums([...folder.files].map(([path, { data }]) => [path, data]));
/** What a store holds, which must be what its list says. */
const lies = (one: MadeUpStore) => {
  const paths = [...new Set([...one.files.keys(), ...one.parts.keys()])];
  expect([...one.held!.files].sort()).toEqual(paths.map((path) => [path, one.bytesOf(path)!.length]).sort());
  return sums(paths.map((path) => [path, one.bytesOf(path)!]));
};
/** What the last save was given: of each file its parts, or "all". */
const given = (one: MadeUpStore) => Object.fromEntries([...one.save.mock.lastCall![0]].map(([path, { parts, all }]) => [path, all ? "all" : [...parts.keys()]]));
const DATABASE = "plugin-data/a/scans.sqlite3";

describe("a large file", () => {
  beforeEach(async () => {
    await keeping.load();
    folder.write(DATABASE, large(1));
    folder.write("b", large(2));
    await step(1000);
  });
  const change = () => folder.write(DATABASE, other(folder.files.get(DATABASE)!.data, 7));

  it("goes with the parts that have changed alone, each with memory of its own, and one that is written with the same bytes does not go", async () => {
    expect([given(store), lies(store)]).toEqual([{ [DATABASE]: "all", b: "all" }, inFolder()]);
    folder.write("b", large(2));
    await step(1000);
    expect(store.save).toHaveBeenCalledOnce();
    change();
    await step(1000);
    expect([given(store), lies(store)]).toEqual([{ [DATABASE]: [7] }, inFolder()]);
    for (const data of store.save.mock.lastCall![0].get(DATABASE)!.parts.values()) expect(data.buffer.byteLength).toBe(PART);
  });

  // The store waits, so the change comes while it writes.
  it.each([
    ["a part changes again", change, { [DATABASE]: [7] }],
    ["it is cut at the end of a part", () => folder.write(DATABASE, folder.files.get(DATABASE)!.data.slice(0, 20 * PART)), { [DATABASE]: [] }],
    ["another one is deleted", () => void folder.files.delete("b"), {}],
  ])("when %s while it is saved, that save has what was there at its beginning, and the next one the change", async (_, then, next) => {
    change();
    store.waits = true;
    await step(1000);
    const taken = inFolder();
    then();
    store.waits = false;
    store.settle();
    await settled();
    expect([lies(store), given(store)]).toEqual([taken, { [DATABASE]: [7] }]);
    await step(1000);
    expect([lies(store), given(store)]).toEqual([inFolder(), next]);
  });

  const cutAndDelete = () => {
    folder.write(DATABASE, folder.files.get(DATABASE)!.data.slice(0, 20 * PART));
    folder.files.delete("b");
  };
  it("a cut and a deletion whose save is refused come with the next try, and so does a change after it", async () => {
    cutAndDelete();
    store.refuses = new Error("no");
    const before = lies(store);
    await step(1000);
    expect([state().state, lies(store)]).toEqual(["failing", before]);
    change();
    store.refuses = null;
    await step(10_000);
    expect([lies(store), given(store), store.save.mock.lastCall![1]]).toEqual([inFolder(), { [DATABASE]: [7] }, ["b"]]);
  });

  it("everything is written whole when the refused save lies there all the same", async () => {
    cutAndDelete();
    const there = new MadeUpStore();
    store.refuses = new Error("the connection was lost");
    await step(1000);
    [store.gone, there.held, there.parts] = ["closed", { format: 1, savedAt: now, files: new Map([[DATABASE, 20 * PART]]) }, new Map([[DATABASE, new Map(cut(large(3, 20 * PART)).parts)]])];
    find.mockResolvedValue(there);
    await step(1);
    await step(10_000);
    expect([state().state, given(there), lies(there)]).toEqual(["on", { [DATABASE]: "all" }, inFolder()]);
  });

  it("is written whole for another program, also when that came while a save waited", async () => {
    folder.anew();
    await step(1000);
    expect(given(store)).toEqual({ [DATABASE]: "all", b: "all" });
    change();
    store.waits = true;
    await step(1000);
    expect(given(store)).toEqual({ [DATABASE]: [7] });
    folder.anew();
    change(); // it has the first bytes again, and a number that is lower than that of the save
    store.waits = false;
    store.settle();
    await settled();
    await step(1000);
    expect([given(store), lies(store)]).toEqual([{ [DATABASE]: "all", b: "all" }, inFolder()]);
    change();
    await step(1000);
    expect([given(store), lies(store)]).toEqual([{ [DATABASE]: [7] }, inFolder()]);
  });

  it("is written whole when it was a small one at the last save, and when it becomes one", async () => {
    folder.write("b", large(2, IN_ONE));
    await step(1000);
    expect([given(store), [...store.files.keys()]]).toEqual([{ b: "all" }, ["b"]]);
    folder.write("b", large(2, IN_ONE + 1));
    await step(1000);
    expect([given(store), lies(store), store.files.size]).toEqual([{ b: "all" }, inFolder(), 0]);
  });
});

describe("with two copies", () => {
  let places: Place[];
  const copies = () => places.map((place) => place.there!);
  const pair = () => new Pair(places, { clock: () => now, after: () => () => undefined, warn: () => undefined });
  /** As version 0.4 left them: each file is one value. */
  const asOneValue = (files: Record<string, Uint8Array>) => places.forEach((place) => {
    place.holds(3, {});
    for (const [path, data] of Object.entries(files)) {
      place.there!.files.set(path, data);
      place.there!.held!.files.set(path, data.length);
    }
  });
  const begin = async () => {
    const both = pair();
    keeping = new Keeping({ open: (into) => both.open(into), find: () => both.find() }, folder, 1, (one) => told.push(one), () => now, () => now);
    await keeping.load();
  };
  beforeEach(() => { places = [new Place(), new Place()]; });

  it.each([
    ["a part changes again", () => folder.write(DATABASE, other(folder.files.get(DATABASE)!.data, 9))],
    ["it is cut at the end of a part", () => folder.write(DATABASE, folder.files.get(DATABASE)!.data.slice(0, 20 * PART))],
    ["another one is deleted", () => void folder.files.delete("b")],
  ])("when %s between the first copy and the second, both get what was there at the beginning, and then the change", async (_, then) => {
    await begin();
    folder.write(DATABASE, large(1));
    folder.write("b", large(2));
    await step(1000);
    const [first, second] = copies();
    folder.write(DATABASE, other(large(1), 7));
    [first.waits, second.waits] = [true, true];
    await step(1000);
    const taken = inFolder();
    first.settle();
    await settled();
    expect([first.save.mock.calls.length, second.save.mock.calls.length]).toEqual([2, 2]);
    then();
    second.settle();
    await settled();
    expect([lies(first), lies(second), given(first), given(second)]).toEqual([taken, taken, { [DATABASE]: [7] }, { [DATABASE]: [7] }]);
    [first.waits, second.waits] = [false, false];
    await step(1000);
    expect([lies(first), lies(second)]).toEqual([inFolder(), inFolder()]);
  });

  it.each([["first", 0], ["second", 1]])("a file that is one value in both gets into parts in both, though the %s one refuses it at first", async (_, which) => {
    asOneValue({ [DATABASE]: large(1), small: large(2, 10) });
    await begin();
    folder.write(DATABASE, other(large(1), 7));
    const refusing = copies()[which], old = lies(refusing);
    refusing.refuses = new Error("no");
    await step(1000);
    expect([state().state, lies(copies()[1 - which]), lies(refusing), [...refusing.files.keys()]]).toEqual(["on", inFolder(), old, [DATABASE, "small"]]);
    refusing.refuses = null;
    await step(60_000);
    expect(given(refusing)).toMatchObject({ [DATABASE]: "all" });
    for (const copy of copies()) expect([lies(copy), [...copy.files.keys()]]).toEqual([inFolder(), ["small"]]);
    folder.write(DATABASE, large(1));
    await step(1000);
    for (const copy of copies()) expect([lies(copy), given(copy)]).toEqual([inFolder(), { [DATABASE]: [7] }]);
  });

  it.each([["one value of version 0.4", 100_000], ["a small file that grows", 1000]])("with one copy alone, %s is written whole again after the copy refused it", async (_, size) => {
    places = [new Place()];
    asOneValue({ [DATABASE]: large(1, size) });
    await begin();
    folder.write(DATABASE, other(large(1), 7));
    const [copy] = copies();
    copy.refuses = new Error("no");
    await step(1000);
    expect([state().state, [...copy.files.keys()]]).toEqual(["failing", [DATABASE]]);
    copy.refuses = null;
    await step(10_000);
    expect([state().state, given(copy), lies(copy), copy.files.size]).toEqual(["on", { [DATABASE]: "all" }, inFolder(), 0]);
  });

  describe("the first one's files go into the folder while it is looked at", () => {
    /** How often each copy was asked for a file. */
    let reads: Mock<Store["read"]>[];
    const holds = (first: [number, Record<string, string>], second: [number, Record<string, string>]) => {
      reads = [first, second].map(([count, files], n) => {
        const there = places[n].holds(count, files), read = vi.fn(there.read);
        there.read = read;
        return read;
      });
    };
    const seen = () => [state().state, folder.all(), ...reads.map((read) => read.mock.calls.length)];

    it("and are not read again, when that one is taken", async () => {
      holds([7, { a: "one", b: "two" }], [7, { a: "one", b: "two" }]);
      await begin();
      expect(seen()).toEqual(["on", { a: "one", b: "two" }, 2, 2]);
      await step(1000);
      expect(copies().map(({ save }) => save.mock.calls.length)).toEqual([0, 0]); // nor saved anew
      folder.put("a", "ONE");
      await step(1000);
      for (const copy of copies()) expect([given(copy), copy.all()]).toEqual([{ a: "all" }, { a: "ONE", b: "two" }]);
    });

    it.each([["the first", 7], ["the second", 8]])("and count as kept when %s one is taken: a store that is over its limit already stays whole in both copies when a setting changes", async (_, count) => {
      // More files of a plugin from a file than all such plugins may have by now. Were they new ones, they would be held back with nothing kept, and deleted
      const files = { "settings/core.yaml": "one", ...Object.fromEntries(Array.from({ length: 201 }, (_, n) => [`loaded/a/data/${n}`, "x"])) };
      holds([7, files], [count, files]);
      await begin();
      expect(state()).toMatchObject({ state: "on", files: 1 }); // without the 201 of a plugin from a file
      folder.put("settings/core.yaml", "two");
      expect(await keeping.last()).toBeNull(); // so many files take more turns than a step waits for
      expect(state()).toMatchObject({ state: "on", heldBack: [], files: 1 });
      for (const copy of copies()) expect(copy.all()).toEqual({ ...files, "settings/core.yaml": "two" });
      expect(given(copies()[count - 7])).toEqual({ "settings/core.yaml": "all" }); // the other one gets all when it was behind
    });

    it("and are out of it again when the second one is newer, also a file that only the first one has", async () => {
      holds([7, { a: "old", gone: "x" }], [8, { a: "new" }]);
      await begin();
      expect(seen()).toEqual(["on", { a: "new" }, 2, 2]);
    });

    it("and are out of it again when the second one is newer and has the same files with the same sizes", async () => {
      holds([7, { a: "old", b: "two" }], [8, { a: "new", b: "TWO" }]);
      await begin();
      expect(seen()).toEqual(["on", { a: "new", b: "TWO" }, 2, 4]); // no size tells that the files are others
    });

    it("and are out of it again when the second one stands in for the damaged first one", async () => {
      holds([8, { a: "new", b: "two", c: "three" }], [7, { a: "old", b: "two" }]);
      copies()[0].files.set("b", bytes("t"));
      await begin();
      expect(seen()).toEqual(["on", { a: "old", b: "two" }, 2, 4]);
    });

    it("and a damaged one of them is not there, when the player is asked", async () => {
      holds([8, { a: "one", b: "two", c: "three" }], [5, { a: "old" }]);
      copies()[0].files.set("b", bytes("t"));
      const beginning = begin();
      await settled();
      expect([...seen(), state().lost]).toEqual(["damaged", { a: "one", c: "three" }, 4, 1, ["b"]]); // "a" is not read again
      keeping.goOn("without the lost files");
      await beginning;
      expect([state().state, folder.all()]).toEqual(["on", { a: "one", c: "three" }]);
    });

    it.each([[true], [false]])("piece by piece: one of more than 1 MB with a later part of the right length (%s) counts only when all of it came", async (right) => {
      const size = 1_500_000; // the real store gives 1 MB at once, so part 300 comes with its second piece
      holds([7, { a: "one" }], [7, { a: "one" }]);
      for (const copy of copies()) {
        copy.parts.set(DATABASE, new Map(cut(large(1, size)).parts));
        copy.held!.files.set(DATABASE, size);
        if (!right) copy.parts.get(DATABASE)!.set(300, new Uint8Array(5));
      }
      const beginning = begin();
      await settled();
      expect(folder.take.mock.calls.some(([path, , at]) => path === DATABASE && at === 0)).toBe(true); // its beginning had come
      expect([state().state, state().lost, folder.files.has(DATABASE), folder.files.has("a")]).toEqual(right ? ["on", [], true, true] : ["damaged", [DATABASE], false, true]);
      if (right) expect([lies(copies()[0]), reads[0].mock.calls.length]).toEqual([inFolder(), 2]);
      keeping.goOn("without the lost files");
      await beginning;
      expect(folder.files.has(DATABASE)).toBe(right);
    });

    it("and are read once more when the folder did not take one of them, which says nothing about the copy", async () => {
      holds([8, { a: "new", b: "two" }], [7, { a: "old", b: "two" }]);
      const { take } = folder;
      let refuses = true;
      folder.take = vi.fn((path, size, at, data) => {
        if (path === "b" && refuses) {
          refuses = false;
          throw new Error("not now");
        }
        take(path, size, at, data);
      });
      await begin();
      expect(seen()).toEqual(["on", { a: "new", b: "two" }, 4, 2]);
    });

    it("and none of them stays when they are from a newer LeafPeek", async () => {
      holds([7, { a: "one" }], [7, { a: "one" }]);
      for (const copy of copies()) copy.held!.format = 2;
      const beginning = begin();
      await settled();
      expect([state().state, folder.all()]).toEqual(["newer", {}]);
      keeping.goOn("keep nothing");
      await beginning;
      expect([state().state, folder.all()]).toEqual(["off", {}]);
    });

    it("and none of them stays when the browser ends the connection in the middle", async () => {
      holds([7, { a: "one", b: "two" }], [7, { a: "one", b: "two" }]);
      const [first] = copies();
      reads[0].mockImplementation(async (path, _, take) => {
        if (path === "a") take(0, bytes("one"));
        else first.gone = "closed";
        return path === "a" || Promise.reject(new Error("a read"));
      });
      await begin();
      expect([state().state, state().lost, folder.all()]).toEqual(["off", [], {}]);
      expect(state().why).toContain("The database connection is closing");
    });

    it("and none of them stays when the folder does not take one, which is told as its error and not as damage", async () => {
      holds([7, { a: "one", b: "two" }], [7, { a: "one", b: "two" }]);
      const { take } = folder;
      folder.take = vi.fn((path, size, at, data) => {
        if (path === "b") throw new Error("the folder is full");
        take(path, size, at, data);
      });
      await begin();
      expect([state().state, state().lost, folder.all()]).toEqual(["off", [], {}]);
      expect(state().why).toContain("the folder is full");
      expect(copies().map(({ save }) => save.mock.calls.length)).toEqual([0, 0]);
    });
  });
});

describe("a last part of a wrong length", () => {
  let before: Record<string, string>;
  beforeEach(() => {
    store.fill({ a: "one", c: "three" });
    store.parts.set(DATABASE, new Map(cut(large(1)).parts));
    store.held!.files.set(DATABASE, 100_000);
    before = lies(store);
    store.parts.get(DATABASE)!.set(24, new Uint8Array(5));
  });
  const load = async () => {
    const loading = keeping.load();
    await settled();
    expect([state().state, state().lost, folder.all(), store.save.mock.calls.length]).toEqual(["damaged", [DATABASE], { a: "one", c: "three" }, 0]);
    expect(folder.take.mock.calls.some(([path]) => path === DATABASE)).toBe(true); // pieces of it had come
    expect(folder.letGo).toHaveBeenCalled();
    return loading;
  };

  it("takes only that file away when the player goes on without it", async () => {
    const loading = load();
    await settled();
    keeping.goOn("without the lost files");
    await loading;
    await step(1);
    expect([state().state, lies(store)]).toEqual(["on", { a: before.a, c: before.c }]);
  });

  it("leaves the folder empty and the store as it is when the player keeps nothing", async () => {
    const loading = load();
    await settled();
    keeping.goOn("keep nothing");
    await loading;
    await step(60_000);
    expect([state().state, folder.files.size, store.save.mock.calls.length, store.parts.get(DATABASE)!.size, store.files.size]).toEqual(["off", 0, 0, 25, 2]);
  });

  it("leaves an empty folder when the browser stops answering in the middle of the file", async () => {
    const { read } = store;
    store.read = async (path, size, take) => {
      if (path !== DATABASE) return read(path, size, take);
      take(0, large(1).subarray(0, PART));
      throw new Silent();
    };
    await keeping.load();
    expect([state().state, folder.files.size, folder.clear.mock.calls.length]).toEqual(["off", 0, 1]);
  });
});
