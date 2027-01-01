// @vitest-environment node
// One store made of two copies (src/reader/pair.ts), with made-up copies. tests/browser/store.test.mjs has the real ones, in a browser that is killed.
import { beforeEach, describe, expect, it, vi } from "vitest";
import { type Answer, Keeping } from "../../src/reader/keeping.js";
import type { Keeping as Told } from "../../src/reader/messages.js";
import { Pair } from "../../src/reader/pair.js";
import { type After, Silent } from "../../src/reader/silent.js";
import { type Changed, cut, IN_ONE, type List, PART, type Store, wholeOf } from "../../src/reader/store.js";
import { MadeUpFolder } from "./made-up-folder.js";
import { bytes, MadeUpStore, Place, settled, text } from "./made-up-store.js";

const listOf = (files: Record<string, string>, savedAt = 100): List => ({ format: 1, savedAt, files: new Map(Object.entries(files).map(([path, what]) => [path, what.length])) });
const map = (files: Record<string, string>) => new Map(Object.entries(files).map(([path, what]) => [path, cut(bytes(what))]));
/** The bytes of one of the small files here, however long it is. */
const read = async (store: Store, path: string) => {
  const pieces: number[] = [];
  await store.read(path, (await store.list())!.files.get(path)!, (_, piece) => void pieces.push(...piece));
  return Uint8Array.from(pieces);
};

/** The time limits that run, each with its milliseconds. */
let limits: Map<() => void, number>;
const after: After = (milliseconds, call) => { limits.set(call, milliseconds); return () => void limits.delete(call); };
/** All of them are over. */
const tooLate = async () => { for (const call of [...limits.keys()]) { limits.delete(call); call(); } await settled(); };
const never = () => new Promise<never>(() => undefined);

let first: Place, second: Place, pair: Pair, now: number, warn: ReturnType<typeof vi.fn<(line: string) => void>>;
beforeEach(() => {
  [first, second, now, warn] = [new Place(), new Place(), 0, vi.fn<(line: string) => void>()];
  limits = new Map();
  pair = new Pair([first, second], { clock: () => now, after, warn });
});
const held = async (store: Store) => ({ at: (await store.list())?.savedAt, paths: (await store.paths()).sort() });

describe("what is taken at the start", () => {
  it("nothing, when both are empty", async () => {
    const store = await pair.open();
    expect([await store.list(), await store.paths(), store.behind()]).toEqual([null, [], false]);
  });

  it.each([[7, 8], [8, 7]])("the one with the higher count, of %i and %i, whatever the clock said", async (one, two) => {
    first.holds(one, { a: "1" }).held!.savedAt = 100 - one;
    second.holds(two, { a: "2" }).held!.savedAt = 100 - two;
    const store = await pair.open();
    expect([(await store.list())!.count, store.behind()]).toEqual([8, true]);
  });

  it("the first of two that are alike, and none is behind", async () => {
    first.holds(7, { a: "one" });
    second.holds(7, { a: "one" });
    const store = await pair.open();
    vi.spyOn(second.there!, "read");
    await read(store, "a");
    expect([store.behind(), vi.mocked(second.there!.read).mock.calls.length]).toEqual([false, 0]);
  });

  const HARMS: [string, (there: MadeUpStore) => void][] = [["lacks a file", (there) => void there.files.delete("b")], ["has a file cut short", (there) => void there.files.set("b", bytes("t"))],
    ["has a file that cannot be read", (there) => void there.unreadable.add("b")], ["has a file that is not listed", (there) => void there.files.set("c", bytes("?"))]];
  it.each(HARMS)("the other one, when the newest %s and the other is whole and one save behind at most", async (_, harm) => {
    for (const behind of [0, 1]) {
      harm(first.holds(8, { a: "new", b: "two" }));
      second.holds(8 - behind, { a: "old", b: "two" });
      const store = await new Pair([first, second], { clock: () => now, after, warn }).open();
      expect([await held(store), store.behind()]).toEqual([{ at: 8 - behind, paths: ["a", "b"] }, true]);
    }
  });

  it("the damaged newest, when the other is older than one save, or is of another format: the player is asked", async () => {
    first.holds(8, { a: "new", b: "two" }).files.delete("b");
    second.holds(6, { a: "old", b: "two" });
    expect(await held(await pair.open())).toEqual({ at: 8, paths: ["a"] });
    first.there!.held!.format = 2;
    second.there!.held!.count = 7;
    expect(await held(await new Pair([first, second], { clock: () => now, after, warn }).open())).toEqual({ at: 8, paths: ["a"] });
  });

  it("whichever holds something, when the other is empty, also when that is damaged and has no list", async () => {
    second.holds(3, { a: "one" });
    expect(await held(await pair.open())).toEqual({ at: 3, paths: ["a"] });
    second.there!.held = null;
    expect(await held(await new Pair([first, second], { clock: () => now, after, warn }).open())).toEqual({ at: undefined, paths: ["a"] });
  });

  it("an empty save that is the newest: what was deleted does not come back out of the other one", async () => {
    first.holds(9, {});
    second.holds(8, { a: "one" });
    const store = await pair.open();
    expect(await held(store)).toEqual({ at: 9, paths: [] });
    await store.save(new Map(), [], listOf({}));
    expect(second.there!.all()).toEqual({});
  });

  it("changes nothing", async () => {
    first.holds(8, { a: "new" });
    second.holds(3, { a: "old" });
    await pair.open();
    expect([first.there!.save.mock.calls.length, second.there!.save.mock.calls.length]).toEqual([0, 0]);
  });

  it("the first alone in a browser that refuses buckets, also when it is empty: where no second one is there, it cannot hold anything", async () => {
    second.open.mockRejectedValue(new Error("buckets are refused"));
    const store = await pair.open();
    expect(second.find).toHaveBeenCalledOnce();
    await store.save(map({ a: "one" }), [], listOf({ a: "one" }));
    expect([first.there!.all(), store.behind(), warn.mock.calls.length]).toEqual([{ a: "one" }, false, 1]);
  });

  it("the first alone, when the second does not open; but nothing when the first is empty then and the second is there, or nobody knows", async () => {
    second.open.mockRejectedValue(new Error("the bucket does not open"));
    const there = second.holds(3, { a: "all" });
    await expect(pair.open()).rejects.toThrow("the bucket does not open");
    expect(there.close).toHaveBeenCalledOnce();
    second.find.mockRejectedValueOnce(new Error("nor can it be looked for"));
    await expect(pair.open()).rejects.toThrow("the bucket does not open");
    first.holds(3, { a: "one" });
    const store = await pair.open();
    await store.save(map({ a: "ONE" }), [], listOf({ a: "ONE" }));
    expect([first.there!.all(), store.behind(), warn.mock.calls.length]).toEqual([{ a: "ONE" }, false, 1]);
  });

  const UNREACHED: [string, () => void, () => Promise<void>][] = [["does not open", () => void second.open.mockRejectedValueOnce(new Error("the bucket does not open")), settled],
    ["gives no answer", () => void second.open.mockImplementationOnce(never), () => tooLate()]];
  it.each(UNREACHED)("what the player saw last, also after the second one had gone ahead and then %s for one visit", async (_, fail, wait) => {
    first.holds(3, { a: "old" });
    second.holds(8, { a: "lost to the player" });
    fail();
    const opening = pair.open();
    await settled();
    await wait();
    const store = await opening;
    await store.save(map({ a: "seen last" }), [], listOf({ a: "seen last" }));
    const next = await new Pair([first, second], { clock: () => now, after, warn }).open();
    expect([await read(next, "a"), next.behind()]).toEqual([bytes("seen last"), true]);
    await next.save(new Map(), [], listOf({ a: "seen last" }));
    expect([second.there!.all(), first.there!.held!.count === second.there!.held!.count]).toEqual([{ a: "seen last" }, true]);
  });

  it("nothing, when the first does not open or its list cannot be read: it may be the newest", async () => {
    second.holds(3, { a: "one" });
    first.open.mockRejectedValueOnce(new Error("the database does not open"));
    await expect(pair.open()).rejects.toThrow("the database does not open");
    first.holds(4, { a: "new" }).list = async () => { throw new Error("the list cannot be read"); };
    await expect(pair.open()).rejects.toThrow("the list cannot be read");
  });

  it("nothing, when the browser ends the first one's connection while it is looked at: it is not damaged, and the older second one must not stand in", async () => {
    const newest = first.holds(8, { a: "new" });
    second.holds(7, { a: "old" });
    newest.read = async () => { newest.gone = "closed"; throw new DOMException("The database connection is closing.", "InvalidStateError"); };
    await expect(pair.open()).rejects.toThrow("The database connection is closing.");
    expect([newest.close, second.there!.close].map((close) => close.mock.calls.length > 0)).toEqual([true, false]); // the second was not opened yet
  });

  it("the only one, where a browser has no second storage", async () => {
    first.holds(3, { a: "one" });
    const store = await new Pair([first], { after }).open();
    await store.save(map({ a: "ONE" }), [], listOf({ a: "ONE" }));
    expect([first.there!.all(), store.behind(), store.lost()]).toEqual([{ a: "ONE" }, false, null]);
    first.there = null;
    expect(await new Pair([first], { after }).find()).toBeNull();
  });
});

