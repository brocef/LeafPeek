// @vitest-environment node
// Which reason a save that fails gives (src/reader/store.ts), with a made-up database. tests/browser/store.test.mjs has a real one.
import { expect, it, vi } from "vitest";
import { cut, type List, openStore } from "../../src/reader/store.js";

const LIST: List = { format: 1, savedAt: 5, files: new Map([["a", 1], ["b", 1]]) };
const TWO = new Map(["a", "b"].map((path) => [path, cut(new Uint8Array(1))]));
const FINISHED = new DOMException("The transaction has finished.", "InvalidStateError");
const TOO_LARGE = new DOMException("The serialized keys and/or value are too large (size=140000035 bytes, max=133169152 bytes).", "UnknownError");

vi.stubGlobal("IDBKeyRange", { bound: () => null });
/** What answers when the store asks for the keys that are there: there are none. */
const answers = (result: unknown) => () => { const asked = { result, onsuccess: () => undefined }; queueMicrotask(() => asked.onsuccess()); return asked; };
const fails = (error: Error) => () => { const asked = { error, onerror: () => undefined }; queueMicrotask(() => asked.onerror()); return asked; };
const EMPTY = { objectStore: () => ({ getAllKeys: answers([]), get: answers(undefined) }) };

/** A transaction that still runs. `ends` is what the browser does when it ends it by itself: from then on each call throws that it has finished. */
class MadeUpTransaction {
  error: DOMException | null = null;
  over = false;
  oncomplete: () => void = () => undefined;
  onabort: () => void = () => undefined;
  private call(): void { if (this.over) throw FINISHED; }
  put = vi.fn(() => this.call());
  delete = vi.fn(() => this.call());
  commit = vi.fn(() => this.call());
  abort = vi.fn(() => { this.call(); this.over = true; });
  objectStore = () => this;
  ends(error: DOMException | null): void { [this.over, this.error] = [true, error]; }
}

/** The end of a save into a database with this transaction: "saved", "not yet", or why it failed. */
async function saving(change: MadeUpTransaction) {
  const opening = { result: { transaction: (_: string, how: string) => (how === "readonly" ? EMPTY : change) }, onsuccess: () => undefined };
  const opened = openStore("part", { open: () => opening } as unknown as IDBFactory);
  opening.onsuccess();
  let end: unknown = "not yet";
  void (await opened).save(TWO, [], LIST).then(() => (end = "saved"), (error: unknown) => (end = error));
  const settled = async () => { for (let turn = 0; turn < 20; turn++) await Promise.resolve(); return end; };
  return settled;
}

it.each([["the names of the files", { getAllKeys: fails(new Error("no names")), get: answers(undefined) }, "no names"], ["the list", { getAllKeys: answers([]), get: fails(new Error("no list")) }, "no list"]])(
  "does not open without %s, since a save could not be checked, and lets the database go", async (_, files, why) => {
    const close = vi.fn(), opening = { result: { transaction: () => ({ objectStore: () => files }), close }, onsuccess: () => undefined };
    const opened = openStore("part", { open: () => opening } as unknown as IDBFactory);
    opening.onsuccess();
    await expect(opened).rejects.toThrow(why);
    expect(close).toHaveBeenCalledOnce();
  });

it("asks the browser to have a save on the disk before it is confirmed", async () => {
  const transaction = vi.fn((_: string, how: string) => (how === "readonly" ? EMPTY : new MadeUpTransaction()));
  const opening = { result: { transaction }, onsuccess: () => undefined }, opened = openStore("part", { open: () => opening } as unknown as IDBFactory);
  opening.onsuccess();
  void (await opened).save(TWO, [], LIST);
  expect(transaction).toHaveBeenLastCalledWith("files", "readwrite", { durability: "strict" });
});

it("tells why the put failed, and not what `abort` throws after it", async () => {
  const change = new MadeUpTransaction(), refused = new DOMException("The value could not be cloned.", "DataCloneError");
  change.put.mockImplementationOnce(() => { change.ends(null); throw refused; });
  const end = await saving(change);
  expect(await end()).toBe(refused);
  expect(change.abort).toHaveBeenCalledOnce();
  expect(change.abort).toHaveReturnedTimes(0); // it threw
  change.onabort(); // the browser may still tell the end
  expect(await end()).toBe(refused);
});

it.each([["the next call", 1], ["the commit", 3]])("tells why the browser ended the transaction, and not that %s found it finished", async (_, last) => {
  const change = new MadeUpTransaction(); // as Chromium 159 does it for a key that is too large
  for (let put = 1; put < last; put++) change.put.mockImplementationOnce(() => undefined);
  change.put.mockImplementationOnce(() => change.ends(TOO_LARGE));
  const end = await saving(change);
  expect(await end()).toBe(TOO_LARGE);
  expect([change.put.mock.calls.length, change.commit.mock.calls.length]).toEqual([last, last === 3 ? 1 : 0]);
});

it("breaks a transaction off that still runs when a put fails, and is settled only at its end", async () => {
  const change = new MadeUpTransaction(), refused = new DOMException("The value could not be cloned.", "DataCloneError");
  change.put.mockImplementationOnce(() => undefined).mockImplementationOnce(() => { throw refused; });
  const end = await saving(change);
  expect([await end(), change.over, change.commit.mock.calls.length]).toEqual(["not yet", true, 0]);
  change.onabort();
  expect(await end()).toBe(refused);
});

it("tells the browser's reason when the save fails after everything was handed over", async () => {
  const change = new MadeUpTransaction(), full = new DOMException("", "QuotaExceededError");
  const end = await saving(change);
  expect(await end()).toBe("not yet");
  change.ends(full);
  change.onabort();
  expect(await end()).toBe(full);
});
