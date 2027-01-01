// Where a player's files lie in the browser: one IndexedDB database for each part, `leafpeek:<part>`. Each save is one transaction, so it is whole or did not happen.
// Which files, and when, is said in keeping.ts. Only the reader that holds the part's lock (hold.ts) writes into it. A page can look what is there, and
// delete it, without the lock.
// A file of at most 64 KB lies under its path, and a larger one in parts of 4 KB, each under its path and number, so that a save writes only what has changed. A large file of version 0.4 and before is still one value
// under its path, until it changes. Which form a file has follows from what lies there, and not from the list.
// There are two such databases, in storages with files of their own, and pair.ts makes one store of them: when Chromium finds one storage's files damaged, it deletes all that lies in it.
import { type After, answered, PATIENCE, timer } from "./silent.js";

/** What one save holds. */
export interface List {
  /** `KEPT_FORMAT` of rust/host/src/in_browser.rs at that time. Look at it before anything else here: a newer one may hold other things. */
  format: number;
  /** Milliseconds since 1970. */
  savedAt: number;
  /** Each file's size, by its path below LeafPeek's folder. */
  files: Map<string, number>;
  /** One more with each save. It says which of two copies is newer, which `savedAt` cannot: a computer's clock can be set back. pair.ts writes it. */
  count?: number;
}

/** The bytes of one part, but for a file's last, which has what is left. SQLite's pages have as many. */
export const PART = 4096;
/** The most bytes of a file that is not cut into parts. */
export const IN_ONE = 65_536;
/** The most bytes that the browser is asked for at once, but for one value of version 0.4, which it gives only whole. */
const AT_ONCE = 1_048_576;

/** What a save knows of a file that has changed. */
export interface Changed {
  /** Of the whole file. */
  size: number;
  /** By their numbers from 0. Each has memory of its own: the browser stores all the memory that lies behind it. */
  parts: ReadonlyMap<number, Uint8Array>;
  /** These are all parts of the file. It must be so for one of at most `IN_ONE` bytes, and for one of `asOneValue`. */
  all: boolean;
}

/** A whole copy that is older than the damaged one that the store reads. */
export interface Older {
  /** When it was saved, in milliseconds since 1970. */
  savedAt: number;
  /** The size of each of its files. */
  files: ReadonlyMap<string, number>;
  /** From now on the store reads this copy, and its next save goes into the damaged one first, whole. Nothing is written yet. */
  take(): void;
}

export interface Store {
  /** Null when nothing was ever saved. */
  list(): Promise<List | null>;
  /** The path of each file that lies there, listed or not. */
  paths(): Promise<string[]>;
  /** Hands the file over in pieces, in their order, and says whether it is there whole with this size. An empty file has one piece without bytes. What `take` gets is a view that may lie in a larger piece of memory.
   * Of a file that is not whole some pieces can have come, but never the last one. When a reading fails and is tried again (pair.ts), all pieces come anew, from the first one on. */
  read(path: string, size: number, take: (at: number, bytes: Uint8Array) => void): Promise<boolean>;
  /** The files that lie there as one value, small ones too. Of these a save needs all parts. It changes only with a save that is confirmed. */
  asOneValue(): ReadonlySet<string>;
  /** Puts these files and the list there and takes the others away, all or nothing. Settled only once the disk has it, or nothing of it was done. */
  save(changed: ReadonlyMap<string, Changed>, gone: readonly string[], list: List): Promise<void>;
  /** Why nothing can be read or saved through this one any more, or null. `deleted`: somebody deletes the database. `closed`: the browser ended the connection, because it deleted the data, or
   * because one write of its own failed. Then the data are still there, and `findStore` tells the two apart. */
  lost(): "deleted" | "closed" | null;
  /** What is known of the other copy while the one that the store reads is damaged. `did not open`: it may be whole, and nobody could look. */
  other(): Older | "did not open" | null;
  /** Files that the good copy could not give for the one that is behind. A save needs all parts of these, also of one that has not changed: that mends the good copy, and then the other one can be made whole. */
  unread(): ReadonlySet<string>;
  /** One of its copies lacks something, and a save would bring it there now, also one without a change. So too from `take()` until a save is made. */
  behind(): boolean;
  /** Settled when nothing is being deleted any more. After `lost()` has said `deleted` that can take a moment, since the other copy goes too, and a worker that ends would cut it off. */
  cleared(): Promise<void>;
  close(): void;
}