describe("a list without a count, from the version that knew one copy only", () => {
  /** As that version left it in the first place. */
  const old = (savedAt: number, files: Record<string, string>) => {
    const there = first.holds(0, files);
    there.held = { format: 1, savedAt, files: there.held!.files };
    return there;
  };

  it("is taken over whole, and the second copy is written before anything else", async () => {
    const there = old(50, { a: "one", b: "two" }), store = await pair.open();
    expect([await held(store), store.behind()]).toEqual([{ at: 50, paths: ["a", "b"] }, true]);
    there.waits = true;
    void store.save(new Map(), [], listOf({ a: "one", b: "two" }));
    await settled();
    expect([second.there!.all(), there.save.mock.calls.length]).toEqual([{ a: "one", b: "two" }, 1]);
    there.settle();
    await settled();
    expect([there.held!.count, second.there!.held!.count, store.behind()]).toEqual([1, 1, false]);
  });

  it("is the newer one when it was saved later: a tab with the old version has saved after the new one", async () => {
    old(51, { a: "seen last" });
    second.holds(9, { a: "older" }).held!.savedAt = 50;
    const store = await pair.open();
    expect([await read(store, "a"), store.behind()]).toEqual([bytes("seen last"), true]);
    await store.save(new Map(), [], listOf({ a: "seen last" }));
    expect([second.there!.all(), first.there!.held!.count, second.there!.held!.count]).toEqual([{ a: "seen last" }, 10, 10]);
  });

  it.each([["at the same time", 50, 50], ["at no time that it says", undefined, 50], ["before one that says no time", 50, undefined]])("is the newer one when it was saved %s: only a tab with the old version writes such a list", async (_, one, two) => {
    old(0, { a: "seen last" }).held!.savedAt = one as number;
    second.holds(9, { a: "older" }).held!.savedAt = two as number;
    expect(await read(await pair.open(), "a")).toEqual(bytes("seen last"));
  });

  it("is the older one when it was saved before: the first copy has refused every save of the new version", async () => {
    old(49, { a: "older" });
    second.holds(9, { a: "seen last" }).held!.savedAt = 50;
    const store = await pair.open();
    expect([await read(store, "a"), store.behind()]).toEqual([bytes("seen last"), true]);
  });

  it("is never replaced when it is the newer one and damaged: nobody knows how old the other is", async () => {
    old(51, { a: "seen last", b: "two" }).files.delete("b");
    second.holds(1, { a: "older" }).held!.savedAt = 50;
    expect(await held(await pair.open())).toEqual({ at: 51, paths: ["a"] });
  });

  it("wins over a second copy that is damaged and has no list", async () => {
    old(1, { a: "one" });
    second.holds(9, { a: "older" }).held = null;
    expect(await held(await pair.open())).toEqual({ at: 1, paths: ["a"] });
  });
});

describe("a page of the version with one copy, which deletes the first copy only and takes the page's mark", () => {
  /** All that such a page leaves, and what the page of today says of its mark. */
  const deleted = () => { [first.there, first.had] = [null, true]; };
  const start = (marked: boolean | undefined) => new Pair([first, second], { clock: () => now, after, warn, marked: async () => marked }).open();
  beforeEach(() => { second.holds(9, { a: "deleted" }); });

  it("has the second one deleted at the next start, which begins with nothing", async () => {
    deleted();
    const store = await start(false);
    expect([await store.list(), await store.paths(), store.behind(), second.there!.all(), first.had]).toEqual([null, [], false, {}, false]);
    expect(second.remove).toHaveBeenCalledOnce();
    await store.save(map({ a: "new" }), [], listOf({ a: "new" }));
    expect([first.there!.all(), second.there!.all()]).toEqual([{ a: "new" }, { a: "new" }]);
  });

  const MISSING: [string, boolean | undefined, () => void][] = [["the mark is there", true, deleted], ["nobody knows of a mark", undefined, deleted],
    ["the first copy holds something", false, () => { first.holds(8, { a: "older" }); first.had = true; }], ["the first copy is there and damaged", false, () => { first.holds(8, { a: "?" }).held = null; first.had = true; }],
    ["all of the first storage is gone, as after a damage: the mark reaches the disk only seconds after a save", false, () => { first.there = null; }]];
  it.each(MISSING)("is not suspected when %s: the second one is taken", async (_, marked, make) => {
    make();
    const store = await start(marked);
    expect([await read(store, "a"), second.remove.mock.calls.length]).toEqual([bytes("deleted"), 0]);
  });

  it("is told by the mark of that moment: it is asked for only once the first one was found empty, and at no other start", async () => {
    let marked = true;
    first.holds(9, { a: "deleted" }).held!.count = 9;
    first.had = true;
    const isMarked = vi.fn(async () => marked), begin = () => new Pair([first, second], { clock: () => now, after, warn, marked: isMarked }).open();
    expect(await read(await begin(), "a")).toEqual(bytes("deleted"));
    expect(isMarked).not.toHaveBeenCalled();
    first.open.mockImplementationOnce(async () => { // the old page is quicker than this opening
      deleted();
      marked = false;
      return (first.there = new MadeUpStore());
    });
    const store = await begin();
    expect([await store.paths(), second.there!.all(), isMarked.mock.calls.length]).toEqual([[], {}, 1]);
  });

  it.each([["fails", () => Promise.reject(new Error("no")), settled], ["gives no answer for 3 seconds", never, async () => { expect([...limits.values()]).toEqual([3_000]); await tooLate(); }]] as [string, () => Promise<never>, () => Promise<void>][])(
    "is not suspected when the page %s: the second one is taken", async (_, marked, wait) => {
      deleted();
      const opening = new Pair([first, second], { clock: () => now, after, warn, marked }).open();
      await settled();
      await wait();
      expect([await read(await opening, "a"), second.remove.mock.calls.length]).toEqual([bytes("deleted"), 0]);
    });

  it("is not suspected while a lost store is looked for", async () => {
    deleted();
    expect(await new Pair([first, second], { clock: () => now, after, warn, marked: async () => false }).find().then((store) => read(store!, "a"))).toEqual(bytes("deleted"));
  });

  it.each([["does not say whether the first one held something", () => void first.remembers.mockRejectedValue(new Error("no")), "taken"], ["refuses to delete the second one", () => void second.remove.mockRejectedValue(new Error("no")), "fails"]])(
    "when the browser %s: nothing else is deleted", async (_, fail, then) => {
      deleted();
      fail();
      const opening = start(false);
      if (then === "fails") await expect(opening).rejects.toThrow("no"); // and at the next start it is tried again
      else expect(await read(await opening, "a")).toEqual(bytes("deleted"));
      expect([second.there!.all(), first.had]).toEqual([{ a: "deleted" }, true]);
    });

  it.each([true, false, undefined])("leaves nothing that the first copy remembers once neither holds anything (the mark: %s)", async (marked) => {
    [first.there, second.there, first.had] = [null, null, true]; // as after a deletion that broke off near its end
    const store = await start(marked);
    expect([first.had, first.remove.mock.calls.length, second.remove.mock.calls.length, await store.paths()]).toEqual([false, 0, 0, []]);
  });

  it("begins all the same when the browser refuses to forget that", async () => {
    [first.there, second.there, first.had] = [null, null, true];
    first.forget.mockRejectedValue(new Error("no"));
    expect(await (await start(false)).list()).toBeNull();
  });

  it.each([["the second one holds something", () => undefined], ["the second one does not say what it holds", () => { second.there!.list = async () => { throw new Error("no"); }; }]])("goes on being remembered while %s", async (_, make) => {
    deleted();
    make();
    await start(true).catch(() => undefined);
    expect([first.had, first.forget.mock.calls.length]).toEqual([true, 0]);
  });

  it("can be told since the first copy remembers its first save, once, and only when that was confirmed", async () => {
    const store = await start(true), one = first.there!;
    expect(first.had).toBe(false); // the first one held nothing yet
    one.refuses = new Error("no room");
    await store.save(map({ a: "1" }), [], listOf({ a: "1" }));
    expect(first.had).toBe(false);
    [one.refuses, now] = [null, 60_000];
    await store.save(map({ a: "2" }), [], listOf({ a: "2" }));
    await store.save(map({ a: "3" }), [], listOf({ a: "3" }));
    expect([first.had, first.remember.mock.calls.length, second.remember.mock.calls.length]).toEqual([true, 1, 0]);
  });

  it("does without that when the browser refuses it: the save counts", async () => {
    first.remember.mockRejectedValue(new Error("no"));
    const store = await start(true);
    await store.save(map({ a: "1" }), [], listOf({ a: "1" }));
    now = 60_000;
    expect([warn.mock.calls.length, store.behind()]).toEqual([0, false]); // the first copy counts as written too
  });
});

