// What of LeafPeek's folder is kept in the browser, when it is saved, and what is done when that goes wrong. The folder, the store and the clock are given to it.
import { Broke } from "./broke.js";
import type { Keeping as Told } from "./messages.js";
import { unlessSilent } from "./silent.js";
import type { List, Store } from "./store.js";

/** A file of LeafPeek's folder: its path below it, its size, and when it was last changed, in milliseconds since 1970. */
export interface Found {
  path: string;
  size: number;
  changed: number;
}

/** What is needed of LeafPeek's folder. */
export interface Folder {
  walk(): Found[];
  /** A copy of its bytes. */
  read(path: string): Uint8Array;
  /** Also makes the folders that it lies in. */
  write(path: string, bytes: Uint8Array): void;
}

/** How the store is reached. */
export interface Stores {
  /** Makes an empty one when there is none. */
  open(): Promise<Store>;
  /** Null when there is none. */
  find(): Promise<Store | null>;
}

/** The most that is kept for one player. A page can say so before it is reached. */
export const MOST_KEPT = { bytes: 200_000_000, files: 2000 };

export const OPENING: Told = { state: "opening", why: null, lost: [], empty: false, files: 0, bytes: 0, savedAt: null };

const EVERY = 1000; // milliseconds from the beginning of one save to the next
const TIMES = 10; // and at least so many times as long as the last one took,
const LONGEST = 30_000; // but never longer than this after its end: a computer that slept in the middle of one makes it seem to have taken hours
const STUCK = 30_000; // milliseconds after which a save that has not ended is told
const AGAIN = 10_000; // milliseconds after a save that failed
const LEFT_OUT = "logs/"; // they can hold other players' names

/** The reason of a save when the browser takes no file of that size. More room on the disk does not help then, so a page can compare `why` with it. */
export const FILE_TOO_LARGE = "a file is too large for this browser";

/** Why something failed, for the player. Chromium gives no words of its own when there is no room, and for what is too large it tells only numbers of bytes. */
const words = (error: unknown): string => {
  if (typeof error === "string" && error) return error;
  const { name, message } = (error ?? {}) as Partial<Error>;
  if (name === "QuotaExceededError") return "there is no more room for this site: the disk is nearly full, or the browser allows no more";
  // It has no name of its own: Chromium and Firefox call it an UnknownError, "... too large (size=... bytes, max=... bytes)".
  if (error instanceof DOMException && /\btoo (large|big)\b/i.test(message ?? "")) return FILE_TOO_LARGE;
  return message || `the browser gave no reason${name ? ` (${name})` : ""}`;
};
const TAKEN_AWAY = "the browser has deleted what was kept, or lost it";
/** When it could not be loaded, which may be over at the next visit. Whether the browser still has what was kept is not known here. */
const notLoaded = (error: unknown): string => `${words(error).replace(/\.$/, "")}. LeafPeek has changed nothing of what was kept before. Reload the page to try again`;

export type Answer = "without the lost files" | "keep nothing";

export class Keeping {
  private store: Store | null = null;
  private told = OPENING;
  /** What the store holds, as the folder's files were then. Null for one of which only the path is known, so that it is written anew or taken away. */
  private saved = new Map<string, Found | null>();
  /** The save, or the search for a store that was lost, that is under way. */
  private saving: Promise<void> | null = null;
  private began = 0;
  private due = 0;
  /** When a lost store may be looked for. */
  private searchDue = 0;
  /** The times in the lists of the saves that failed since the last good one. Any of them can have reached the disk all the same. */
  private readonly tried = new Set<number>();
  /** Why the last save was not made, when nothing can be kept any more. */
  private missed: string | null = null;
  private answer: ((answer: Answer) => void) | null = null;
  /** What is still being deleted, because somebody has deleted a part of it. */
  private clearing: Promise<void> = Promise.resolve();

  /** @param stores is used once the lock is held
   * @param format the number of what this LeafPeek keeps
   * @param tell is called with each change */
  constructor(private readonly stores: Stores, private readonly folder: Folder, private readonly format: number, private readonly tell: (told: Told) => void,
    private readonly clock: () => number = () => performance.now(), private readonly date: () => number = Date.now) {}