/** A place where a part's database lies. */
export interface Copy {
  /** Makes an empty one when there is none. */
  open(): Promise<Store>;
  /** Null when there is none. */
  find(): Promise<Store | null>;
  /** Settled once it is gone, also when there was none. */
  remove(): Promise<void>;
  /** Remembers beside it that it held something, until `remove` or `forget`. When the browser deletes a storage whose files are damaged, that goes too; a page that deletes only the database leaves it. */
  remember(): Promise<void>;
  remembers(): Promise<boolean>;
  forget(): Promise<void>;
}

/** What is used of the browser's storage buckets, which Chrome and Edge have: storages beside the usual one, each with files of its own. */
interface Buckets {
  keys(): Promise<string[]>;
  open(name: string, how: { durability: "strict" }): Promise<{ indexedDB: IDBFactory }>;
}

/** What this browser keeps of one part. */
export interface Kept {
  part: string;
  /** The size of all its files, which lie there twice and are counted once; null when it could not be read. */
  bytes: number | null;
}

const NAME = "leafpeek:"; // before the part's
/** Before the part's, for an empty database that says that the part's own held something. The version that knew one copy only neither counts nor deletes it. */
const HAD = "leafpeek-had:";
const FILES = "files", LIST = "/list"; // no file's path begins with a stroke
/** What a count jumps by where the other copy can hold a higher one than is known. */
export const FAR_AHEAD = 1_000_000;
/** What the empty save of a deletion jumps by when a copy did not say its count, which may be many such jumps ahead. A thousand of these still fit into a number. */
const BEYOND_ALL = 2 ** 40;

const SECOND = "leafpeek-second"; // the bucket with the second copies of all parts
/** Each bucket that was opened, for as long as this worker lives. When only its `indexedDB` is held, no save into it is ever settled after some 60 MB (Chromium 140 and 159). */
const held = new Set<object>();

/** The storages that parts lie in, first the browser's usual one. Each gives its databases, or null when it is not there and must not be made. Only the usual one where the browser has no buckets.
 * Nothing else knows them, so whoever opens, counts or deletes what is kept asks here. */
function storages(): ((make: boolean) => Promise<IDBFactory | null>)[] {
  const { storageBuckets: buckets } = navigator as { storageBuckets?: Buckets };
  const usual = async () => indexedDB;
  if (!buckets) return [usual];
  return [usual, async (make) => {
    if (!make && !(await buckets.keys()).includes(SECOND)) return null; // opening it would make it
    const bucket = await buckets.open(SECOND, { durability: "strict" });
    held.add(bucket);
    return bucket.indexedDB;
  }];
}

/** The places of a part's copies. */
export function copiesOf(part: string): Copy[] {
  return storages().map((browsers) => {
    const gone = async (name: string) => {
      const there = await browsers(false);
      if (there) await settledBy(there.deleteDatabase(name));
    };
    return {
      open: async () => openStore(part, (await browsers(true))!),
      find: async () => {
        const there = await browsers(false);
        return there && findStore(part, there);
      },
      remove: async () => {
        await gone(NAME + part);
        await gone(HAD + part); // last: as long as it is there, a deletion that broke off can be told
      },
      remember: async () => settledBy((await browsers(true))!.open(HAD + part, 1)).then((database) => database.close()),
      remembers: async () => (await (await browsers(false))?.databases() ?? []).some(({ name }) => name === HAD + part),
      forget: () => gone(HAD + part),
    };
  });
}

/** How many parts a file of this size has. */
export const partsIn = (size: number): number => Math.ceil(size / PART);
/** How many bytes one of them has. */
export const lengthOf = (number: number, size: number): number => Math.min(PART, size - number * PART);

/** A whole file for a save. */
export function cut(bytes: Uint8Array): Changed {
  const parts = Array.from({ length: partsIn(bytes.length) }, (_, number): [number, Uint8Array] => [number, bytes.slice(number * PART, (number + 1) * PART)]);
  return { size: bytes.length, parts: new Map(parts), all: true };
}