describe("a question that the browser never answers", () => {
  const QUESTIONS: [string, number, (place: Place) => void][] = [["the opening", 10, (place) => void place.open.mockImplementation(never)], ["the list", 10, (place) => void (place.there!.list = never)],
    ["the paths", 10, (place) => void (place.there!.paths = never)], ["a file", 30, (place) => void (place.there!.read = never)]]; // a file can be large
  const result = (opening: Promise<Store>) => {
    const seen = vi.fn();
    opening.then(() => seen("opened"), seen);
    return seen;
  };
  beforeEach(() => {
    first.holds(7, { a: "one", b: "two" });
    second.holds(7, { a: "one", b: "two" });
  });

  it.each(QUESTIONS)("of the second copy, here %s, costs %i seconds once, and then it goes on with the first", async (_, seconds, hush) => {
    hush(second);
    const opening = pair.open(), seen = result(opening), { there } = second;
    await settled();
    expect([seen.mock.calls.length, [...limits.values()]]).toEqual([0, [seconds * 1000]]);
    await tooLate();
    expect([seen.mock.calls, limits.size, warn.mock.lastCall]).toEqual([[["opened"]], 0, [expect.stringContaining(`no answer for ${seconds} seconds`)]]);
    const store = await opening;
    await store.save(map({ a: "ONE" }), [], listOf({ a: "ONE", b: "two" }));
    expect([first.there!.all(), there!.save.mock.calls.length, store.behind()]).toEqual([{ a: "ONE", b: "two" }, 0, false]);
  });

  it.each(QUESTIONS)("of the first copy, here %s, is a failure after %i seconds: it may be the newest", async (_, _seconds, hush) => {
    hush(first);
    const seen = result(pair.open());
    await settled();
    expect(seen).not.toHaveBeenCalled();
    await tooLate();
    expect([seen.mock.calls, limits.size]).toEqual([[[expect.any(Silent)]], 0]);
  });

  it("of the second one is a failure when the first is empty", async () => {
    first.there = null;
    second.open.mockImplementation(never);
    const seen = result(pair.open());
    await settled();
    await tooLate();
    expect(seen).toHaveBeenCalledWith(expect.any(Silent));
  });

  it.each([["first", () => first], ["second", () => second]] as const)("closes a store of the %s copy that comes late, and does not use it", async (_, which) => {
    let arrive: (store: Store) => void = () => undefined;
    const { there } = which();
    which().open.mockReturnValue(new Promise<Store>((done) => (arrive = done)));
    const seen = result(pair.open());
    await settled();
    await tooLate();
    expect(seen).toHaveBeenCalledOnce();
    expect(there!.close).not.toHaveBeenCalled();
    arrive(there!);
    await settled();
    expect([there!.close.mock.calls.length, there!.save.mock.calls.length, seen.mock.calls.length]).toEqual([1, 0, 1]);
  });

  it("ends the search for a lost store too, and one copy alone has the same limit", async () => {
    first.find.mockImplementation(never);
    for (const one of [pair, new Pair([first], { after })]) {
      const seen = vi.fn();
      one.find().catch(seen);
      await settled();
      await tooLate();
      expect(seen).toHaveBeenCalledWith(expect.any(Silent));
    }
  });

  it("costs its time once, also when it comes after the opening: a store that was silent is not asked again", async () => {
    const store = await pair.open(), seen = vi.fn();
    first.there!.read = vi.fn(never);
    store.read("a", 3, () => undefined).catch(seen);
    await settled();
    await tooLate();
    await store.read("b", 3, () => undefined).catch(seen);
    expect([seen.mock.calls, vi.mocked(first.there!.read).mock.calls.length, limits.size]).toEqual([[[expect.any(Silent)], [expect.any(Silent)]], 1, 0]);
  });

  it("does not end a save: no other write may begin beside it", async () => {
    const store = await pair.open(), seen = vi.fn();
    first.there!.waits = true;
    void store.save(map({ a: "ONE" }), [], listOf({ a: "ONE", b: "two" })).finally(seen);
    await settled();
    await tooLate();
    expect([seen.mock.calls.length, second.there!.save.mock.calls.length]).toEqual([0, 0]);
  });
});

describe("saving", () => {
  it("into one after the other, and it is done only when both have it", async () => {
    const store = await pair.open(), done = vi.fn(), [one, two] = [first.there!, second.there!];
    one.waits = two.waits = true;
    const saving = store.save(map({ a: "one" }), [], listOf({ a: "one" })).then(done);
    await settled();
    expect([one.save.mock.calls.length, two.save.mock.calls.length]).toEqual([1, 0]);
    one.settle();
    await settled();
    expect([one.all(), two.save.mock.calls.length, two.all(), done.mock.calls.length]).toEqual([{ a: "one" }, 1, {}, 0]);
    two.settle();
    await saving;
    expect([two.all(), one.held!.count, two.held!.count]).toEqual([{ a: "one" }, 1, 1]);
  });

  it("only what changed, and what is gone, with a count that grows", async () => {
    first.holds(7, { a: "one", b: "two" });
    second.holds(7, { a: "one", b: "two" });
    const store = await pair.open();
    await store.save(map({ b: "TWO" }), ["a"], listOf({ b: "TWO" }));
    for (const { there } of [first, second]) {
      expect([[...there!.save.mock.lastCall![0].keys()], there!.all(), there!.held!.count]).toEqual([["b"], { b: "TWO" }, 8]);
    }
  });

  it("first into the one that is behind, and whole: the only whole one must not be the one that is written", async () => {
    first.holds(8, { a: "one", b: "two" });
    second.holds(5, { a: "old", x: "gone since" });
    const store = await pair.open(), [one, two] = [first.there!, second.there!];
    one.waits = two.waits = true;
    const saving = store.save(map({ b: "TWO" }), [], listOf({ a: "one", b: "TWO" }));
    await settled();
    expect([one.save.mock.calls.length, two.save.mock.calls.length]).toEqual([0, 1]);
    two.settle();
    await settled();
    expect([two.all(), one.save.mock.calls.length, one.all()]).toEqual([{ a: "one", b: "TWO" }, 1, { a: "one", b: "two" }]);
    one.settle();
    await saving;
    expect([one.all(), one.held!.count, two.held!.count, store.behind()]).toEqual([{ a: "one", b: "TWO" }, 9, 9, false]);
  });

  it.each([["second", () => second, () => first], ["first", () => first, () => second]] as const)("goes on with the other one when the %s refuses, says so once, and tries it again after a minute", async (_, refusing, other) => {
    const store = await pair.open(), bad = refusing().there!, good = other().there!;
    bad.refuses = new Error("no room there");
    await store.save(map({ a: "1", b: "2" }), [], listOf({ a: "1", b: "2" }));
    expect([good.all(), bad.all(), store.behind()]).toEqual([{ a: "1", b: "2" }, {}, false]);
    now = 59_999;
    await store.save(map({ a: "3" }), [], listOf({ a: "3", b: "2" }));
    expect([bad.save.mock.calls.length, store.behind(), await held(store)]).toEqual([1, false, { at: 100, paths: ["a", "b"] }]);
    now = 60_000;
    expect(store.behind()).toBe(true);
    await store.save(new Map(), [], listOf({ a: "3", b: "2" }));
    expect([bad.save.mock.calls.length, store.behind()]).toEqual([2, false]);
    now = 120_000;
    bad.refuses = null;
    await store.save(new Map(), [], listOf({ a: "3", b: "2" }));
    expect([bad.all(), bad.held!.count === good.held!.count, warn.mock.calls]).toEqual([{ a: "3", b: "2" }, true, [[expect.stringContaining("no room there")]]]);
  });

  it("fails when both refuse, and the next one writes what changed into both", async () => {
    const store = await pair.open();
    first.there!.refuses = second.there!.refuses = new Error("the disk is full");
    await expect(store.save(map({ a: "one" }), [], listOf({ a: "one" }))).rejects.toThrow("the disk is full");
    first.there!.refuses = second.there!.refuses = null;
    await store.save(map({ a: "one" }), [], listOf({ a: "one" }));
    expect([first.there!.all(), second.there!.all()]).toEqual([{ a: "one" }, { a: "one" }]);
  });

  it("tells the first one's reason when both refuse, each for another", async () => {
    const store = await pair.open();
    [first.there!.refuses, second.there!.refuses] = [new Error("the disk is full"), new Error("the bucket is closed")];
    await expect(store.save(map({ a: "one" }), [], listOf({ a: "one" }))).rejects.toThrow("the disk is full");
  });

  it.each([["cannot be read", () => void first.there!.unreadable.add("a")], ["was cut short", () => void first.there!.files.set("a", bytes("o"))]])("never passes on a file that %s", async (_, harm) => {
    first.holds(8, { a: "one", b: "two" });
    const store = await pair.open();
    harm();
    await store.save(map({ b: "TWO" }), [], listOf({ a: "one", b: "TWO" }));
    expect([second.there!.all(), first.there!.held!.count]).toEqual([{}, 9]);
  });
});

