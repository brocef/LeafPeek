// Where a player's files lie in the browser: one IndexedDB database for each part, `leafpeek:<part>`. Each save is one transaction, so it is whole or did not happen.
// Which files, and when, is said in keeping.ts. Only the reader that holds the part's lock (hold.ts) opens it.

/** What one save holds. */
export interface List {
  /** `KEPT_FORMAT` of leafpeek/host/in_browser.py at that time. Look at it before anything else here: a newer one may hold other things. */
  format: number;
  /** Milliseconds since 1970. */
  savedAt: number;
  /** Each file's size, by its path below LeafPeek's folder. */
  files: Map<string, number>;
}

export interface Store {
  /** Null when nothing was ever saved. */
  list(): Promise<List | null>;
  /** The path of each file that lies there, listed or not. */
  paths(): Promise<string[]>;
  /** Undefined when it is not there. */
  read(path: string): Promise<Uint8Array | undefined>;
  /** Puts these files and the list there and takes the others away, all or nothing. Settled only once the disk has it, or nothing of it was done. */
  save(changed: ReadonlyMap<string, Uint8Array>, gone: readonly string[], list: List): Promise<void>;
  /** Why nothing can be read or saved through this one any more, or null. `deleted`: somebody deletes the database. `closed`: the browser ended the connection, because it deleted the data, or
   * because one write of its own failed. Then the data are still there, and `findStore` tells the two apart. */
  lost(): "deleted" | "closed" | null;
  close(): void;
}

const FILES = "files", LIST = "/list"; // no file's path begins with a stroke

/** Opens a part's database, and makes it when there is none. */
export async function openStore(part: string, browsers: IDBFactory = indexedDB): Promise<Store> {
  return (await opened(part, true, browsers))!;
}

/** Opens a part's database, and gives null when there is none. It makes none. */
export function findStore(part: string, browsers: IDBFactory = indexedDB): Promise<Store | null> {
  return opened(part, false, browsers);
}

function opened(part: string, make: boolean, browsers: IDBFactory): Promise<Store | null> {
  return new Promise((done, fail) => {
    let none = false;
    const opening = browsers.open(`leafpeek:${part}`, 1);
    opening.onupgradeneeded = () => { // there was none
      if (make) return void opening.result.createObjectStore(FILES);
      none = true;
      opening.transaction!.abort(); // and with it goes the new one
    };
    opening.onerror = () => (none ? done(null) : fail(opening.error));
    opening.onsuccess = () => done(storeOf(opening.result));
  });
}

function storeOf(database: IDBDatabase): Store {
  let lost: ReturnType<Store["lost"]> = null;
  database.onclose = () => (lost = "closed");
  database.onversionchange = () => { // somebody deletes it: let them
    lost = "deleted";
    database.close();
  };

  const asked = <T>(ask: (files: IDBObjectStore) => IDBRequest<T>) => new Promise<T>((done, fail) => {
    const request = ask(database.transaction(FILES, "readonly").objectStore(FILES));
    request.onsuccess = () => done(request.result);
    request.onerror = () => fail(request.error);
  });

  return {
    list: async () => (await asked<List | undefined>((files) => files.get(LIST))) ?? null,
    paths: async () => (await asked((files) => files.getAllKeys())).map(String).filter((path) => path !== LIST),
    read: (path) => asked<Uint8Array | undefined>((files) => files.get(path)),
    save: (changed, gone, list) => new Promise((done, fail) => {
      const change = database.transaction(FILES, "readwrite", { durability: "strict" });
      let refused: unknown = null;
      // Only these two end it. A request that fails ends the whole transaction by itself, as long as nobody holds its error back.
      change.oncomplete = () => done();
      change.onabort = () => fail(refused ?? change.error ?? new Error("the browser broke off the save"));
      try {
        const files = change.objectStore(FILES);
        for (const [path, bytes] of changed) files.put(bytes, path);
        for (const path of gone) files.delete(path);
        files.put(list, LIST);
        change.commit();
      } catch (error) {
        refused = error; // what was put before it must not stay
        change.abort();
      }
    }),
    lost: () => lost,
    close: () => database.close(),
  };
}
