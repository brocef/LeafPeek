// @vitest-environment node
// Deleting both copies of a part (deleteKept in src/reader/store.ts), with made-up copies. tests/test_deleting_in_browser.py has the real ones.
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Pair } from "../../src/reader/pair.js";
import type { After } from "../../src/reader/silent.js";
import { deleteKept } from "../../src/reader/store.js";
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