describe("a copy that is behind while something is held back", () => {
  it("gets what is held back as it was kept last, and both get all of it once there is room", async () => {
    const told: Told[] = [], folder = new MadeUpFolder(() => now), A = "loaded/one/data/a", B = "loaded/one/data/b", OLD = new Uint8Array(IN_ONE + 5000).fill(1), NEW = OLD.slice().fill(2, 5000, 5001);
    const make = (its: MadeUpFolder) => new Keeping(new Pair([first, second], { clock: () => now, after, warn, format: 2 }), its, 2, (one) => told.push(one), () => now, () => 1000 + now);
    const both = (path: string) => [first, second].map(({ there }) => [there!.held!.files.get(path), there!.bytesOf(path)]);
    const ended = () => new Promise((settle) => setImmediate(settle)); // more files are read than `settled` waits for
    const keeping = make(folder), step = async (later: number) => { now += later; keeping.look(); await ended(); };
    await keeping.load();
    // All plugins from files have 200 files together
    for (let n = 0; n < 199; n++) folder.put(`loaded/two/data/${n}`, "x");
    folder.write(A, OLD);
    folder.put("settings", "one");
    await step(5000);
    expect(both(A)).toEqual([[OLD.length, OLD], [OLD.length, OLD]]);

    second.there!.refuses = new Error("not now");
    folder.write(A, NEW);
    folder.put(B, "new");
    folder.put("settings", "two");
    await step(5000);
    expect(told.at(-1)).toMatchObject({ state: "on", heldBack: [{ what: "from files", plugin: "one" }] });
    expect(both("settings").map(([, data]) => data)).toEqual([bytes("two"), bytes("one")]);

    second.there!.refuses = null;
    await step(60_000);
    expect(both("settings").map(([, data]) => data)).toEqual([bytes("two"), bytes("two")]);
    expect([both(A), both(B)]).toEqual([[[OLD.length, OLD], [OLD.length, OLD]], [[undefined, undefined], [undefined, undefined]]]);
    // The next visit finds all of it whole
    const next = new MadeUpFolder(() => now), later = make(next);
    await later.load();
    expect([told.at(-1)!.state, told.at(-1)!.lost, next.files.get(A)!.data]).toEqual(["on", [], OLD]);

    folder.files.delete("loaded/two/data/0");
    await step(60_000);
    expect([both(A), both(B).map(([, data]) => data)]).toEqual([[[NEW.length, NEW], [NEW.length, NEW]], [bytes("new"), bytes("new")]]);
  });
});

describe("a file that the good copy cannot give while the other one is behind", () => {
  const DATABASE = "plugin-data/market_analyzer/scans.sqlite3", SETTING = "settings/a.yaml", LARGE = new Uint8Array(IN_ONE + 5000).fill(1), PARTS = 18;
  let folder: MadeUpFolder, keeping: Keeping, told: Told[];
  const ended = async () => { for (let turn = 0; turn < 5; turn++) await new Promise((settle) => setImmediate(settle)); }; // more files are read than `settled` waits for
  const step = async (later = 5000) => { now += later; keeping.look(); await ended(); };
  const holdsAll = () => {
    for (const { there } of [first, second]) {
      expect([...there!.held!.files].sort()).toEqual([...folder.files].map(([path, { data }]) => [path, data.length]).sort());
      for (const [path, { data }] of folder.files) expect([path, there!.bytesOf(path)]).toEqual([path, data]);
    }
    expect(first.there!.held).toEqual(second.there!.held);
  };
  /** How many parts of the database the last save of the first copy had, and whether it was given as whole. */
  const given = () => { const file = first.there!.save.mock.lastCall![0].get(DATABASE); return file && [file.parts.size, file.all]; };
  beforeEach(async () => {
    [told, folder] = [[], new MadeUpFolder(() => now)];
    keeping = new Keeping(new Pair([first, second], { clock: () => now, after, warn, format: 2 }), folder, 2, (one) => told.push(one), () => now, () => 1000 + now);
    await keeping.load();
    folder.write(DATABASE, LARGE);
    for (const path of [SETTING, "b", "loaded/one/data/a"]) folder.put(path, "one");
    await step();
    second.there!.refuses = new Error("not now");
    folder.put("b", "two");
    await step();
    second.there!.refuses = null;
    told.length = 0;
  });

  it("comes out of LeafPeek's folder with the next save, and then the other copy is made whole", async () => {
    first.there!.parts.get(DATABASE)!.delete(3);
    first.there!.unreadable.add(SETTING);
    await step(60_000); // the first try finds both
    expect([second.there!.bytesOf("b"), first.there!.parts.get(DATABASE)!.size]).toEqual([bytes("one"), PARTS - 1]);
    await step();
    expect([first.there!.bytesOf(DATABASE), [...first.there!.save.mock.lastCall![0].keys()].sort(), given()]).toEqual([LARGE, [DATABASE, SETTING], [PARTS, true]]);
    await step(60_000);
    holdsAll();
    expect(told.every(({ state }) => state === "on")).toBe(true);
    // From here on a save has only what changed again
    const next = LARGE.slice().fill(2, 5000, 5001);
    folder.write(DATABASE, next);
    await step();
    expect([given(), [...first.there!.save.mock.lastCall![0].keys()]]).toEqual([[1, false], [DATABASE]]);
    holdsAll();
    const saves = first.there!.save.mock.calls.length;
    await step(60_000);
    expect(first.there!.save.mock.calls.length).toBe(saves);
  });

  it("comes with all its parts also when one of them changes in the very save that finds it", async () => {
    first.there!.parts.get(DATABASE)!.delete(3);
    folder.write(DATABASE, LARGE.slice().fill(2, 5000, 5001));
    await step(60_000);
    expect(given()).toEqual([1, false]);
    await step();
    expect(given()).toEqual([PARTS, true]);
    await step(60_000);
    holdsAll();
  });

  it("is still to come when the save that had it was refused", async () => {
    first.there!.parts.get(DATABASE)!.delete(3);
    await step(60_000);
    first.there!.refuses = new Error("no room");
    await step();
    first.there!.refuses = null;
    await step(10_000);
    expect(given()).toEqual([PARTS, true]);
    await step(60_000);
    holdsAll();
  });

  it("keeps nothing back once LeafPeek has deleted it, and is saved as any other when it comes back", async () => {
    first.there!.parts.get(DATABASE)!.delete(3);
    await step(60_000);
    folder.files.delete(DATABASE);
    await step();
    await step(60_000);
    holdsAll();
    folder.write(DATABASE, LARGE);
    await step();
    folder.write(DATABASE, LARGE.slice().fill(2, 5000, 5001));
    await step();
    expect(given()).toEqual([1, false]);
    holdsAll();
  });

  it("is never taken out of the folder while it is held back, since what is kept of it can be older", async () => {
    const A = "loaded/one/data/a", kept = () => [first, second].map(({ there }) => there!.bytesOf(A));
    first.there!.unreadable.add(A);
    for (let n = 0; n < 200; n++) folder.put(`loaded/one/data/${n}`, "x"); // all plugins from files have 200 files together
    folder.put(A, "new");
    folder.put("b", "three");
    for (const later of [60_000, 5000, 60_000, 5000]) await step(later);
    expect(told.at(-1)).toMatchObject({ state: "on", heldBack: [{ what: "from files", plugin: "one" }] });
    expect([kept(), second.there!.bytesOf("b"), first.there!.bytesOf("b")]).toEqual([[bytes("one"), bytes("one")], bytes("one"), bytes("three")]);
    for (let n = 0; n < 10; n++) folder.files.delete(`loaded/one/data/${n}`);
    await step(60_000);
    holdsAll();
  });

  it.each([["has ended the connection", "InvalidStateError", () => {
    const there = first.there!;
    there.read = async () => { there.gone = "closed"; throw new DOMException("The database connection is closing.", "InvalidStateError"); };
  }], ["is silent", "saved", () => void (first.there!.read = never)]])("is not one that is damaged when the browser %s", async (_, how, end) => {
    const store = await pair.open(), files = { ...listOf({ b: "TWO" }), files: new Map([...first.there!.held!.files, ["b", 3]]) };
    end();
    const saving = store.save(map({ b: "TWO" }), [], files).then(() => "saved", (error: Error) => error.name); // through a connection that has ended nothing is saved
    await settled();
    await tooLate();
    expect([await saving, [...store.unread()], second.there!.bytesOf("b"), first.there!.bytesOf("b")]).toEqual([how, [], bytes("one"), bytes(how === "saved" ? "TWO" : "two")]);
  });
});

