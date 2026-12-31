// @vitest-environment node
// Deleting both copies of a part (deleteKept in src/reader/store.ts), with made-up copies. tests/browser/deleting.test.mjs has the real ones.
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Pair } from "../../src/reader/pair.js";
import type { After } from "../../src/reader/silent.js";
import { cut, deleteKept, FAR_AHEAD } from "../../src/reader/store.js";
import { MadeUpStore, Place, settled } from "./made-up-store.js";

let first: Place, second: Place, limits: Set<() => void>;
const after: After = (_, call) => { limits.add(call); return () => void limits.delete(call); };
const tooLate = async () => { for (const call of [...limits]) { limits.delete(call); call(); } await settled(); };
const never = () => new Promise<never>(() => undefined);
const go = () => deleteKept("a part", [first, second], after);
/** What the next visit would find. */
const nextVisit = async () => {
  const store = await new Pair([first, second], { after }).find();
  return store && { paths: await store.paths(), files: (await store.list())!.files.size };
};
const EMPTY = { paths: [], files: 0 };

beforeEach(() => {
  [first, second, limits] = [new Place(), new Place(), new Set()];
  first.holds(7, { a: "one" });
  second.holds(8, { a: "two" });
});

it("deletes both, and nothing is a fault when there is nothing", async () => {
  await go();
  expect([first.there, second.there]).toEqual([null, null]);
  await go();
  expect([first.open.mock.calls.length, second.open.mock.calls.length]).toEqual([0, 0]); // and makes none
});

it("has an empty save confirmed in each before either is deleted, so whenever the browser is killed nothing comes back", async () => {
  const [one, two] = [first.there!, second.there!], seen: unknown[] = [];
  one.waits = true;
  const deleting = go();
  await settled();
  expect([two.all(), second.remove.mock.calls.length, first.remove.mock.calls.length]).toEqual([{}, 0, 0]);
  for (const place of [first, second]) {
    place.remove.mockImplementation(async () => {
      seen.push(await nextVisit());
      place.there = null;
      seen.push(await nextVisit());
    });
  }
  one.settle();
  await deleting;
  expect(seen).toHaveLength(4);
  expect(seen.every((one) => one === null || JSON.stringify(one) === JSON.stringify(EMPTY))).toBe(true);
  expect([one.held!.count === two.held!.count, one.held!.count! > 1000]).toEqual([true, true]); // far above, since a reader that still runs may save in between
  expect([one.close.mock.calls.length, two.close.mock.calls.length]).toEqual([1, 1]);
});

it("forgets what the first copy remembers once both empty saves stand, and before either is deleted", async () => {
  const one = first.there!;
  [first.had, one.waits] = [true, true];
  const deleting = go(), seen: boolean[] = [];
  await settled();
  expect(first.had).toBe(true);
  for (const place of [first, second]) place.remove.mockImplementation(async () => { seen.push(first.had); place.there = null; });
  one.settle();
  await deleting;
  expect(seen).toEqual([false, false]);
});

it.each([["refuses", () => Promise.reject(new Error("no")), settled], ["does not answer", never, () => tooLate()]] as [string, () => Promise<never>, () => Promise<void>][])("deletes both all the same when the browser %s to forget that", async (_, forget, wait) => {
  first.forget.mockImplementation(forget);
  const deleting = go();
  await settled();
  await wait();
  await deleting;
  expect([first.there, second.there]).toEqual([null, null]);
});

it.each([["first", () => [first, second]], ["second", () => [second, first]]] as [string, () => Place[]][])("the empty save wins also over a %s copy that says nothing, cannot be deleted, and is ahead by many jumps", async (_, which) => {
  const [silent, other] = which();
  silent.holds(900 * FAR_AHEAD, { a: "deleted" });
  silent.find.mockImplementation(never);
  silent.remove.mockRejectedValue(new Error("the browser refuses"));
  const deleting = expect(go()).rejects.toThrow("the browser refuses");
  await settled();
  await tooLate();
  await deleting;
  silent.find.mockImplementation(async () => silent.there);
  expect([other.there!.all(), Number.isSafeInteger(other.there!.held!.count! * 1000), await nextVisit()]).toEqual([{}, true, EMPTY]);
});