/** The bytes of a file, or null when it is not there whole with this size. */
export async function wholeOf(store: Store, path: string, size: number): Promise<Uint8Array | null> {
  let bytes: Uint8Array | null = null; // only once the first piece has come is it known that something of that size is there
  const whole = await store.read(path, size, (at, piece) => (bytes ??= new Uint8Array(size)).set(piece, at));
  return whole ? bytes : null;
}

function settledBy<T>(request: IDBRequest<T>): Promise<T> {
  return new Promise((done, fail) => {
    request.onsuccess = () => done(request.result);
    request.onerror = () => fail(request.error);
  });
}

/** Opens a part's database, and makes it when there is none. */
export async function openStore(part: string, browsers: IDBFactory = indexedDB): Promise<Store> {
  return (await opened(part, true, browsers))!;
}

/** Opens a part's database, and gives null when there is none. It makes none. */
export function findStore(part: string, browsers: IDBFactory = indexedDB): Promise<Store | null> {
  return opened(part, false, browsers);
}

/** Each part that this browser keeps something of, in one copy or in both. */
export async function keptParts(): Promise<Kept[]> {
  const there = (await Promise.all(storages().map((browsers) => browsers(false)))).filter((browsers) => browsers !== null);
  const names = (await Promise.all(there.map((browsers) => browsers.databases()))).flat().flatMap(({ name }) => (name?.startsWith(NAME) ? [name.slice(NAME.length)] : []));
  return (await Promise.all([...new Set(names)].map((part) => sizeOf(part, there)))).filter((kept) => kept !== null);
}

/** Null when somebody has deleted it meanwhile. */
async function sizeOf(part: string, there: IDBFactory[]): Promise<Kept | null> {
  const lists = (await Promise.all(there.map(async (browsers) => {
    let store: Store | null = null;
    try {
      store = await findStore(part, browsers);
      return store && { list: await store.list() };
    } catch {
      return { list: null }; // it is there all the same, and can be deleted
    } finally {
      store?.close();
    }
  }))).filter((one) => one !== null);
  if (lists.length === 0) return null;
  const [newest] = lists.flatMap(({ list }) => (list?.files instanceof Map ? [list] : [])).sort((one, two) => (two.count ?? 0) - (one.count ?? 0));
  return { part, bytes: newest ? [...newest.files.values()].reduce((all, one) => all + one, 0) : null };
}

/** Deletes everything that this browser keeps of a part, in both copies, also when there is nothing. Settled once it is gone; a reader that writes into it ends its save first, lets it go, and writes
 * nothing more. It waits as long as another tab holds on to it, which one that hangs does until it is closed, so look at the time. It fails when the browser refuses.
 *
 * A copy that is left alone counts as the only whole one at the next visit (pair.ts), and the data would be back. So first each copy gets an empty save, newer than all before, and only when both have
 * it are they deleted: if the browser is killed in between, whatever is left is empty. A copy that cannot take it goes first, while the empty save of the other one still stands.
 * What the first copy remembers goes after such a second copy, since it may be all that tells of a deletion by an old page (`wasDeleted` in pair.ts), and before such a first copy: left over without it,
 * it would make a later save that only the second copy took look deleted.
 * @param copies and `after` are given by a test */
export async function deleteKept(part: string, copies: readonly Copy[] = copiesOf(part), after: After = timer): Promise<void> {
  // These limits only end the wait for the empty saves. The deleting itself has none.
  const found = await Promise.all(copies.map(async (copy) => {
    let store: Store | null = null;
    try {
      store = await answered(copy.find(), after, PATIENCE, (late) => late?.close());
      const count = (await answered(store ? store.list() : Promise.resolve(null), after))?.count ?? 0;
      return { copy, store, count, paths: await answered(store ? store.paths() : Promise.resolve([]), after), reached: true };
    } catch {
      return { copy, store, count: 0, paths: [], reached: false };
    }
  }));
  // Its format stays 1: it holds no file, and each version can read it.
  // Far ahead, since a reader that still runs may save until it hears of the deleting.
  const empty: List = { format: 1, savedAt: Date.now(), files: new Map(), count: Math.max(...found.map(({ count }) => count)) + (found.every(({ reached }) => reached) ? FAR_AHEAD : BEYOND_ALL) };
  const emptied = await Promise.all(found.map(async ({ store, paths, reached }) => {
    try {
      if (reached && store) await answered(store.save(new Map(), paths, empty), after);
      return reached;
    } catch {
      return false;
    } finally {
      store?.close();
    }
  }));
  const [first] = copies, full = copies.filter((_, n) => !emptied[n]);
  await allRemoved(full.filter((copy) => copy !== first)); // when it is refused, nothing after it is done
  await answered(first.forget(), after).catch(() => undefined);
  await allRemoved(full.filter((copy) => copy === first));
  await allRemoved(copies.filter((_, n) => emptied[n]));
}