describe("the newest copy is damaged, and the other one is older", () => {
  const DATABASE = "plugin-data/market_analyzer/scans.sqlite3", SETTING = "settings/a.yaml", LARGE = "x".repeat(IN_ONE + 5000), NEWER = "y".repeat(IN_ONE + 9000);
  const DELETED = "the browser has deleted what was kept, or lost it";
  const UNREADABLE = "the older copy could not be read. LeafPeek has changed nothing of what was kept before. Reload the page to try again";
  let folder: MadeUpFolder, keeping: Keeping, told: Told[], loading: Promise<void>;
  const ended = async () => { for (let turn = 0; turn < 10; turn++) await new Promise((settle) => setImmediate(settle)); }; // more files are read than `settled` waits for
  const step = async (later = 5000) => { now += later; keeping.look(); await ended(); };
  /** A visit that begins, up to where it goes on or asks. */
  const visit = async (format = 2) => {
    [told, folder, limits] = [[], new MadeUpFolder(() => now), new Map()];
    keeping = new Keeping(new Pair([first, second], { clock: () => now, after, warn, format }), folder, format, (one) => told.push(one), () => now, () => 1000 + now);
    loading = keeping.load();
    await ended();
  };
  const choose = async (answer: Answer) => { keeping.goOn(answer); await loading; };
  const state = () => told.at(-1)!;
  /** The browser ends the connection to a copy. Whoever looks for it finds the same data through a new one. */
  const closes = (place: Place) => {
    const old = place.there!, fresh = new MadeUpStore();
    [fresh.held, fresh.files, fresh.parts] = [old.held, new Map(old.files), new Map(old.parts)];
    [old.gone, place.there] = ["closed", fresh];
  };

  describe.each([["first", () => [first, second]], ["second", () => [second, first]]] as const)("the newest is the %s", (_, places) => {
    let newest: Place, older: Place, old: Record<string, string | undefined>;
    const untouched = () => expect([older.there!.all(), older.there!.held!.count, older.there!.held!.savedAt, newest.there!.held!.count, newest.there!.held!.savedAt, newest.there!.parts.get(DATABASE)!.size]).toEqual([old, 1, 6000, 7, 36_000, 18]);
    /** Both hold the older copy's files, with a count above both old ones. */
    const bothOld = () => {
      for (const { there } of [first, second]) {
        expect(there!.all()).toEqual(old);
        expect(Object.fromEntries(there!.held!.files)).toEqual(Object.fromEntries(Object.entries(old).map(([path, what]) => [path, what!.length])));
      }
      expect(first.there!.held).toEqual(second.there!.held);
      expect(first.there!.held!.count).toBeGreaterThan(7);
    };
    const asks = () => expect(state()).toMatchObject({ state: "damaged", lost: [DATABASE], files: 3, other: { savedAt: 6000, newest: 36_000, has: [DATABASE] } });

    beforeEach(async () => {
      [newest, older] = places();
      await visit();
      folder.put(DATABASE, LARGE);
      folder.put(SETTING, "1");
      folder.put("deleted since", "one");
      await step();
      // The older one refuses what comes now: six saves, and the last of them is the newest one's
      older.there!.refuses = new Error("not now");
      folder.put(DATABASE, NEWER);
      folder.files.delete("deleted since");
      folder.put("new since", "one");
      for (let n = 2; n < 8; n++) { folder.put(SETTING, String(n)); await step(); }
      older.there!.refuses = null;
      newest.there!.parts.get(DATABASE)!.delete(3);
      for (const { there } of [first, second]) there!.save.mockClear();
      old = older.there!.all();
      now = 1_000_000;
      await visit();
    });

    it("the page is told from when both are and which of the lost files the older one has, and nothing is written before the answer", async () => {
      asks();
      untouched();
      await step(60_000);
      expect([first.there!.save.mock.calls.length, second.there!.save.mock.calls.length]).toEqual([0, 0]);
    });

    it("the older copy is taken as it is, and the next save brings it into both, first into the damaged one", async () => {
      await choose("the older copy");
      expect(folder.all()).toEqual(old);
      expect(old["deleted since"]).toBe("one");
      expect(state()).toMatchObject({ state: "on", why: null, lost: [], other: null, savedAt: 6000, files: 3 });
      untouched();
      newest.there!.waits = true;
      await step();
      expect(older.there!.save).not.toHaveBeenCalled();
      newest.there!.waits = false;
      newest.there!.settle();
      await ended();
      bothOld();
      expect(state()).toMatchObject({ state: "on", savedAt: 1000 + now });
      // And it goes on as ever
      folder.put(SETTING, "after");
      await step();
      expect(first.there!.held).toEqual(second.there!.held);
      for (const { there } of [first, second]) expect([there!.all()[SETTING], [...there!.save.mock.lastCall![0].keys()]]).toEqual(["after", [SETTING]]);
      await visit();
      expect([state().state, folder.all()]).toEqual(["on", { ...old, [SETTING]: "after" }]);
    });

    it("without the lost files it goes on as ever, and both copies are without them", async () => {
      await choose("without the lost files");
      expect(state()).toMatchObject({ state: "on", lost: [], other: null, savedAt: 36_000 });
      await step();
      for (const { there } of [first, second]) expect(there!.all()).toEqual({ [SETTING]: "7", "new since": "one" });
    });

    it("nothing is kept when the player says so, and both stay as they are", async () => {
      await choose("keep nothing");
      await step(60_000);
      expect([state(), folder.all()]).toMatchObject([{ state: "off", why: "you chose so", lost: [], other: null }, {}]);
      untouched();
    });

    it("the next visit asks the same when the reader is cut off while it waits, or after the choice and before a save", async () => {
      await visit();
      asks();
      await choose("the older copy");
      await visit();
      asks();
      untouched();
    });

    it("an end in order saves nothing while it waits, and after the choice the older copy's files into both", async () => {
      expect(await keeping.last()).toBeNull();
      untouched();
      await visit();
      await choose("the older copy");
      expect(await keeping.last()).toBeNull();
      bothOld();
    });

    it.each([["damaged", () => newest], ["older", () => older]] as const)("the connection of the %s one closes after the choice and before the first save", async (_, which) => {
      await choose("the older copy");
      closes(which());
      await step(); // finds both again
      expect(state()).toMatchObject({ state: "on", savedAt: 6000 });
      await step();
      bothOld();
    });

    it.each([["while its connection stands", () => undefined], ["and both are looked for again", () => closes(newest)]])("the damaged one can be read again after the choice and before the first save, %s: the chosen one still holds", async (_, then) => {
      await choose("the older copy");
      newest.there!.parts.get(DATABASE)!.set(3, bytes(NEWER).slice(3 * PART, 4 * PART));
      then();
      await step();
      await step();
      expect([state().state, folder.all()]).toEqual(["on", old]);
      bothOld();
    });

    it("another tab takes over after the first save: it reads what was saved last, on top of the older copy", async () => {
      await choose("the older copy");
      await step();
      folder.put(SETTING, "after the choice"); // the last save, which each reader makes before it lets go, has this too
      expect(await keeping.last()).toBeNull();
      const { savedAt } = state();
      keeping.close();
      await visit();
      expect(told.map(({ state, savedAt }) => [state, savedAt])).toEqual([["on", savedAt]]);
      expect([folder.all(), savedAt! > 36_000]).toEqual([{ ...old, [SETTING]: "after the choice" }, true]);
    });

    it("another tab takes over before any save: the last save brings the older copy into both, and the other tab reads that and asks nothing", async () => {
      await choose("the older copy");
      untouched();
      expect(await keeping.last()).toBeNull();
      const { savedAt } = state();
      keeping.close();
      bothOld();
      await visit();
      expect(told.map(({ state, savedAt }) => [state, savedAt])).toEqual([["on", savedAt]]);
      expect([folder.all(), savedAt! > 36_000]).toEqual([old, true]);
    });

    it("the older one does not open again at first after that: it is looked for once more, and the damaged one is not taken", async () => {
      await choose("the older copy");
      closes(older);
      older.find.mockRejectedValueOnce(new Error("not now"));
      await step();
      expect(state()).toMatchObject({ state: "failing", why: "not now" });
      untouched();
      await step(10_000);
      untouched();
      await step();
      expect(state()).toMatchObject({ state: "on", savedAt: 1000 + now });
      bothOld();
    });

    it("the damaged one does not open again at first after that: the older one's files are kept all the same", async () => {
      await choose("the older copy");
      closes(newest);
      newest.find.mockRejectedValueOnce(new Error("not now"));
      for (const later of [5000, 10_000, 5000]) await step(later);
      expect([state().state, folder.all(), older.there!.all(), older.there!.held!.count! > 7]).toEqual(["on", old, old, true]);
      await visit();
      expect([state().state, folder.all()]).toEqual(["on", old]);
      await step();
      bothOld();
    });

    it.each([["damaged", () => newest, () => older], ["older", () => older, () => newest]] as const)("the first save is refused by the %s one: the other has it, also for the next visit and for a search", async (_, which, good) => {
      await choose("the older copy");
      which().there!.refuses = new Error("no room");
      await step();
      expect(state()).toMatchObject({ state: "on", savedAt: 1000 + now });
      expect([good().there!.all(), good().there!.held!.count! > 7]).toEqual([old, true]);
      closes(good());
      await step();
      expect(state()).toMatchObject({ state: "on", why: null });
      await visit();
      expect([state().state, folder.all()]).toEqual(["on", old]);
      which().there!.refuses = null;
      await step(60_000);
      bothOld();
    });

    it("the first save is refused by both: nothing is written, the next visit asks again, and this one tries again", async () => {
      await choose("the older copy");
      for (const { there } of [first, second]) there!.refuses = new Error("no room");
      await step();
      expect(state()).toMatchObject({ state: "failing", why: "no room" });
      untouched();
      const [same, its] = [keeping, folder];
      await visit();
      asks();
      [keeping, folder] = [same, its];
      closes(older); // and the choice still holds when the copies are looked for after that
      newest.there!.refuses = null;
      await step(10_000);
      await step();
      bothOld();
    });

    it.each([["damaged", () => newest], ["older", () => older]] as const)("the %s one is deleted in another tab while the question stands", async (_, which) => {
      const stores = [first.there!, second.there!];
      which().there!.gone = "deleted";
      await choose("the older copy");
      expect([state(), folder.all()]).toMatchObject([{ state: "off", why: DELETED, other: null }, {}]);
      for (const { save } of stores) expect(save).not.toHaveBeenCalled();
    });

    it.each([["damaged", () => newest], ["older", () => older]] as const)("the %s one is deleted while the older one is read", async (_, which) => {
      const stores = [first.there!, second.there!], { read } = older.there!, gone = which().there!;
      older.there!.read = async (path, size, take) => {
        const whole = await read(path, size, take);
        gone.gone = "deleted";
        return whole;
      };
      await choose("the older copy");
      expect([state(), folder.all()]).toMatchObject([{ state: "off", why: DELETED, other: null }, {}]);
      for (const { save } of stores) expect(save).not.toHaveBeenCalled();
    });

    it.each([["a file cannot be read", () => void older.there!.unreadable.add(SETTING)], ["a file is not whole any more", () => void older.there!.files.delete(SETTING)], ["its connection has ended", () => void (older.there!.gone = "closed")]])(
      "the older one cannot be read after it was chosen, since %s: nothing is kept, and nothing is written", async (_, harm) => {
        harm();
        await choose("the older copy");
        await step(60_000);
        expect([state(), folder.all()]).toMatchObject([{ state: "off", why: UNREADABLE, other: null }, {}]);
        for (const { there } of [first, second]) expect(there!.save).not.toHaveBeenCalled();
      });

    it("only the lost files that it has are named, and it can be taken also when it lacks one", async () => {
      newest.there!.files.delete("new since");
      await visit();
      expect(state()).toMatchObject({ state: "damaged", lost: [DATABASE, "new since"], other: { has: [DATABASE] } });
      await choose("the older copy");
      await step();
      bothOld();
    });

    it("it is offered too when it is of a lower format", async () => {
      older.there!.held!.format = 1;
      await visit();
      asks();
    });

    const USELESS: [string, () => void][] = [["is damaged", () => void older.there!.files.delete(SETTING)], ["is not there", () => void (older.there = null)], ["has a higher format", () => void (older.there!.held!.format = 3)],
      ["has none of the lost files", () => { older.there!.parts.delete(DATABASE); older.there!.held!.files.delete(DATABASE); }], ["has an empty save", () => void older.holds(1, {})]];
    it.each(USELESS)("it is not offered when it %s, and its answer changes nothing then", async (_, make) => {
      make();
      await visit();
      expect(state()).toMatchObject({ state: "damaged", lost: [DATABASE], other: null });
      keeping.goOn("the older copy");
      await ended();
      expect([state().state, folder.all()]).toEqual(["damaged", { [SETTING]: "7", "new since": "one" }]);
      await choose("without the lost files"); // the question still stood
      expect(state().state).toBe("on");
    });

    it("it is taken without a question when it is one save older at most", async () => {
      for (const count of [6, 7]) {
        older.there!.held!.count = count;
        await visit();
        expect(told.map(({ state, other }) => [state, other])).toEqual([["on", null]]);
        expect(folder.all()).toEqual(old);
      }
    });
  });

  it.each([["the newest", () => first], ["the older one", () => second]] as const)("it is offered too when the list of %s has no count", async (_, which) => {
    first.holds(8, { a: "new", b: "two" }).files.delete("b");
    second.holds(7, { a: "old", b: "two" });
    delete which().there!.held!.count;
    await visit();
    expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: { savedAt: 7, newest: 8, has: ["b"] } });
    await choose("the older copy");
    await step();
    expect([first.there!.all(), second.there!.all(), folder.all()]).toEqual(Array(3).fill({ a: "old", b: "two" }));
    expect(first.there!.held).toEqual(second.there!.held);
  });

  /** From the second reading of this file on it cannot be read: the first one is that of the comparison. */
  const failsLater = (place: Place, file: string) => {
    const there = place.there!, { read } = there;
    let times = 0;
    there.read = async (path, size, take) => {
      if (path === file && ++times === 2) there.unreadable.add(file);
      return read(path, size, take);
    };
  };

  it("the older one is offered too when the newest was whole while the two were compared, and a file of it fails only when it is read for the folder", async () => {
    first.holds(3, { a: "old", b: "two" });
    second.holds(8, { a: "new", b: "two" });
    failsLater(second, "b");
    await visit();
    expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: { savedAt: 3, newest: 8, has: ["b"] } });
    await choose("the older copy");
    await step();
    expect([first.there!.all(), second.there!.all(), folder.all()]).toEqual(Array(3).fill({ a: "old", b: "two" }));
  });

  it("one that was taken without a question is not offered in place of itself when a file of it fails after that", async () => {
    first.holds(8, { a: "new", b: "two" }).files.delete("b");
    second.holds(7, { a: "old", b: "two" });
    failsLater(second, "b");
    await visit();
    expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: null });
  });

  describe("one reading of a file fails, and the next one does not", () => {
    /** The reading with this number, from 1, hands over a piece and fails then. Gives how often the file was asked for. */
    const failsOnce = (place: Place, file: string, which: number) => {
      const there = place.there!, { read } = there, times = { asked: 0 };
      there.read = async (path, size, take) => {
        if (path !== file || ++times.asked !== which) return read(path, size, take);
        take(0, bytes("?"));
        throw new Error("NotReadableError");
      };
      return times;
    };
    const B = { a: "new", b: "two", "only in the last save": "one" };

    it.each([["first", () => [first, second]], ["second", () => [second, first]]] as const)("of the newest, in the %s place, while the two are compared: the save before does not take its place, and nothing of the last save is lost", async (_, places) => {
      const [newest, older] = places();
      newest.holds(8, B);
      older.holds(7, { a: "old", b: "two" });
      failsOnce(newest, "b", 1);
      await visit();
      expect([told.map(({ state }) => state), folder.all()]).toEqual([["on"], B]);
      await step();
      expect([first.there!.all(), second.there!.all()]).toEqual([B, B]);
    });

    it("of the newest, for LeafPeek's folder: nothing is asked", async () => {
      first.holds(3, { a: "old", b: "two" });
      second.holds(8, B);
      failsOnce(second, "b", 2);
      await visit();
      expect([told.map(({ state }) => state), folder.all()]).toEqual([["on"], B]);
    });

    it("of the older one, while the newest is damaged: it is offered all the same, and can be taken", async () => {
      first.holds(8, B).files.delete("b");
      second.holds(3, { a: "old", b: "two" });
      failsOnce(second, "b", 1);
      await visit();
      expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: { has: ["b"] } });
      failsOnce(second, "a", 1);
      await choose("the older copy");
      expect([state().state, folder.all()]).toEqual(["on", { a: "old", b: "two" }]);
    });

    it("of the only copy, where a browser has no second storage", async () => {
      first.holds(8, B);
      failsOnce(first, "b", 1);
      const store = await new Pair([first], { clock: () => now, after, warn }).open();
      expect(text((await wholeOf(store, "b", 3))!)).toBe("two");
    });

    it("but one that fails twice counts as lost, and one that is not whole is not asked for again", async () => {
      first.holds(8, B).unreadable.add("b");
      first.there!.files.set("a", bytes("cut short"));
      const asked = vi.spyOn(first.there!, "read"), store = await new Pair([first], { clock: () => now, after, warn }).open();
      await expect(store.read("b", 3, () => undefined)).rejects.toThrow("NotReadableError");
      expect(await store.read("a", 3, () => undefined)).toBe(false);
      expect(asked.mock.calls.map(([path]) => path)).toEqual(["b", "b", "a"]);
      await visit();
      expect([state(), folder.all()]).toMatchObject([{ state: "damaged", lost: ["a", "b"], other: null }, { "only in the last save": "one" }]); // and so the player is asked
    });
  });

  describe("and the second one cannot be looked at", () => {
    beforeEach(() => {
      first.holds(8, { a: "one", b: "two" }).files.delete("b");
      second.holds(8, { a: "one", b: "two" });
    });
    const HOW: [string, () => void][] = [["does not open", () => void second.open.mockRejectedValueOnce(new Error("no"))], ["gives no answer", () => void second.open.mockImplementationOnce(never)],
      ["does not say what it holds", () => { const { there } = second, { list } = there!; there!.list = async () => { there!.list = list; throw new Error("no"); }; }]];
    it.each(HOW)("the page is told so when it %s, and nothing is asked once it opens again", async (_, fail) => {
      fail();
      await visit();
      await tooLate();
      await ended();
      expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: "did not open" });
      keeping.goOn("the older copy"); // nobody knows of one
      await ended();
      expect(state().state).toBe("damaged");
      await visit();
      expect([state(), folder.all()]).toMatchObject([{ state: "on", other: null }, { a: "one", b: "two" }]);
    });

    it("so too when nobody can say whether it is there", async () => {
      second.open.mockImplementation(never);
      second.find.mockImplementation(never);
      await visit();
      for (const _ of ["the opening", "whether it is there"]) { await tooLate(); await ended(); }
      expect(state()).toMatchObject({ state: "damaged", other: "did not open" });
    });

    it("but not in a browser that refuses buckets: surely nothing lies there", async () => {
      second.open.mockRejectedValue(new Error("buckets are refused"));
      second.there = null;
      await visit();
      expect(state()).toMatchObject({ state: "damaged", lost: ["b"], other: null });
    });

    it("and nothing is told, nor looked for, while the first one is whole", async () => {
      first.holds(8, { a: "one", b: "two" });
      second.open.mockRejectedValue(new Error("no"));
      await visit();
      expect([told.map(({ state, other }) => [state, other]), second.find.mock.calls.length]).toEqual([[["on", null]], 0]);
    });
  });

  it("nothing is told of it while what is kept is from a newer LeafPeek", async () => {
    first.holds(8, { a: "new", b: "two" }).held!.format = 3;
    first.there!.files.delete("b");
    second.holds(2, { a: "old", b: "two" });
    await visit();
    expect(state()).toMatchObject({ state: "newer", other: null });
    keeping.goOn("the older copy");
    await ended();
    expect(state().state).toBe("newer");
  });
});

