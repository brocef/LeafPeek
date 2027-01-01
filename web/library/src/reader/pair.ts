// One store made of two copies that lie in storages of their own. A browser that is killed while it writes can damage one of them, and then deletes it at its next start; the other one is whole.
// The two are never written at once. Where the copies lie is said in store.ts.
import type { Into } from "./keeping.js";
import { type After, answered, PATIENCE, Silent, timer, unlessSilent } from "./silent.js";
import { type Changed, type Copy, FAR_AHEAD, lengthOf, type List, type Older, PART, partsIn, type Store, wholeOf } from "./store.js";

const AGAIN = 60_000; // milliseconds until a copy that could not be written is tried again
const FOR_A_FILE = 30_000; // milliseconds for the next piece of a file, which can be a large file of version 0.4 whole. A save has no limit, since no other write may begin beside it.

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
  /** The list's files with their sizes. */
  files: ReadonlyMap<string, number>;
}
const NOTHING = -2;

export class Pair {
  /** When a copy that could not be written may be written again. */
  private readonly due = new Map<Copy, number>();
  /** The older copy, from the moment the player has chosen it until a save is made. The damaged one still has the higher count then, and must not be taken when the copies are looked for again. */
  private chosen: Copy | null = null;
  private told = false;
  private remembered = false;
  private readonly marked: () => Promise<boolean | undefined>;
  private readonly clock: () => number;
  private readonly after: After;
  private readonly warn: (line: string) => void;
  private readonly format: number;

  /** @param copies the first is taken where both are alike. With one alone, this is only that one.
   * @param given `marked` asks the page whether its own mark that something is kept is there now; undefined when it cannot say. `format` is the number of what this LeafPeek keeps. The others are for a test */
  constructor(private readonly copies: readonly Copy[], given: { marked?: () => Promise<boolean | undefined>; format?: number; clock?: () => number; after?: After; warn?: (line: string) => void } = {}) {
    this.marked = given.marked ?? (async () => undefined);
    this.format = given.format ?? 0;
    this.clock = given.clock ?? (() => performance.now());
    this.after = given.after ?? timer;
    this.warn = given.warn ?? ((line) => console.warn(line));
  }

  /** Makes the copies that are not there, and writes nothing into any. Only what somebody has deleted in the first copy alone is deleted in the second one too. */
  async open(into?: Into): Promise<Store> {
    return (await this.both((copy) => copy.open(), true, into))!;
  }

  /** Null when there is none. It makes none. */
  find(): Promise<Store | null> {
    return this.both((copy) => copy.find());
  }

