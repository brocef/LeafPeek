// One store made of two copies that lie in storages of their own. A browser that is killed while it writes can damage one of them, and then deletes it at its next start; the other one is whole.
// The two are never written at once. Where the copies lie is said in store.ts.
import type { Copy, List, Store } from "./store.js";

const AGAIN = 60_000; // milliseconds until a copy that could not be written is tried again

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
  format: number | undefined;
  /** Each listed file is there with its size, and no other. */
  whole: boolean;
}
const NOTHING = -2;

export class Pair {
  /** When a copy that could not be written may be written again. */
  private readonly due = new Map<Copy, number>();
  private told = false;

  /** @param copies the first is taken where both are alike. With one alone, this is only that one. */
  constructor(private readonly copies: readonly Copy[], private readonly clock: () => number = () => performance.now(), private readonly warn: (line: string) => void = (line) => console.warn(line)) {}

  /** Makes the copies that are not there, and writes nothing into any. */
  async open(): Promise<Store> {
    return (await this.both((copy) => copy.open()))!;
  }

  /** Null when there is none. It makes none. */
  find(): Promise<Store | null> {
    return this.both((copy) => copy.find());
  }

  private async both(get: (copy: Copy) => Promise<Store | null>): Promise<Store | null> {
    if (this.copies.length === 1) return get(this.copies[0]);
    const ones = this.copies.map((copy): One => ({ copy, store: null, behind: false })), [first, second] = ones;
    let one: Look, two: Look;
    try {
      first.store = await get(first.copy);
      one = await lookAt(first.store);
      try {
        second.store = await get(second.copy);
        two = await lookAt(second.store);
      } catch (error) {
        if (one.count === NOTHING) throw error; // the second may hold everything
        second.store?.close();
        second.store = null;
        two = await lookAt(null);
        this.say(error);
      }
    } catch (error) {
      for (const { store } of ones) store?.close(); // the one that failed may be the newest, so the other one is not taken in its place
      throw error;
    }
    if (!first.store && !second.store) return null;
    let taken = !first.store || two.count > one.count ? second : first;
    const [its, others] = taken === first ? [one, two] : [two, one];
    // Only the very save before may take the place of a damaged one. How old another is nobody knows, so then the player is asked (keeping.ts).
    if (!its.whole && others.whole && others.count >= its.count - 1 && others.format === its.format) taken = taken === first ? second : first;
    for (const each of ones) each.behind = each !== taken && !(one.count === two.count && (one.whole && two.whole || one.count === NOTHING));
    return this.storeOf(ones, Math.max(one.count, two.count, 0));
  }

  private storeOf(ones: readonly One[], count: number): Store {
    const there = ones.filter((one): one is One & { store: Store } => one.store !== null);
    const newest = () => there.find((one) => !one.behind)!.store; // one of them always is
    const late = () => there.filter((one) => one.behind && this.clock() >= (this.due.get(one.copy) ?? 0));
    let deleting = false;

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
          deleting = true;
          for (const { store } of there) store.close(); // the deleting waits for that
          for (const { copy } of ones) copy.remove().catch((error: unknown) => this.warn(`LeafPeek could not delete a copy of what it kept: ${String(error)}`));
        }
        return "deleted";
      },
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
  if (list === null) return { count: paths.length === 0 ? NOTHING : -1, format: undefined, whole: false };
  const files: unknown = list.files;
  let whole = files instanceof Map && files.size === paths.length;
  for (const path of whole ? paths : []) whole &&= (await store!.read(path).catch(() => undefined))?.length === list.files.get(path);
  return { count: list.count ?? 0, format: list.format, whole };
}