it("where neither copy takes the empty save, the second goes, then what the first remembers, then the first; and each only once the one before is gone", async () => {
  const order: string[] = [], ends: (() => void)[] = [];
  const step = (name: string) => () => new Promise<void>((done) => { order.push(name); ends.push(done); });
  first.there!.refuses = second.there!.refuses = new Error("no");
  first.remove.mockImplementation(step("first"));
  second.remove.mockImplementation(step("second"));
  first.forget.mockImplementation(step("small"));
  const deleting = go();
  for (const names of [["second"], ["second", "small"], ["second", "small", "first"]]) {
    await settled();
    expect(order).toEqual(names);
    ends.at(-1)!();
  }
  await deleting;
});

it("writes a list that every version can read", async () => {
  const there = first.there!;
  there.held = { ...there.held!, format: 9 };
  await go();
  expect([there.held!.format, there.held!.files.size]).toEqual([1, 0]);
});

const CANNOT: [string, (place: Place) => void, () => Promise<void>][] = [["does not open", (place) => void place.find.mockRejectedValue(new Error("no")), settled],
  ["refuses the empty save", (place) => void (place.there!.refuses = new Error("the disk is full")), settled], ["does not answer when it is opened", (place) => void place.find.mockImplementation(never), () => tooLate()],
  ["does not answer the empty save", (place) => void (place.there!.waits = true), () => tooLate()]];
describe.each([["first", () => [first, second]], ["second", () => [second, first]]] as [string, () => Place[]][])("when the %s copy", (_, which) => {
  it.each(CANNOT)("%s, it is deleted all the same, and before the other one, whose empty save stands until then", async (_, hush, wait) => {
    const [bad, good] = which();
    hush(bad);
    let gone: () => void = () => undefined;
    bad.remove.mockImplementation(() => new Promise<void>((done) => (gone = () => { bad.there = null; done(); })));
    const done = vi.fn(), deleting = go().then(done);
    await settled();
    await wait();
    expect([bad.remove.mock.calls.length, good.remove.mock.calls.length, good.there!.all()]).toEqual([1, 0, {}]);
    await tooLate(); // the deleting itself has no limit
    expect(done).not.toHaveBeenCalled();
    gone();
    await deleting;
    expect([bad.there, good.there]).toEqual([null, null]);
  });

  it("refuses to be deleted, it says so, and the data do not come back", async () => {
    const [bad] = which();
    bad.remove.mockRejectedValue(new Error("the browser refuses"));
    await expect(go()).rejects.toThrow("the browser refuses");
    expect(await nextVisit()).toEqual(EMPTY);
  });

  it("neither takes the empty save nor can be deleted, the other one keeps its empty save, which is the newer one", async () => {
    const [bad, good] = which();
    bad.there!.refuses = new Error("the disk is full");
    bad.remove.mockRejectedValue(new Error("the browser refuses"));
    await expect(go()).rejects.toThrow("the browser refuses");
    expect([good.remove.mock.calls.length, await nextVisit()]).toEqual([0, EMPTY]);
  });

  it("is not there, the other one goes all the same", async () => {
    const [none, other] = which();
    none.there = null;
    await go();
    expect(other.there).toBeNull();
  });
});

