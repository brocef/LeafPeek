// What of LeafPeek's folder is kept in the browser, when it is saved, and what is done when that goes wrong. The folder, the store and the clock are given to it.
import { Broke } from "./broke.js";
import type { Keeping as Told } from "./messages.js";
import { isKept, ownOf, type Plan, plan, ROWS } from "./room.js";
import { unlessSilent } from "./silent.js";
import { type Changed, IN_ONE, lengthOf, type List, PART, partsIn, type Store } from "./store.js";

/** A file of LeafPeek's folder: its path below it, its size, and when it was last changed, in milliseconds since 1970. */
export interface Found {
  path: string;
  size: number;
  changed: number;
  /** The number of its last change of any kind. A write of the same bytes is none, though it moves the time. */
  version: number;
}

/** What is needed of LeafPeek's folder. It counts its changes, and each has a higher number than those before it (rust/files/src/memory.rs). Nothing here waits. */
export interface Folder {
  /** Which program has the files now. With each new one the numbers of the changes begin again. */
  readonly program: number;
  /** Every file, and the number of the folder's last change: they have every change up to it, and none after it. */
  walk(): { version: number; files: Found[] };
  /** The parts of a file, by their numbers from 0, that have got other bytes since the folder had this number. `all`: the file is new at its path since then, and these are all its parts. */
  changed(path: string, since: number): { all: boolean; parts: number[] };
  /** A copy of so many bytes of a file, with memory of its own. They must lie in one piece of 64 KB, as each part does. */
  read(path: string, at: number, length: number): Uint8Array;
  /** Takes in a file of this size, piece by piece in their order, at most 1 MB at once. Also makes the folders that it lies in. The file takes its place with its last piece, and until then an old one
   * stays. An empty file has one piece without bytes. */
  take(path: string, size: number, at: number, bytes: Uint8Array): void;
  /** Gives back what came of a file that will not be finished. */
  letGo(): void;
  /** Empties the folder. */
  clear(): void;
  /** Says which files are held back, with the size that is kept of each, or null: they count so when LeafPeek asks whether something still has room (rust/host/src/plugins/room.rs). A new program knows of none. */
  holdBack(files: [path: string, kept: number | null][]): void;
}

/** Takes files in while a store is opened. Neither of the two ever fails. */
export interface Into {
  /** A piece of a file, as `Store.read` hands it over: the last one comes only when the file is whole. */
  take(path: string, size: number, at: number, bytes: Uint8Array): void;
  /** What came belongs to a store that is not the one that is opened. */
  none(): void;
}

/** How the store is reached. */
export interface Stores {
  /** Makes an empty one when there is none.
   * @param into gets those files of it that have to be read for the opening anyway, so that nobody reads them again. It can be none of them */
  open(into?: Into): Promise<Store>;
  /** Null when there is none. */
  find(): Promise<Store | null>;
}

/** The most that is kept of LeafPeek's own for one player: beyond it nothing at all is saved. A page can say so before it is reached. Large things and those that can be had again stop earlier, and plugins from files have a room of their own
 * (room.ts). */
export const MOST_KEPT = ROWS.small;
/** Bytes of LeafPeek's own files together above which the databases of LeafPeek's own plugins get nothing new. */
export const MOST_FOR_RECORDS = ROWS.databases.bytes;

export const OPENING: Told = { state: "opening", why: null, lost: [], other: null, empty: false, heldBack: [], files: 0, bytes: 0, savedAt: null };

const EVERY = 1000; // milliseconds from the beginning of one save to the next
const TIMES = 10; // and at least so many times as long as the last one took,
const LONGEST = 30_000; // but never longer than this after its end: a computer that slept in the middle of one makes it seem to have taken hours
const STUCK = 30_000; // milliseconds after which a save that has not ended is told
const AGAIN = 10_000; // milliseconds after a save that failed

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

export type Answer = "without the lost files" | "the older copy" | "keep nothing";

export class Keeping {
  private store: Store | null = null;
  private told = OPENING;
  /** What the store holds: of each file the number that the folder had when the state of its last confirmed save was taken. Null for one of which only the path is known, so that it is written anew or taken away. */
  private saved = new Map<string, number | null>();
  /** The files of that save, with their sizes. Of one that is held back it is the size that was kept last. */
  private kept: ReadonlyMap<string, number> = new Map();
  /** What the program was told of files that are held back, and which program that was. */
  private heldBack = "[]";
  private toldTo = 0;
  /** The program whose numbers these are. Those of another one say nothing. */
  private program: number | null = null;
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

