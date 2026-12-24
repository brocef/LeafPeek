// One store made of two copies that lie in storages of their own. A browser that is killed while it writes can damage one of them, and then deletes it at its next start; the other one is whole.
// The two are never written at once. Where the copies lie is said in store.ts.
import { type After, answered, PATIENCE, Silent, timer, unlessSilent } from "./silent.js";
import { type Copy, FAR_AHEAD, type List, type Store } from "./store.js";

const AGAIN = 60_000; // milliseconds until a copy that could not be written is tried again
const FOR_A_FILE = 30_000; // milliseconds for the answer to the question for one file, which can be large. A save has no limit, since no other write may begin beside it.

const FOR_THE_PAGE = 3_000; // milliseconds for the page to say whether its mark is there

/** One copy, for one opening of the two. The store of an opening before goes on being asked while the copies are opened again, so it has its own. */
interface One {
  copy: Copy;
  /** Null when it is not there, or did not open. During a visit it is never made anew then: the player may just be clearing the site's data. */
  store: Store | null;
  /** It lacks something that the other one has. */
  behind: boolean;
}

/** What lies in one copy. */
interface Look {
  /** Higher in the newer copy. -1 for files without a list, -2 for nothing at all. */
  count: number;
  /** Its list has no count. It is of the version that knew one copy only and was online from 2026-12-23. A tab can still have that one, and save after this version did. */
  uncounted: boolean;
  /** When it was saved. */
  savedAt: number;
  format: number | undefined;
  /** Each listed file is there with its size, and no other. */
  whole: boolean;
}
const NOTHING = -2;

export class Pair {
  /** When a copy that could not be written may be written again. */
  private readonly due = new Map<Copy, number>();
  private told = false;
  private remembered = false;
  private readonly marked: () => Promise<boolean | undefined>;
  private readonly clock: () => number;
  private readonly after: After;
  private readonly warn: (line: string) => void;

  /** @param copies the first is taken where both are alike. With one alone, this is only that one.
   * @param given `marked` asks the page whether its own mark that something is kept is there now; undefined when it cannot say. The others are for a test */
  constructor(private readonly copies: readonly Copy[], given: { marked?: () => Promise<boolean | undefined>; clock?: () => number; after?: After; warn?: (line: string) => void } = {}) {
    this.marked = given.marked ?? (async () => undefined);
    this.clock = given.clock ?? (() => performance.now());
    this.after = given.after ?? timer;
    this.warn = given.warn ?? ((line) => console.warn(line));
  }

  /** Makes the copies that are not there, and writes nothing into any. Only what somebody has deleted in the first copy alone is deleted in the second one too. */
  async open(): Promise<Store> {
    return (await this.both((copy) => copy.open(), true))!;
  }

  /** Null when there is none. It makes none. */
  find(): Promise<Store | null> {
    return this.both((copy) => copy.find());
  }

  /** @param starts whether it is the start of a visit, where it may be that somebody has deleted the first copy alone */
  private async both(ask: (copy: Copy) => Promise<Store | null>, starts = false): Promise<Store | null> {
    const get = async (copy: Copy, how = ask) => {
      const store = await answered(how(copy), this.after, PATIENCE, (late) => late?.close());
      return store && this.patient(store);
    };
    /** Surely nothing lies there, as in a browser that refuses buckets. */
    const isMissing = async (copy: Copy) => {
      try {
        const store = await get(copy, () => copy.find());
        store?.close();
        return store === null;
      } catch {
        return false;
      }
    };
    if (this.copies.length === 1) return get(this.copies[0]);
    const ones = this.copies.map((copy): One => ({ copy, store: null, behind: false })), [first, second] = ones;
    let one: Look, two: Look, ahead = 0;
    try {
      first.store = await get(first.copy);
      one = await lookAt(first.store);
      try {
        second.store = await get(second.copy);
        two = await lookAt(second.store);
      } catch (error) {
        if (one.count === NOTHING && !await isMissing(second.copy)) throw error; // the second may hold everything
        second.store?.close();
        second.store = null;
        two = await lookAt(null);
        ahead = FAR_AHEAD; // the second can be ahead by some saves, and must not win over what the player sees from now on
        this.say(error);
      }
    } catch (error) {
      for (const { store } of ones) store?.close(); // the one that failed may be the newest, so the other one is not taken in its place
      throw error;
    }
    if (starts && one.count === NOTHING && two.count !== NOTHING && await this.wasDeleted(first.copy)) {
      for (const { store } of ones) store?.close();
      await answered(second.copy.remove(), this.after);
      await answered(first.copy.remove(), this.after); // with what it remembers, which is of no use any more
      return this.both(ask);
    }
    // Neither holds anything, as after a deletion that broke off near its end. What the first one still remembers would later make a damage look like a deletion.
    if (starts && one.count === NOTHING && two.count === NOTHING) await answered(first.copy.forget(), this.after).catch(() => undefined);
    if (!first.store && !second.store) return null;
    // Without a count in one of two lists only the time is left to tell, though a clock can be set back.
    const byTime = one.count >= 0 && two.count >= 0 && one.uncounted !== two.uncounted;
    let taken = !first.store || (byTime ? two.savedAt > one.savedAt : two.count > one.count) ? second : first;
    const [its, others] = taken === first ? [one, two] : [two, one];
    // Only the very save before may take the place of a damaged one. How old another is nobody knows, so then the player is asked (keeping.ts).
    if (!byTime && !its.whole && others.whole && others.count >= its.count - 1 && others.format === its.format) taken = taken === first ? second : first;
    for (const each of ones) each.behind = each !== taken && !(!byTime && one.count === two.count && (one.whole && two.whole || one.count === NOTHING));
    return this.storeOf(ones, Math.max(one.count, two.count, 0) + ahead);
  }