/** Asks for all at once, so that a reader lets them all go, and fails only when each has ended. */
async function allRemoved(copies: Copy[]): Promise<void> {
  const refused = (await Promise.allSettled(copies.map((copy) => copy.remove()))).find((one) => one.status === "rejected");
  if (refused) throw refused.reason;
}

function opened(part: string, make: boolean, browsers: IDBFactory): Promise<Store | null> {
  return new Promise((done, fail) => {
    let none = false;
    const opening = browsers.open(NAME + part, 1);
    opening.onupgradeneeded = () => { // there was none
      if (make) return void opening.result.createObjectStore(FILES);
      none = true;
      opening.transaction!.abort(); // and with it goes the new one
    };
    opening.onerror = () => (none ? done(null) : fail(opening.error));
    opening.onsuccess = () => storeOf(opening.result).then(done, fail);
  });
}

/** All keys that are paths. Numbers come before texts in a database, and lists such as a part's key after them. */
const PATHS = () => IDBKeyRange.bound("", [], false, true);
/** The keys of a file's parts from this number on. */
const partsFrom = (path: string, number: number) => IDBKeyRange.bound([path, number], [path, Infinity]);

/** The sizes that a list names. Null for no list, or one that is none. */
export const sizesIn = (list: List | null | undefined): ReadonlyMap<string, number> | null => (list?.files instanceof Map ? list.files : null);

/** Fails when a save would leave a file that is not whole, before anything of it is put. What it cannot know is that a part has other bytes and was not given.
 * @param one the files that lie there as one value
 * @param before the sizes of the last confirmed save, or null without one */
export function checked(changed: ReadonlyMap<string, Changed>, gone: readonly string[], list: List, one: ReadonlySet<string>, before: ReadonlyMap<string, number> | null): void {
  for (const [path, size] of list.files) if (!changed.has(path) && before?.get(path) !== size) throw new Error(`${path} is listed with another size than it has, or is not there`);
  for (const path of gone) if (list.files.has(path)) throw new Error(`${path} is listed and is to go`);
  for (const [path, { size, parts, all }] of changed) {
    const count = partsIn(size), old = before?.get(path);
    if (list.files.get(path) !== size) throw new Error(`${path} is listed with another size than was given`);
    if (all ? parts.size !== count : size <= IN_ONE || one.has(path) || old === undefined) throw new Error(`${path} was not given whole`);
    if (!all) { // each part that is new, or has another length than before
      for (let number = Math.floor(Math.min(size, old!) / PART); number < count; number++) {
        if (!parts.has(number) && lengthOf(number, size) !== lengthOf(number, old!)) throw new Error(`part ${number} of ${path} has another length and was not given`);
      }
    }
    for (const [number, { length }] of parts) if (!(Number.isInteger(number) && number >= 0 && number < count && length === lengthOf(number, size))) throw new Error(`part ${number} of ${path} does not fit`);
  }
}

/** A small file, as it is stored. */
function joined({ size, parts }: Changed): Uint8Array {
  const bytes = new Uint8Array(size);
  for (const [number, part] of parts) bytes.set(part, number * PART);
  return bytes;
}