  /** @param starts whether it is the start of a visit, where it may be that somebody has deleted the first copy alone
   * @param into gets the first copy's files while they are looked at, since that copy is taken nearly always */
  private async both(ask: (copy: Copy) => Promise<Store | null>, starts = false, into?: Into): Promise<Store | null> {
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
    let one: Look, two: Look, ahead = 0, unseen = false;
    try {
      first.store = await get(first.copy);
      one = await lookAt(first.store, into);
      try {
        second.store = await get(second.copy);
        two = await lookAt(second.store);
      } catch (error) {
        if (second.copy === this.chosen) throw error;
        unseen = !one.whole && !await isMissing(second.copy);
        if (unseen && one.count === NOTHING) throw error; // the second may hold everything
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
    const chosen = ones.find(({ copy, store }) => store && copy === this.chosen);
    const newest = chosen ?? (!first.store || (byTime ? two.savedAt > one.savedAt : two.count > one.count) ? second : first), older = newest === first ? second : first;
    const [its, others] = newest === first ? [one, two] : [two, one];
    // Only the very save before may take the place of a damaged one. How old another is nobody knows, so then the player is asked (keeping.ts).
    // It may be of a lower format, as after the first save of a new version: each LeafPeek opens older data. But of a newest one with a format that is too new for this LeafPeek nobody here can say that it is damaged.
    const mayStandIn = others.format === its.format || its.format !== undefined && its.format <= this.format && others.format !== undefined && others.format < its.format;
    const helps = others.whole && mayStandIn, taken = helps && !its.whole && !byTime && others.count >= its.count - 1 ? older : newest;
    // Also beside a newest one that is whole so far: its files can be read once more for LeafPeek's folder, and one can fail only then.
    const offer: Older | null = helps && taken === newest ? {
      savedAt: others.savedAt, files: others.files,
      take: () => { [older.behind, newest.behind, this.chosen] = [false, true, older.copy]; },
    } : null;
    if (taken !== first) into?.none();
    for (const each of ones) each.behind = each !== taken && !(!byTime && one.count === two.count && (one.whole && two.whole || one.count === NOTHING));
    return this.storeOf(ones, Math.max(one.count, two.count, 0) + ahead, unseen ? "did not open" : offer);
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

  /** The same store, whose questions have the time limit, and which tries a file that could not be read once more. Once it was silent it is not asked again: with 2,000 files that would take hours. */
  private patient(store: Store): Store {
    let silent: Silent | null = null;
    const within = async <T>(ask: () => Promise<T>): Promise<T> => {
      if (silent) throw silent;
      try {
        return await answered(ask(), this.after);
      } catch (error) {
        if (error instanceof Silent) silent = error;
        throw error;
      }
    };
    /** The time begins anew with each piece. After the limit no piece is handed on. */
    const once: Store["read"] = (path, size, take) => new Promise((done, fail) => {
      if (silent) return fail(silent);
      let over = false, stop = () => undefined as void;
      const wait = () => {
        stop();
        stop = this.after(FOR_A_FILE, () => {
          over = true;
          fail(silent = new Silent(FOR_A_FILE));
        });
      };
      wait();
      store.read(path, size, (at, bytes) => {
        if (over) throw silent;
        wait();
        take(at, bytes);
      }).finally(() => stop()).then(done, fail);
    });
    return {
      list: () => within(() => store.list()),
      paths: () => within(() => store.paths()),
      // One reading that failed is not yet a lost file: for that a whole copy would be given up, or the player asked. After a silence or a lost connection the second try fails at once.
      read: (path, size, take) => once(path, size, take).catch(() => once(path, size, take)),
      asOneValue: () => store.asOneValue(),
      save: (changed, gone, list) => store.save(changed, gone, list),
      lost: () => store.lost(),
      other: () => store.other(),
      unread: () => store.unread(),
      behind: () => store.behind(),
      cleared: () => store.cleared(),
      close: () => store.close(),
    };
  }

  private storeOf(ones: readonly One[], count: number, other: ReturnType<Store["other"]>): Store {
    const there = ones.filter((one): one is One & { store: Store } => one.store !== null);
    const newest = () => there.find((one) => !one.behind)!.store; // one of them always is
    const late = () => there.filter((one) => one.behind && this.clock() >= (this.due.get(one.copy) ?? 0));
    /** What `newest` could not give, until a save has brought all of it. One that was deleted may stay here: if it comes back, it is new, and is given whole anyway. */
    const unread = new Set<string>();
    let deleting: Promise<void> | null = null;

    /** Everything, for a copy of which it does not matter what it holds. It can lack a change that the other copy has, so what changed since then is not enough.
     * It fails when a file cannot be read, but only after it has tried all of them: then one save can bring all that are missing. */
    async function whole(into: Store, changed: ReadonlyMap<string, Changed>, list: List): Promise<void> {
      const files = new Map<string, Changed>(), from = newest(), before = (await from.list())?.files;
      let why: Error | null = null;
      for (const [path, size] of list.files) {
        const waits = changed.get(path), old = before?.get(path);
        if (waits?.all) {
          files.set(path, waits);
          continue;
        }
        // With the size of its own save, since the new one can have another
        const bytes = old === undefined ? null : await wholeOf(from, path, old).catch(async (error: unknown) => {
          unlessSilent(error);
          await from.list(); // fails when the browser has ended the connection: no file is damaged for that
          return null;
        });
        if (!bytes) unread.add(path);
        if (!bytes || !waits && old !== size) why ??= new Error(`${path} could not be read`);
        else if (!why) files.set(path, laidOver(path, bytes, size, waits?.parts ?? new Map()));
      }
      if (why) throw why;
      await into.save(files, (await into.paths()).filter((path) => !list.files.has(path)), list);
    }

    return {
      list: () => newest().list(),
      paths: () => newest().paths(),
      read: (path, size, take) => newest().read(path, size, take),
      // One that is behind gets every file whole anyway. If it counted, the good one would get whole files too, for as long as the other refuses.
      asOneValue: () => new Set(there.filter(({ behind }) => !behind).flatMap(({ store }) => [...store.asOneValue()])),
      other: () => other,
      unread: () => unread,
      behind: () => this.chosen !== null || late().length > 0, // a choice that no save holds would be asked for again at the next visit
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
            if (failed.push(one) === 1) why = error;
          }
        }
        // Only now, and not once the first has it: a kill during the second write can damage the first one too, whose files the browser may still be tidying.
        if (done.length === 0) throw why;
        this.chosen = null; // whoever took it has the highest count now
        for (const [path, { all }] of changed) if (all) unread.delete(path);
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

/** A file of which these parts are new, with all its parts. The old bytes are cut where it is shorter now. */
function laidOver(path: string, old: Uint8Array, size: number, parts: ReadonlyMap<number, Uint8Array>): Changed {
  const all = new Map<number, Uint8Array>();
  for (let number = 0; number < partsIn(size); number++) {
    const at = number * PART, end = at + lengthOf(number, size), part = parts.get(number) ?? (end <= old.length ? old.slice(at, end) : null);
    if (!part) throw new Error(`part ${number} of ${path} is not known`);
    all.set(number, part);
  }
  return { size, parts: all, all: true };
}

/** Fails when the browser has ended the connection: nobody knows then whether the copy is whole, and an older one must not stand in for it. */
async function lookAt(store: Store | null, into?: Into): Promise<Look> {
  const list = await store?.list() ?? null, paths = await store?.paths() ?? [];
  if (list === null) return { count: paths.length === 0 ? NOTHING : -1, uncounted: false, savedAt: 0, format: undefined, whole: false, files: new Map() };
  const files: unknown = list.files;
  let whole = files instanceof Map && files.size === paths.length;
  for (const path of whole ? paths : []) {
    whole &&= list.files.has(path) && await store!.read(path, list.files.get(path)!, (at, bytes) => into?.take(path, list.files.get(path)!, at, bytes)).catch(async (error: unknown) => {
      unlessSilent(error);
      await store!.list();
      return false;
    });
  }
  return { count: list.count ?? 0, uncounted: list.count === undefined, savedAt: list.savedAt, format: list.format, whole, files: list.files };
}