describe("copies of different formats, as after the first save of a new version", () => {
  const LARGE = new Uint8Array(IN_ONE + 1).fill(7);
  let told: Told[], folder: MadeUpFolder;
  /** A visit of a LeafPeek that keeps the format 2, up to where it goes on or asks. */
  async function visit(): Promise<Keeping> {
    [told, folder] = [[], new MadeUpFolder(() => now)];
    const keeping = new Keeping(new Pair([first, second], { clock: () => now, after, warn, format: 2 }), folder, 2, (one) => told.push(one), () => now, () => 1000 + now);
    void keeping.load();
    await settled();
    return keeping;
  }
  const holds = (place: Place, count: number, format: number, files: Record<string, string>) => {
    const there = place.holds(count, files);
    there.held!.format = format;
    return there;
  };
  const saves = () => [first, second].map(({ there }) => there!.save.mock.calls.length);

  it.each([["first", () => [first, second]], ["second", () => [second, first]]] as const)("a whole one of the lower format takes the place of the newest, here the %s, of which a file is damaged; and the next save makes both alike in the new form", async (_, places) => {
    const [newest, older] = places();
    holds(newest, 8, 2, { a: "new", b: "two" }).files.delete("b");
    const old = holds(older, 7, 1, { a: "old", b: "two" });
    for (const path of ["changes", "stays"]) { old.files.set(path, LARGE); old.held!.files.set(path, LARGE.length); }
    const keeping = await visit();
    expect(told.map(({ state, lost }) => [state, lost])).toEqual([["on", []]]);
    expect([...folder.files].map(([path, { data }]) => [path, data])).toEqual([["a", bytes("old")], ["b", bytes("two")], ["changes", LARGE], ["stays", LARGE]]);

    const next = LARGE.slice().fill(9, 5000, 5001);
    folder.write("changes", next);
    now = 5000;
    keeping.look();
    await settled();
    expect(told.at(-1)).toMatchObject({ state: "on", savedAt: 6000 });
    for (const { there } of [first, second]) {
      expect([there!.held!.format, there!.held!.count]).toEqual([2, 9]);
      expect(["a", "b", "changes", "stays"].map((path) => there!.bytesOf(path))).toEqual([bytes("old"), bytes("two"), next, LARGE]);
      expect([(await there!.paths()).length, there!.files.has("changes")]).toEqual([4, false]);
    }
    // What did not change is still one value in the copy that was taken, so a save has to give all of it
    const store = await new Pair([first, second], { clock: () => now, after, warn, format: 2 }).open();
    expect([[...store.asOneValue()].sort(), store.behind(), newest.there!.files.has("stays")]).toEqual([["a", "b", "stays"], false, false]);
    await store.save(new Map([["stays", cut(next)]]), [], { ...first.there!.held! });
    expect([[...store.asOneValue()].sort(), older.there!.bytesOf("stays"), older.there!.files.has("stays")]).toEqual([["a", "b"], next, false]);
  });

  it.each([["whole", () => undefined], ["one that looks damaged to an older LeafPeek", (there: MadeUpStore) => void there.files.delete("b")]] as [string, (there: MadeUpStore) => void][])("the newest of a format that is too new, here %s, is left alone, and so is the other one", async (_, harm) => {
    harm(holds(first, 8, 3, { a: "new", b: "two" }));
    holds(second, 7, 2, { a: "old", b: "two" });
    const keeping = await visit();
    expect(told.map(({ state }) => state)).toEqual(["newer"]);
    keeping.goOn("keep nothing");
    now = 60_000;
    keeping.look();
    await keeping.last();
    expect([saves(), folder.files.size, first.there!.held!.format, second.there!.all()]).toEqual([[0, 0], 0, 3, { a: "old", b: "two" }]);
  });

  it("one of a higher format never stands in for a damaged one", async () => {
    holds(first, 8, 2, { a: "new", b: "two" }).files.delete("b");
    holds(second, 7, 3, { a: "?", b: "?" });
    await visit();
    expect(told.map(({ state, lost }) => [state, lost])).toEqual([["damaged", ["b"]]]);
  });

  it.each([["both are damaged", 7, () => void second.there!.files.delete("a")], ["the lower one is more than one save older", 6, () => undefined]] as [string, number, () => void][])("the player is asked when %s, and what is told as lost is of the newest", async (_, count, harm) => {
    holds(first, 8, 2, { a: "new", b: "two" }).files.delete("b");
    holds(second, count, 1, { a: "old", b: "two" });
    harm();
    const keeping = await visit();
    expect(told.map(({ state, lost, files }) => [state, lost, files])).toEqual([["damaged", ["b"], 2]]);
    expect(saves()).toEqual([0, 0]);
    keeping.goOn("without the lost files");
    await settled();
    expect([...folder.files].map(([path, { data }]) => [path, data])).toEqual([["a", bytes("new")]]);
  });
});