  /** Puts what was kept into the folder. Until it is settled nothing may use the folder. It waits for the player's answer when it must not decide by itself, and never fails.
   * A file that is not whole never comes into the folder. The whole ones are there before the player has answered; when nothing is to be kept, the folder is empty afterwards. */
  async load(): Promise<void> {
    let list: List | null, paths: string[];
    /** The files that came whole into the folder with the opening, each with its size. */
    const came = new Map<string, number>();
    let takes = true;
    const none = (): void => {
      takes = false;
      came.clear();
      try {
        this.folder.clear();
      } catch { /* only a program that broke does not do it, and LeafPeek does not run in that one */ }
    };
    const stop = (why: string): void => {
      none();
      this.stop(why);
    };
    try {
      this.store = await this.stores.open({
        take: (path, size, at, bytes) => {
          if (!takes) return;
          try {
            this.folder.take(path, size, at, bytes);
            if (at + bytes.length === size) came.set(path, size);
          } catch {
            none(); // it is no error of the store's. All is read once more below, which tells it
          }
        },
        none,
      });
      takes = false;
      list = await this.store.list();
      if (list && !(list.format <= this.format)) {
        none();
        await this.ask({ state: "newer" });
        return this.stop("what is kept here is from a newer LeafPeek");
      }
      if (!(list?.files instanceof Map)) list = null;
      paths = await this.store.paths();
    } catch (error) {
      return stop(notLoaded(error));
    }
    let listed = list?.files ?? new Map<string, number>(), whole = new Map<string, number>();
    if ([...came].some(([path, size]) => listed.get(path) !== size)) none(); // they must be files of this very list
    // Of a file that is not listed nobody can say whether it belongs to the others, so it is not taken for good. Without a list that is each of them.
    const unlisted = () => paths.filter((path) => !listed.has(path)), all = listed.size + unlisted().length;
    /** Puts each listed file into the folder that did not come yet, and gives those that are not whole or not listed. */
    const reads = async (): Promise<string[]> => {
      const lost = unlisted();
      for (const [path, size] of listed) {
        if (came.has(path) || await this.loaded(path, size)) {
          whole.set(path, size);
          continue;
        }
        lost.push(path);
        this.folder.letGo();
      }
      return lost;
    };
    let lost: string[];
    try {
      lost = await reads();
    } catch (error) {
      return stop(this.store.lost() === "deleted" ? TAKEN_AWAY : notLoaded(error)); // a folder that is there in part must never replace what is kept
    }
    if (lost.length > 0 && this.store.lost() !== "deleted") {
      const other = this.store.other(), older = other === "did not open" ? null : other, has = lost.filter((path) => older?.files.has(path));
      const told = older && list && has.length > 0 ? { savedAt: older.savedAt, newest: list.savedAt, has } : null;
      const answer = await this.ask({ state: "damaged", lost, files: all, other: other === "did not open" ? other : told });
      if (answer === "keep nothing") return stop("you chose so");
      if (answer === "the older copy" && older) {
        const unreadable = () => stop(this.store!.lost() === "deleted" ? TAKEN_AWAY : notLoaded("the older copy could not be read"));
        none(); // nothing of the two may be mixed
        older.take();
        try {
          [list, paths] = [await this.store.list(), await this.store.paths()];
          [listed, whole] = [list!.files, new Map()];
          if ((await reads()).length > 0) return unreadable();
        } catch {
          return unreadable();
        }
      }
    }
    // Somebody can have deleted it meanwhile, as in a tab of an earlier version that this one takes over from. Then none of it may come back, and the page must not mark it as kept again.
    if (this.store.lost() === "deleted") return stop(TAKEN_AWAY);
    try {
      const { version } = this.folder.walk();
      this.saved = new Map([...paths, ...listed.keys()].map((path) => [path, whole.has(path) ? version : null]));
      this.kept = whole;
      this.program = this.folder.program;
    } catch (error) {
      return stop(notLoaded(error));
    }
    this.say({ state: "on", lost: [], other: null, empty: list === null && paths.length === 0, savedAt: list?.savedAt ?? null, ...ownOf(whole) });
  }

  /** Puts one file into the folder, and says whether it was there whole. One that cannot be read counts as not whole. But this fails when the folder does not take it, and when the browser has ended the
   * connection: no file is damaged for that. The error can come before `lost()` tells of the end, so the list is asked for once more. */
  private async loaded(path: string, size: number): Promise<boolean> {
    let refused: { why: unknown } | null = null;
    const whole = await this.store!.read(path, size, (at, bytes) => {
      try {
        this.folder.take(path, size, at, bytes);
      } catch (why) {
        refused = { why };
        throw why;
      }
    }).catch(async (error: unknown) => {
      if (refused) throw refused.why;
      unlessSilent(error);
      await this.store!.list();
      return false;
    });
    return whole;
  }