  /** Puts what was kept into the folder. Until it is settled nothing may use the folder. It waits for the player's answer when it must not decide by itself, and never fails. */
  async load(): Promise<void> {
    let list: List | null, paths: string[];
    try {
      this.store = await this.stores.open();
      list = await this.store.list();
      if (list && !(list.format <= this.format)) {
        await this.ask({ state: "newer" });
        return this.stop("what is kept here is from a newer LeafPeek");
      }
      if (!(list?.files instanceof Map)) list = null;
      paths = await this.store.paths();
    } catch (error) {
      return this.stop(notLoaded(error));
    }
    const listed = list?.files ?? new Map<string, number>(), whole = new Map<string, Uint8Array>();
    // Of a file that is not listed nobody can say whether it belongs to the others, so it is not taken for good. Without a list that is each of them.
    const lost = paths.filter((path) => !listed.has(path)), all = listed.size + lost.length;
    try {
      for (const [path, size] of listed) {
        const bytes = await this.store.read(path).catch(unlessSilent);
        if (bytes instanceof Uint8Array && bytes.length === size) whole.set(path, bytes);
        else lost.push(path);
      }
    } catch (error) {
      return this.stop(notLoaded(error));
    }
    if (lost.length > 0 && this.store.lost() !== "deleted") {
      const answer = await this.ask({ state: "damaged", lost, files: all });
      if (answer === "keep nothing") return this.stop("you chose so");
    }
    // Somebody can have deleted it meanwhile, as in a tab of an earlier version that this one takes over from. Then none of it may come back, and the page must not mark it as kept again.
    if (this.store.lost() === "deleted") return this.stop(TAKEN_AWAY);
    try {
      for (const [path, bytes] of whole) this.folder.write(path, bytes);
      this.saved = new Map([...paths, ...listed.keys()].map((path) => [path, null]));
      const now = this.date();
      for (const file of this.kept()) if (whole.has(file.path)) this.saved.set(file.path, surely(file, now));
    } catch (error) {
      return this.stop(notLoaded(error)); // a folder that is there in part must never replace what is kept
    }
    this.say({ state: "on", lost: [], empty: list === null && paths.length === 0, savedAt: list?.savedAt ?? null, ...sum([...whole.values()].map(({ length }) => length)) });
  }

  /** The player's answer, in the states `newer` and `damaged`. */
  goOn(answer: Answer): void {
    this.answer?.(answer);
    this.answer = null;
  }

  /** Whether the last save was made, and LeafPeek's files are kept. */
  get on(): boolean {
    return this.told.state === "on";
  }

  /** Call it between two steps of LeafPeek, as often as you like. It begins a save when something changed and one is due, and does not wait for it.
   * When LeafPeek breaks over its files (`Broke`), this fails with it and nothing is saved. `soon` and `last` do the same. */
  look(): void {
    if (!this.saves) return;
    if (this.saving) {
      if (this.clock() - this.began >= STUCK) this.say({ state: "failing", why: "the browser has not finished the last save" }); // it goes on, and is told when it ends
      return;
    }
    if (this.store!.lost()) {
      if (this.clock() >= this.searchDue) this.search();
    } else if (this.clock() >= this.due) this.save();
  }

  /** As `look`, but does not wait until a save is due. */
  soon(): void {
    this.due = 0;
    this.look();
  }

  /** Saves whatever is not saved yet, for the last time: LeafPeek must have ended. Null when nothing is left to save, also when nothing was kept before this call, as the page has said then.
   * Null too when somebody has deleted what was kept: that is what was wanted. Else why it could not be. Then it can be called again. */
  async last(): Promise<string | null> {
    const why = await this.lastSave();
    await this.clearing; // the reader ends after this
    return why;
  }

  private async lastSave(): Promise<string | null> {
    if (!this.saves) return this.missed;
    await this.saving;
    if (this.store?.lost() === "closed") {
      this.search();
      await this.saving;
    }
    if (this.store && !this.store.lost()) this.save();
    await this.saving;
    if (this.store?.lost() === "deleted") { // before this call, or while it saved
      this.search();
      return null;
    }
    if (!this.saves) this.missed = this.told.why;
    return this.told.state === "on" ? null : this.told.why;
  }

  close(): void {
    this.store?.close();
    this.store = null;
  }

  private get saves(): boolean {
    return this.store !== null && ["on", "failing", "full"].includes(this.told.state);
  }