describe("large files, of which a save has only the changed parts", () => {
  const LARGE = 25 * PART, never = 255;
  /** A file whose parts are each filled with one number. */
  const made = (...parts: number[]) => Uint8Array.from(parts.flatMap((one) => Array<number>(PART).fill(one)));
  const PLAIN = Array.from({ length: 25 }, (_, n) => n);
  /** The file with other numbers in these parts, and what a save gets of it: these parts alone. */
  const other = (from: Uint8Array, change: Record<number, number>, size = from.length): [Uint8Array, Changed] => {
    const now = from.slice(0, size), parts = Object.entries(change).map(([part, fill]): [number, Uint8Array] => [Number(part), new Uint8Array(PART).fill(fill)]);
    for (const [part, data] of parts) now.set(data, part * PART);
    return [now, { size, parts: new Map(parts), all: false }];
  };
  const list = (files: Record<string, Uint8Array>): List => ({ format: 2, savedAt: 1, files: new Map(Object.entries(files).map(([path, { length }]) => [path, length])) });
  /** Both copies hold just these files, with the count of the same save. */
  const bothHold = (files: Record<string, Uint8Array>) => {
    for (const { there } of [first, second]) expect(Object.fromEntries([...there!.files.keys(), ...there!.parts.keys()].sort().map((path) => [path, there!.bytesOf(path)]))).toEqual(files);
    expect(first.there!.held).toEqual(second.there!.held);
    expect(Object.fromEntries(first.there!.held!.files)).toEqual(Object.fromEntries(Object.entries(files).map(([path, { length }]) => [path, length])));
  };
  const X = made(...PLAIN), Z = made(...PLAIN.map((n) => n + 100));
  let store: Store;
  beforeEach(async () => {
    store = await pair.open();
    await store.save(new Map([["x", cut(X)], ["z", cut(Z)], ["gone", cut(Z)]]), [], list({ x: X, z: Z, gone: Z }));
  });

  describe.each([["first", () => first.there!], ["second", () => second.there!]] as const)("the %s copy refuses a save, and a later one changes something else", (_, refusing) => {
    /** A save that one copy refuses, then another one a minute later that both take. */
    const both = async (one: () => Promise<void>, then: () => Promise<void>) => {
      refusing().refuses = new Error("no room there");
      await one();
      [refusing().refuses, now] = [null, 60_000];
      expect(store.behind()).toBe(true);
      await then();
      expect(store.behind()).toBe(false);
    };

    it("of the same file", async () => {
      const [one, change] = other(X, { 3: never }), [two, later] = other(one, { 7: never });
      await both(() => store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z })), () => store.save(new Map([["x", later]]), [], list({ x: two, z: Z, gone: Z })));
      bothHold({ gone: Z, x: two, z: Z });
    });

    it("of another file", async () => {
      const [one, change] = other(X, { 3: never }), [two, later] = other(Z, { 7: never });
      await both(() => store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z })), () => store.save(new Map([["z", later]]), [], list({ x: one, z: two, gone: Z })));
      bothHold({ gone: Z, x: one, z: two });
    });

    it("nothing at all", async () => {
      const [one, change] = other(X, { 3: never });
      await both(() => store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z })), () => store.save(new Map(), [], list({ x: one, z: Z, gone: Z })));
      bothHold({ gone: Z, x: one, z: Z });
    });

    it.each([["the same file", "x"], ["another file", "z"]] as const)("after a cut at the end of a part and a deletion, here of %s", async (_, path) => {
      const [one, change] = other(X, {}, 20 * PART), [two, later] = other(path === "x" ? one : Z, { 7: never }), after = { x: one, z: Z, [path]: two };
      await both(() => store.save(new Map([["x", change]]), ["gone"], list({ x: one, z: Z })), () => store.save(new Map([[path, later]]), [], list(after)));
      bothHold(after);
    });

    it("which grows, shrinks, or becomes small in the save that both take", async () => {
      const [one, change] = other(X, { 3: never }), grown = made(...PLAIN.slice(0, 3), never, ...PLAIN.slice(4), 77, 78), small = made(1, 2);
      const more: Changed = { size: grown.length, parts: new Map([25, 26].map((n) => [n, grown.slice(n * PART, (n + 1) * PART)])), all: false }, [shorter, less] = other(Z, {}, 18 * PART);
      await both(() => store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z })), () => store.save(new Map([["x", more], ["z", less], ["gone", cut(small)]]), [], list({ x: grown, z: shorter, gone: small })));
      bothHold({ gone: small, x: grown, z: shorter });
    });
  });

  it("a copy that is behind never gets a file of which a part is not known", async () => {
    second.there!.refuses = new Error("no room there");
    await store.save(new Map([["x", other(X, { 3: never })[1]]]), [], list({ x: X, z: Z, gone: Z }));
    [second.there!.refuses, now] = [null, 60_000];
    const before = second.there!.bytesOf("x"), grown = made(...PLAIN, 77, 78), hole: Changed = { size: grown.length, parts: new Map([[26, new Uint8Array(PART)]]), all: false };
    second.there!.save.mockClear();
    await expect(store.save(new Map([["x", hole]]), [], list({ x: grown, z: Z, gone: Z }))).rejects.toThrow("part 25 of x is not known"); // and the good one refuses it by itself
    expect([second.there!.save.mock.calls.length, second.there!.bytesOf("x")]).toEqual([0, before]);
    expect(warn.mock.calls.length).toBe(1);
  });

  it("a copy that is behind never gets a file of another size than the good one has, when nobody says that it changed", async () => {
    second.there!.refuses = new Error("no room there");
    await store.save(new Map([["z", other(Z, { 3: never })[1]]]), [], list({ x: X, z: Z, gone: Z }));
    [second.there!.refuses, now] = [null, 60_000];
    second.there!.save.mockClear();
    await expect(store.save(new Map(), [], list({ x: X.slice(0, 20 * PART), z: Z, gone: Z }))).rejects.toThrow("x could not be read");
    expect(second.there!.save).not.toHaveBeenCalled();
  });

  it.each([["missing", () => { second.there = null; }], ["empty", () => { second.there = new MadeUpStore(); }]])("a copy that is %s when a visit begins is made whole by a save of one part", async (_, harm) => {
    harm();
    store = await new Pair([first, second], { clock: () => now, after, warn }).open();
    const [one, change] = other(X, { 3: never });
    await store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z }));
    bothHold({ gone: Z, x: one, z: Z });
  });

  it("one that is deleted during the visit is not made anew", async () => {
    second.there = null;
    const found = (await pair.find())!, [one, change] = other(X, { 3: never });
    now = 1_000_000;
    await found.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z }));
    expect([second.there, first.there!.bytesOf("x"), found.behind()]).toEqual([null, one, false]);
  });

  describe("which files need all their parts", () => {
    /** As version 0.4 left it: one value, however large. */
    const asBefore = (there: MadeUpStore) => { there.files.set("x", X); there.parts.delete("x"); };
    const named = () => [...store.asOneValue()].sort();

    it.each([["first", () => first.there!, () => second.there!], ["second", () => second.there!, () => first.there!]] as const)("those that lie as one value in any copy, here the %s, and not in one that is behind", async (_, which, good) => {
      expect(named()).toEqual([]);
      asBefore(which());
      expect(named()).toEqual(["x"]);
      const [one, change] = other(X, { 3: never });
      which().refuses = new Error("no room there");
      await store.save(new Map([["x", cut(one)]]), [], list({ x: one, z: Z, gone: Z }));
      expect([named(), which().files.has("x")]).toEqual([[], true]);
      // The good copy goes on with single parts for as long as the other one refuses
      await store.save(new Map([["x", change]]), [], list({ x: one, z: Z, gone: Z }));
      expect(good().save.mock.lastCall![0].get("x")!.parts.size).toBe(1);
    });

    it("still those after a save that both refused, and none once it is made", async () => {
      for (const { there } of [first, second]) { asBefore(there!); there!.refuses = new Error("no"); }
      const [one] = other(X, { 3: never }), save = () => store.save(new Map([["x", cut(one)]]), [], list({ x: one, z: Z, gone: Z }));
      await expect(save()).rejects.toThrow("no");
      expect(named()).toEqual(["x"]);
      for (const { there } of [first, second]) there!.refuses = null;
      await save();
      expect(named()).toEqual([]);
      bothHold({ gone: Z, x: one, z: Z });
    });

    it("small ones always, and in a browser with one copy its own", async () => {
      const small = new Uint8Array(IN_ONE), alone = await new Pair([first], { after }).open();
      await alone.save(new Map([["x", cut(small)]]), [], list({ x: small, z: Z, gone: Z }));
      expect([...alone.asOneValue()]).toEqual(["x"]);
    });
  });

  it("a file of which piece after piece comes may take longer than 30 seconds, and after a silence no piece is handed on", async () => {
    let give: (at: number) => void = () => undefined;
    first.there!.read = (_path, _size, take) => new Promise(() => (give = (at) => take(at, new Uint8Array(1))));
    const took = vi.fn(), seen = vi.fn();
    store.read("x", LARGE, took).catch(seen);
    const [begun] = limits.keys();
    give(0);
    expect([limits.size, limits.has(begun), [...limits.values()]]).toEqual([1, false, [30_000]]); // it began anew
    await tooLate();
    expect(() => give(1)).toThrow(Silent);
    expect([took.mock.calls.length, seen.mock.calls]).toEqual([1, [[expect.any(Silent)]]]);
  });
});