  /** The player's answer, in the states `newer` and `damaged`. For an older copy that nobody was told of it is none, and the question stays. */
  goOn(answer: Answer): void {
    if (answer === "the older copy" && (this.told.other === null || this.told.other === "did not open")) return;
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
    // A save is known by its time (`isNewest`), so it never has that of the one before it, whatever becomes of the computer's clock
    const began = this.began = this.clock(), date = this.date(), now = date === this.told.savedAt ? date + 1 : date;
    try {
      // All of this is taken in one go. LeafPeek goes on while the browser writes, and what changes then is not in this save.
      const { program } = this.folder, { version, files } = this.folder.walk(), one = this.store!.asOneValue(), unread = this.store!.unread();
      const found = files.filter(({ path }) => isKept(path)), planned = plan(new Map(found.map(({ path, size }) => [path, size])), this.kept), { held, heldBack } = planned;
      this.tellHeld(planned);
      const size = ownOf(planned.files);
      if (planned.full) {
        this.due = began + EVERY;
        return this.say({ state: "full", why: "it holds as much as LeafPeek keeps in a browser", heldBack, ...size });
      }
      const changed = new Map<string, Changed>();
      for (const file of found) {
        if (held.has(file.path)) continue;
        const since = (program === this.program && !unread.has(file.path) ? this.saved.get(file.path) : null) ?? null;
        if (since === null || file.version > since) changed.set(file.path, this.partsOf(file, one.has(file.path) ? null : since));
      }
      const gone = [...this.saved.keys()].filter((path) => !planned.files.has(path));
      if (changed.size === 0 && gone.length === 0 && !this.store!.behind()) return this.say({ state: "on", why: null, heldBack, ...size });
      const list: List = { format: this.format, savedAt: now, files: planned.files };
      this.tried.add(now);
      this.saving = this.store!.save(changed, gone, list).then(() => {
        // What was held back still has the number of its own last save, so that nothing is missing once there is room. The numbers of a program that broke say nothing of this one: then all of it is written.
        const before = (path: string) => (program === this.program ? this.saved.get(path) : null) ?? null;
        this.saved = new Map([...planned.files.keys()].map((path) => [path, held.has(path) ? before(path) : version])); // and not the number that the folder has by now
        this.kept = planned.files;
        this.program = program;
        this.tried.clear();
        const ended = this.clock();
        this.due = Math.max(began + EVERY, Math.min(began + TIMES * (ended - began), ended + LONGEST));
        this.say({ state: "on", why: null, empty: false, savedAt: now, heldBack, ...size });
      }).catch((error: unknown) => this.failed(error)).then(() => void (this.saving = null));
    } catch (error) {
      if (error instanceof Broke) throw error; // no save has failed: whoever runs LeafPeek takes its files out and starts it again
      this.failed(error);
    }
  }

  /** A program that is told anew counts these files as they are kept, and not as they lie in its memory. */
  private tellHeld({ held }: Plan): void {
    const files = [...held].sort(([one], [other]) => (one < other ? -1 : 1)), said = JSON.stringify(files), { program } = this.folder;
    if (said === (program === this.toldTo ? this.heldBack : "[]")) return;
    this.folder.holdBack(files);
    [this.heldBack, this.toldTo] = [said, program];
  }

  /** What a save gets of a file that has changed since this number, with copies of the bytes. Null: all of it, whatever has changed. */
  private partsOf({ path, size }: Found, since: number | null): Changed {
    const some = since === null || size <= IN_ONE ? null : this.folder.changed(path, since), all = some?.all ?? true;
    const numbers = all ? Array.from({ length: partsIn(size) }, (_, number) => number) : some!.parts;
    return { size, parts: new Map(numbers.map((number) => [number, this.folder.read(path, number * PART, lengthOf(number, size))])), all };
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
    const list = await store.list(), savedAt = list?.savedAt ?? null;
    if (savedAt === this.told.savedAt) return true;
    if (savedAt === null || !this.tried.has(savedAt)) return false;
    // The save that failed for us is there, whole. What its files were like is not known any more, so all are written anew.
    this.saved = new Map((await store.paths()).map((path) => [path, null]));
    this.kept = new Map(list!.files); // what is held back lies there with this size, and stays
    this.say({ empty: false, savedAt });
    return true;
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
    this.say({ state: "off", why, lost: [], other: null });
  }

  private say(change: Partial<Told>): void {
    const all = { ...this.told, ...change };
    // Whoever hears of it says that everything else is saved, which holds in this state alone
    const told = all.state === "on" ? all : { ...all, heldBack: [] };
    if (JSON.stringify(told) === JSON.stringify(this.told)) return;
    this.told = told;
    this.tell(told);
  }
}
