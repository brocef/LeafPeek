// @vitest-environment node
// What of LeafPeek's folder is kept, and when (src/reader/keeping.ts), with a made-up folder, store and clock. tests/browser/store.test.mjs has the real store.
import { beforeEach, describe, expect, it, type Mock, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { type Folder, Keeping, MOST_KEPT } from "../../src/reader/keeping.js";
import type { Keeping as Told } from "../../src/reader/messages.js";
import { Silent } from "../../src/reader/silent.js";
import type { List, Store } from "../../src/reader/store.js";
import { bytes, MadeUpStore, text } from "./made-up-store.js";


/** Milliseconds, for the clock and the date alike. */
let now: number;

class MadeUpFolder implements Folder {
  readonly files = new Map<string, { data: Uint8Array; changed: number }>();
  walk = () => [...this.files].map(([path, { data, changed }]) => ({ path, size: data.length, changed }));
  read = vi.fn((path: string) => this.files.get(path)!.data.slice());
  write = vi.fn((path: string, data: Uint8Array) => void this.files.set(path, { data, changed: now }));
  put(path: string, what: string): void { this.write(path, bytes(what)); }
  all = () => Object.fromEntries([...this.files].map(([path, { data }]) => [path, text(data)]));
}

let folder: MadeUpFolder, store: MadeUpStore, told: Told[], keeping: Keeping;
const state = () => told.at(-1)!;
const settled = async () => { for (let turn = 0; turn < 20; turn++) await Promise.resolve(); };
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
  [now, folder, store, told] = [1_000_000, new MadeUpFolder(), new MadeUpStore(), []];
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
    expect(state()).toEqual({ state: "on", why: null, lost: [], empty: true, files: 0, bytes: 0, savedAt: null });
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
    now += 1;
    keeping = make(); // the same, where the folder's clock has moved on before the first look
    folder.write.mockImplementation((path, data) => void folder.files.set(path, { data, changed: now - 1 }));
    await keeping.load();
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
      expect([done.mock.calls.length, folder.all(), store.save.mock.calls.length, store.all()]).toEqual([0, {}, 0, before]);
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
    folder.write.mockImplementationOnce((path, data) => void folder.files.set(path, { data, changed: now })).mockImplementationOnce(() => { throw new Error("no memory"); });
    await keeping.load();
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

  it("puts nothing back that somebody deletes while it is read, and asks nothing about it", async () => {
    store.fill({ a: "one", b: "two" });
    const read = store.read;
    store.read = async (path) => { if (path === "b") [store.gone, store.unreadable] = ["deleted", new Set(["b"])]; return read(path); };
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

  const NO_ROOM = "there is no more room for this site: the disk is nearly full, or the browser allows no more", TOO_LARGE = "a file is too large for this browser";
  it.each([
    ["no room, without words", new DOMException("", "QuotaExceededError"), NO_ROOM],
    ["no room, with words", new DOMException("The current transaction exceeded its quota limitations.", "QuotaExceededError"), NO_ROOM],
    ["a value or key too large, as Chromium 159 says it", new DOMException("The serialized keys and/or value are too large (size=140000035 bytes, max=133169152 bytes).", "UnknownError"), TOO_LARGE],
    ["a value too large, as Firefox 159 says it", new DOMException("IDBObjectStore.put: The structured clone is too large (size=2000000048 bytes, max=1092616192 bytes).", "UnknownError"), TOO_LARGE],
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

  it.each([["bytes", (n: number) => folder.files.set("big", { data: { length: MOST_KEPT.bytes + n } as Uint8Array, changed: now })],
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
  folder.write.mockImplementation((path, data) => void folder.files.set(path, { data, changed: now - 1 }));
  await keeping.load();
  store.isBehind = true;
  store.save.mockImplementationOnce(async (_changed, _gone, list) => { [store.isBehind, store.held] = [false, list]; });
  await step(1);
  await step(5000);
  expect([store.save.mock.calls.length, store.save.mock.lastCall![0].size, state().state, [...store.held!.files.keys()]]).toEqual([1, 0, "on", ["a"]]);
});