describe("a copy that is lost while LeafPeek runs", () => {
  let store: Store;
  beforeEach(async () => {
    first.holds(7, { a: "one" });
    second.holds(7, { a: "one" });
    store = await pair.open();
  });

  it.each([["first", () => first], ["second", () => second]] as const)("deletes the other one too when the %s was deleted, so that nothing comes back at the next visit", async (_, which) => {
    which().there!.gone = "deleted";
    which().there = null;
    expect([store.lost(), store.lost()]).toEqual(["deleted", "deleted"]);
    await settled();
    expect([first.there, second.there]).toEqual([null, null]);
    expect(second.remove.mock.invocationCallOrder[0]).toBeLessThan(first.remove.mock.invocationCallOrder[0]); // what the first one remembers goes last
    expect(await new Pair([first, second]).find()).toBeNull();
  });

  it("says when the other one is deleted, however that ends, and waits 10 seconds for it at most", async () => {
    await store.cleared(); // nothing is being deleted
    const ends: [() => void, (error: Error) => void][] = [];
    for (const how of ["done", "refused", "silent"]) {
      const one = await new Pair([first, second], { clock: () => now, after, warn }).open();
      second.remove.mockImplementationOnce(() => new Promise((done, fail) => ends.push([done, fail])));
      first.there!.gone = "deleted";
      expect(one.lost()).toBe("deleted");
      const over = vi.fn(), cleared = one.cleared().then(over);
      await settled();
      expect(over).not.toHaveBeenCalled();
      if (how === "done") ends.at(-1)![0]();
      if (how === "refused") ends.at(-1)![1](new Error("no"));
      if (how === "silent") await tooLate();
      await cleared;
      first.holds(7, { a: "one" });
    }
  });

  it.each([["first", () => first], ["second", () => second]] as const)("says that it is closed when the %s is, deletes nothing, and finds both again", async (_, which) => {
    which().there!.gone = "closed";
    expect(store.lost()).toBe("closed");
    await settled();
    expect([first.remove.mock.calls.length, second.remove.mock.calls.length]).toEqual([0, 0]);
    which().there!.gone = null;
    const found = (await pair.find())!;
    expect([found.lost(), await held(found), found.behind()]).toEqual([null, { at: 7, paths: ["a"] }, false]);
  });

  it.each(["finds both", "finds none", "fails"])("still says so while the search is under way and after it, when that %s", async (how) => {
    const old = first.there!;
    old.gone = "closed";
    if (how === "finds none") first.there = second.there = null;
    if (how === "fails") first.find.mockRejectedValue(new Error("the database does not open"));
    const finding = pair.find().catch(() => null);
    expect(store.lost()).toBe("closed"); // the reader asks after each of its steps
    await finding;
    expect([store.lost(), store.behind()]).toEqual(["closed", false]);
    await expect(store.save(map({ a: "ONE" }), [], listOf({ a: "ONE" }))).resolves.toBeUndefined();
  });

  it("never makes one anew that is gone: the player may be clearing the site's data", async () => {
    first.there = null;
    const found = (await pair.find())!;
    now = 1_000_000;
    expect(found.behind()).toBe(false);
    await found.save(map({ a: "ONE" }), [], listOf({ a: "ONE" }));
    expect([first.there, second.there!.all(), first.open.mock.calls.length]).toEqual([null, { a: "ONE" }, 1]);
  });

  it("finds none when both are gone", async () => {
    first.there = second.there = null;
    expect(await pair.find()).toBeNull();
  });

  it("still waits its minute after the browser has closed the one that refused, and the newer contents are taken meanwhile", async () => {
    const there = second.there!;
    there.refuses = new Error("no room there");
    await store.save(map({ a: "ONE" }), [], listOf({ a: "ONE" }));
    there.gone = "closed";
    expect(store.lost()).toBe("closed");
    [there.gone, there.refuses] = [null, null];
    const found = (await pair.find())!;
    expect([await read(found, "a"), found.behind()]).toEqual([bytes("ONE"), false]);
    there.save.mockClear();
    now = 59_999;
    await found.save(map({ a: "TWO" }), [], listOf({ a: "TWO" }));
    expect([there.save.mock.calls.length, there.all(), first.there!.all()]).toEqual([0, { a: "one" }, { a: "TWO" }]);
    now = 60_000;
    expect(found.behind()).toBe(true);
    await found.save(new Map(), [], listOf({ a: "TWO" }));
    expect(there.all()).toEqual({ a: "TWO" });
  });

  it("closes both", () => {
    store.close();
    expect([first.there!.close.mock.calls.length, second.there!.close.mock.calls.length]).toEqual([1, 1]);
  });
});