describe("what is left over never makes a later save look like a deletion, when only the second copy takes that save", () => {
  const files = new Map([["a", cut(new Uint8Array([1]))]]), list = { format: 1, savedAt: 9, files: new Map([["a", 1]]) };
  const start = (marked: boolean) => new Pair([first, second], { after, marked: async () => marked, warn: () => undefined }).open();
  const MARKS: [boolean, boolean][] = [[true, true], [false, false], [true, false]];
  async function savedAndThere([before, then]: [boolean, boolean]) {
    const store = await start(before);
    expect(await store.paths()).toEqual([]);
    first.there!.refuses = new Error("the disk is full");
    await store.save(files, [], list);
    return (await start(then)).paths();
  }

  it.each(MARKS)("with the small database alone (the page's mark at the two starts: %s, %s)", async (...marks) => {
    [first.there, second.there, first.had] = [null, null, true];
    expect(await savedAndThere(marks)).toEqual(["a"]);
  });

  /** Each step of the browser's is one: a database deleted, or the small one. After so many of them the browser is killed. */
  const killed = async (steps: number, what: () => Promise<unknown> = go) => {
    const step = (what: () => void) => async () => { if (steps-- <= 0) return never(); what(); };
    for (const place of [first, second]) {
      const [copy, small] = [step(() => { place.there = null; }), step(() => { place.had = false; })];
      place.remove.mockImplementation(async () => { await copy(); await small(); });
      place.forget.mockImplementation(small);
    }
    what().catch(() => undefined); // nobody hears any more how it ends
    await settled();
    await tooLate();
    for (const place of [first, second]) {
      place.remove.mockImplementation(async () => { [place.there, place.had] = [null, false]; });
      place.forget.mockImplementation(async () => { place.had = false; });
      if (place.there) place.there.refuses = null;
    }
  };
  /** A page of the version with one copy has deleted, and the start that deletes the second copy too is killed. */
  it.each([true, false].flatMap((then) => [1, 2, 3, 4].map((steps) => [steps, then] as const)))("with a start that was killed after %i steps of its deletion (the mark after the save: %s)", async (steps, then) => {
    [first.there, first.had] = [null, true];
    await killed(steps, () => start(false));
    expect(await savedAndThere([false, then])).toEqual(["a"]);
  });

  describe("after a page of the version with one copy has deleted, when the second copy refuses the empty save", () => {
    beforeEach(() => {
      [first.there, first.had] = [null, true];
      second.there!.refuses = new Error("no");
    });

    it.each([0, 1, 2, 3, 4, 5, 6])("a deletion that is killed after %i steps brings nothing back", async (steps) => {
      await killed(steps);
      expect(await (await start(false)).paths()).toEqual([]);
    });

    it("a refused deletion is told, and the next start ends it", async () => {
      second.remove.mockRejectedValueOnce(new Error("the browser refuses"));
      await expect(go()).rejects.toThrow("the browser refuses");
      expect([first.had, second.there!.all()]).toEqual([true, { a: "two" }]);
      expect(await (await start(false)).paths()).toEqual([]);
    });
  });

  const NOT_EMPTIED: [string, () => void][] = [["both take the empty save", () => undefined], ["the first refuses it", () => void (first.there!.refuses = new Error("no"))], ["the second refuses it", () => void (second.there!.refuses = new Error("no"))]];
  describe.each(NOT_EMPTIED)("with a deletion that was killed, where %s", (_, make) => {
    it.each(MARKS.flatMap((marks) => [0, 1, 2, 3, 4, 5, 6].map((steps) => [steps, ...marks] as const)))("after %i steps (the mark: %s, %s)", async (steps, ...marks) => {
      first.had = true;
      make();
      await killed(steps);
      expect(await savedAndThere([...marks])).toEqual(["a"]);
    });
  });
});

it("closes a copy that opens only after the time limit", async () => {
  let arrive: (store: MadeUpStore) => void = () => undefined;
  const late = first.there!;
  first.find.mockReturnValue(new Promise((done) => (arrive = done)));
  const deleting = go();
  await settled();
  await tooLate();
  await deleting;
  arrive(late);
  await settled();
  expect([late.close.mock.calls.length, late.save.mock.calls.length]).toEqual([1, 0]);
});