  /** A page of the version that knew one copy only, which was online from 2026-12-23, deletes the first copy and takes the page's mark. That can stand in a tab for long.
   * The mark alone does not tell it from a damage: it reaches the disk only some 5 seconds after a save, so a crash can lose it together with the first copy.
   * What the first copy remembers alone does not either: Chromium 159 can already keep each database in a file of its own (`IdbSqliteBackingStore`, not on yet), and then a damage takes the first copy only.
   * The page is asked only now, after the first copy was found empty: it can have been deleted while this page loaded its reader, and the mark goes after it. */
  private async wasDeleted(first: Copy): Promise<boolean> {
    try {
      return await answered(first.remembers(), this.after) && await answered(this.marked(), this.after, FOR_THE_PAGE) === false;
    } catch {
      return false;
    }
  }

  /** The same store, whose questions have the time limit. Once it was silent it is not asked again: with 2,000 files that would take hours. */
  private patient(store: Store): Store {
    let silent: Silent | null = null;
    const within = async <T>(ask: () => Promise<T>, limit = PATIENCE): Promise<T> => {
      if (silent) throw silent;
      try {
        return await answered(ask(), this.after, limit);
      } catch (error) {
        if (error instanceof Silent) silent = error;
        throw error;
      }
    };
    return {
      list: () => within(() => store.list()),
      paths: () => within(() => store.paths()),
      read: (path) => within(() => store.read(path), FOR_A_FILE),
      save: (changed, gone, list) => store.save(changed, gone, list),
      lost: () => store.lost(),
      behind: () => store.behind(),
      cleared: () => store.cleared(),
      close: () => store.close(),
    };
  }

  private storeOf(ones: readonly One[], count: number): Store {
    const there = ones.filter((one): one is One & { store: Store } => one.store !== null);
    const newest = () => there.find((one) => !one.behind)!.store; // one of them always is
    const late = () => there.filter((one) => one.behind && this.clock() >= (this.due.get(one.copy) ?? 0));
    let deleting: Promise<void> | null = null;

    /** Everything, for a copy of which it does not matter what it holds. */
    async function whole(into: Store, changed: ReadonlyMap<string, Uint8Array>, list: List): Promise<void> {
      const files = new Map(changed), from = newest();
      for (const [path, size] of list.files) {
        if (files.has(path)) continue;
        const bytes = await from.read(path);
        if (bytes?.length !== size) throw new Error(`${path} could not be read`);
        files.set(path, bytes);
      }
      await into.save(files, (await into.paths()).filter((path) => !list.files.has(path)), list);
    }

    return {
      list: () => newest().list(),
      paths: () => newest().paths(),
      read: (path) => newest().read(path),
      behind: () => late().length > 0,
      save: async (changed, gone, list) => {
        const next = { ...list, count: ++count }, failed: One[] = [], done: One[] = [];
        let why: unknown;
        // The one that is behind comes first. Else the only whole copy would be the one that is being written.
        for (const one of [...late(), ...there.filter(({ behind }) => !behind)]) {
          try {
            await (one.behind ? whole(one.store, changed, next) : one.store.save(changed, gone, next));
            if (one.copy === this.copies[0] && !this.remembered) {
              this.remembered = true; // once for each visit, whether it works or not
              await answered(one.copy.remember(), this.after).catch(() => undefined);
            }
            done.push(one);
          } catch (error) {
            failed.push(one);
            why = error;
          }
        }
        // Only now, and not once the first has it: a kill during the second write can damage the first one too, whose files the browser may still be tidying.
        if (done.length === 0) throw why;
        for (const one of done) one.behind = false;
        for (const one of failed) {
          one.behind = true;
          this.due.set(one.copy, this.clock() + AGAIN);
        }
        if (failed.length > 0) this.say(why);
      },
      lost: () => {
        const how = there.map(({ store }) => store.lost());
        if (!how.includes("deleted")) return how.includes("closed") ? "closed" : null;
        if (!deleting) {
          for (const { store } of there) store.close(); // the deleting waits for that
          // The first one last: what it remembers tells the next visit of a deletion that broke off.
          deleting = answered(ones.reduceRight((before, { copy }) => before.then(() => copy.remove()), Promise.resolve()), this.after)
            .catch((error: unknown) => this.warn(`LeafPeek could not delete a copy of what it kept: ${String(error)}`));
        }
        return "deleted";
      },
      cleared: async () => { await deleting; },
      close: () => there.forEach(({ store }) => store.close()),
    };
  }

  private say(error: unknown): void {
    if (this.told) return;
    this.told = true;
    this.warn(`LeafPeek keeps only one copy of its files in this browser for now, since the other one failed: ${String(error)}`);
  }
}

async function lookAt(store: Store | null): Promise<Look> {
  const list = await store?.list() ?? null, paths = await store?.paths() ?? [];
  if (list === null) return { count: paths.length === 0 ? NOTHING : -1, uncounted: false, savedAt: 0, format: undefined, whole: false };
  const files: unknown = list.files;
  let whole = files instanceof Map && files.size === paths.length;
  for (const path of whole ? paths : []) whole &&= (await store!.read(path).catch(unlessSilent))?.length === list.files.get(path);
  return { count: list.count ?? 0, uncounted: list.count === undefined, savedAt: list.savedAt, format: list.format, whole };
}