  private save(): void {
    const began = this.began = this.clock(), now = this.date();
    try {
      const found = this.kept(), size = sum(found.map((file) => file.size));
      if (size.bytes > MOST_KEPT.bytes || size.files > MOST_KEPT.files) {
        this.due = began + EVERY;
        return this.say({ state: "full", why: "it holds as much as LeafPeek keeps in a browser", ...size });
      }
      const changed = found.filter((file) => !same(file, this.saved.get(file.path)));
      const there = new Set(found.map(({ path }) => path)), gone = [...this.saved.keys()].filter((path) => !there.has(path));
      if (changed.length === 0 && gone.length === 0 && !this.store!.behind()) return this.say({ state: "on", why: null, ...size });
      const copies = new Map(changed.map(({ path }) => [path, this.folder.read(path)]));
      const list: List = { format: this.format, savedAt: now, files: new Map(found.map((file) => [file.path, copies.get(file.path)?.length ?? file.size])) };
      this.tried.add(now);
      this.saving = this.store!.save(copies, gone, list).then(() => {
        this.saved = new Map(found.map((file) => [file.path, surely(file, now)]));
        this.tried.clear();
        const ended = this.clock();
        this.due = Math.max(began + EVERY, Math.min(began + TIMES * (ended - began), ended + LONGEST));
        this.say({ state: "on", why: null, empty: false, savedAt: now, ...size });
      }).catch((error: unknown) => this.failed(error)).then(() => void (this.saving = null));
    } catch (error) {
      if (error instanceof Broke) throw error; // no save has failed: whoever runs LeafPeek takes its files out and starts it again
      this.failed(error);
    }
  }

  /** The state before stays in the store, whole. */
  private failed(error: unknown): void {
    this.due = this.clock() + AGAIN;
    this.say({ state: "failing", why: words(error) });
  }

  /** The store is lost. If its data are still there, it goes on with them. If they were deleted, nothing is written back: clearing the site's data is how a player removes them. */
  private search(): void {
    if (this.store!.lost() === "deleted") return this.stop(TAKEN_AWAY);
    this.began = this.clock();
    this.saving = this.found().then((found) => { if (!found) this.stop(TAKEN_AWAY); }).catch((error: unknown) => {
      this.searchDue = this.clock() + AGAIN;
      this.failed(error);
    }).then(() => void (this.saving = null));
  }

  /** Whether the store is there and holds the newest save. Then it takes the place of the lost one. */
  private async found(): Promise<boolean> {
    const store = await this.stores.find(), before = this.store!;
    let goesOn = false;
    try {
      goesOn = store !== null && await this.isNewest(store);
    } finally {
      // It can have been deleted during the search. The question also has the other copy deleted (pair.ts), so it is asked whatever was found.
      if (before.lost() === "deleted") goesOn = false;
      if (!goesOn) store?.close();
    }
    if (!goesOn) return false;
    this.store = store;
    before.close();
    return true;
  }

  private async isNewest(store: Store): Promise<boolean> {
    const savedAt = (await store.list())?.savedAt ?? null;
    if (savedAt === this.told.savedAt) return true;
    if (savedAt === null || !this.tried.has(savedAt)) return false;
    // The save that failed for us is there, whole. What its files were like is not known any more, so all are written anew.
    this.saved = new Map((await store.paths()).map((path) => [path, null]));
    this.say({ empty: false, savedAt });
    return true;
  }

  private kept(): Found[] {
    return this.folder.walk().filter(({ path }) => !path.startsWith(LEFT_OUT));
  }

  private ask(told: Partial<Told>): Promise<Answer> {
    const answered = new Promise<Answer>((answer) => (this.answer = answer));
    this.say(told);
    return answered;
  }

  /** From here on nothing is kept, and what the store holds stays as it is. */
  private stop(why: string): void {
    this.clearing = this.store?.cleared() ?? this.clearing;
    this.close();
    this.say({ state: "off", why, lost: [] });
  }

  private say(change: Partial<Told>): void {
    const told = { ...this.told, ...change };
    if (JSON.stringify(told) === JSON.stringify(this.told)) return;
    this.told = told;
    this.tell(told);
  }
}

const sum = (sizes: number[]) => ({ files: sizes.length, bytes: sizes.reduce((all, one) => all + one, 0) });
const same = (file: Found, before: Found | null | undefined): boolean => !!before && file.size === before.size && file.changed === before.changed;
/** One that changed in the very millisecond of the look can change once more within it, and nobody would see that. So it counts as unknown. */
const surely = (file: Found, now: number): Found | null => (file.changed === now ? null : file);