async function storeOf(database: IDBDatabase): Promise<Store> {
  let lost: ReturnType<Store["lost"]> = null;
  database.onclose = () => (lost = "closed");
  database.onversionchange = ({ newVersion }) => { // somebody deletes it, or a newer LeafPeek changes it: let them
    lost = newVersion === null ? "deleted" : "closed";
    database.close();
  };

  const asked = <T>(ask: (files: IDBObjectStore) => IDBRequest<T>) => new Promise<T>((done, fail) => {
    const request = ask(database.transaction(FILES, "readonly").objectStore(FILES));
    request.onsuccess = () => done(request.result);
    request.onerror = () => fail(request.error);
  });

  let one: Set<string>, sizes: ReadonlyMap<string, number> | null;
  try {
    sizes = sizesIn(await asked<List | undefined>((files) => files.get(LIST)));
    one = new Set((await asked((files) => files.getAllKeys(PATHS()))).map(String).filter((path) => path !== LIST));
  } catch (error) {
    database.close();
    throw error;
  }

  return {
    list: async () => (await asked<List | undefined>((files) => files.get(LIST))) ?? null,
    paths: async () => {
      const paths = (await asked((files) => files.getAllKeys(PATHS()))).map(String).filter((path) => path !== LIST), there = new Set(paths);
      // Of the files in parts one key each: a large file has some thousands.
      for (let from = IDBKeyRange.lowerBound([]); ;) {
        const key = await asked((files) => files.getKey(from)) as [string, number] | undefined;
        if (!key) return [...there];
        there.add(key[0]);
        from = IDBKeyRange.lowerBound([key[0], Infinity], true);
      }
    },
    read: async (path, size, take) => {
      const value = await asked<unknown>((files) => files.get(path));
      if (value !== undefined) { // parts beside it are left over: version 0.4 does not know them, and what it writes is newer
        if (!(value instanceof Uint8Array && value.length === size)) return false;
        let at = 0;
        do take(at, value.subarray(at, at + AT_ONCE)); while ((at += AT_ONCE) < size);
        return true;
      }
      const count = partsIn(size), most = AT_ONCE / PART;
      if (count === 0 || await asked((files) => files.count(partsFrom(path, 0))) !== count) return false;
      for (let first = 0; first < count; first += most) {
        const last = Math.min(first + most, count) - 1;
        const parts = await asked<unknown[]>((files) => files.getAll(IDBKeyRange.bound([path, first], [path, last])));
        if (parts.length !== last - first + 1) return false;
        const piece = new Uint8Array(Math.min(AT_ONCE, size - first * PART));
        for (const [n, part] of parts.entries()) {
          if (!(part instanceof Uint8Array && part.length === lengthOf(first + n, size))) return false;
          piece.set(part, n * PART);
        }
        take(first * PART, piece);
      }
      return true;
    },
    asOneValue: () => one,
    save: (changed, gone, list) => new Promise((done, fail) => {
      checked(changed, gone, list, one, sizes);
      const next = new Map(list.files); // as it is put, whatever becomes of the list meanwhile
      const change = database.transaction(FILES, "readwrite", { durability: "strict" });
      let thrown: unknown = null;
      /** What went wrong first. When the browser ends the transaction by itself, it keeps its reason there, and the next call throws only that the transaction has finished. When `abort` ends it, there is none. */
      const reason = () => change.error ?? thrown ?? new Error("the browser broke off the save");
      // A request that fails ends the whole transaction by itself, as long as nobody holds its error back.
      change.oncomplete = () => {
        const now = new Set(one); // and not the same one, which somebody may still hold
        for (const [path, { size }] of changed) size <= IN_ONE ? now.add(path) : now.delete(path);
        for (const path of gone) now.delete(path);
        [one, sizes] = [now, next];
        done();
      };
      change.onabort = () => fail(reason());
      try {
        const files = change.objectStore(FILES);
        // Nothing here waits for an answer, so the browser cannot end the transaction too early.
        for (const [path, file] of changed) {
          const small = file.size <= IN_ONE;
          files.delete(partsFrom(path, small ? 0 : partsIn(file.size))); // the other form, or what lies behind the new end
          if (small) files.put(joined(file), path);
          else {
            files.delete(path);
            for (const [number, part] of file.parts) files.put(part, [path, number]);
          }
        }
        for (const path of gone) {
          files.delete(path);
          files.delete(partsFrom(path, 0));
        }
        files.put(list, LIST);
        change.commit();
      } catch (error) {
        thrown = error;
        try {
          change.abort(); // what was put before it must not stay
        } catch {
          fail(reason()); // the browser has ended it already, and nothing of it stays
        }
      }
    }),
    lost: () => lost,
    other: () => null,
    unread: () => new Set(),
    behind: () => false,
    cleared: async () => undefined,
    close: () => database.close(),
  };
}
