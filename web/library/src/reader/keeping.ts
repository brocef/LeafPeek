// What of LeafPeek's folder is kept in the browser, when it is saved, and what is done when that goes wrong. The folder, the store and the clock are given to it.
import type { Keeping as Told } from "./messages.js";
import type { List, Store } from "./store.js";

/** A file of LeafPeek's folder: its path below it, its size, and when it was last changed, in milliseconds since 1970. */
export interface Found {
  path: string;
  size: number;
  changed: number;
}

/** What is needed of Python's folder. */
export interface Folder {
  walk(): Found[];
  /** A copy of its bytes. */
  read(path: string): Uint8Array;
  /** Also makes the folders that it lies in. */
  write(path: string, bytes: Uint8Array): void;
}

/** The most that is kept for one player (section 9 of the official web app's spec). A page can say so before it is reached. */
export const MOST_KEPT = { bytes: 200_000_000, files: 2000 };

export const OPENING: Told = { state: "opening", why: null, lost: [], empty: false, files: 0, bytes: 0, savedAt: null };

const EVERY = 1000; // milliseconds from the beginning of one save to the next
const TIMES = 10; // and at least so many times as long as the last one took
const AGAIN = 10_000; // milliseconds after a save that failed
const LEFT_OUT = "logs/"; // they can hold other players' names

const words = (error: unknown): string => {
  const { name, message } = (error ?? {}) as Partial<Error>;
  return message || name || String(error);
};
/** When the browser let the store go under us. */
const TAKEN_AWAY = "the browser has deleted what was kept, or lost it";

export type Answer = "without the lost files" | "keep nothing";

export class Keeping {
  private store: Store | null = null;
  private told = OPENING;
  /** What the store holds, as the folder's files were then. Null for one of which only the path is known, so that it is written anew or taken away. */
  private saved = new Map<string, Found | null>();
  private saving: Promise<void> | null = null;
  private due = 0;
  private answer: ((answer: Answer) => void) | null = null;

  /** @param open opens the store, once the lock is held
   * @param format the number of what this LeafPeek keeps
   * @param tell is called with each change */
  constructor(private readonly open: () => Promise<Store>, private readonly folder: Folder, private readonly format: number, private readonly tell: (told: Told) => void,
    private readonly clock: () => number = () => performance.now(), private readonly date: () => number = Date.now) {}

  /** Puts what was kept into the folder. Until it is settled nothing may use the folder. It waits for the player's answer when it must not decide by itself, and never fails. */
  async load(): Promise<void> {
    let list: List | null, paths: string[];
    try {
      this.store = await this.open();
      list = await this.store.list();
      if (list && !(list.format <= this.format)) {
        await this.ask({ state: "newer" });
        return this.stop("what is kept here is from a newer LeafPeek");
      }
      if (!(list?.files instanceof Map)) list = null;
      paths = await this.store.paths();
    } catch (error) {
      return this.stop(words(error));
    }
    const listed = list?.files ?? new Map<string, number>(), whole = new Map<string, Uint8Array>();
    // Without a list nobody can say which files belong together, so none is taken for good.
    const lost = list ? [] : [...paths];
    for (const [path, size] of listed) {
      const bytes = await this.store.read(path).catch(() => undefined);
      if (bytes instanceof Uint8Array && bytes.length === size) whole.set(path, bytes);
      else lost.push(path);
    }
    if (lost.length > 0) {
      const answer = await this.ask({ state: "damaged", lost, files: Math.max(listed.size, lost.length) });
      if (answer === "keep nothing") return this.stop("you chose so");
    }
    try {
      for (const [path, bytes] of whole) this.folder.write(path, bytes);
      this.saved = new Map([...paths, ...listed.keys()].map((path) => [path, null]));
      const now = this.date();
      for (const file of this.kept()) if (whole.has(file.path)) this.saved.set(file.path, surely(file, now));
    } catch (error) {
      return this.stop(words(error)); // a folder that is there in part must never replace what is kept
    }
    this.say({ state: "on", lost: [], empty: list === null && paths.length === 0, savedAt: list?.savedAt ?? null, ...sum([...whole.values()].map(({ length }) => length)) });
  }

  /** The player's answer, in the states `newer` and `damaged`. */
  goOn(answer: Answer): void {
    this.answer?.(answer);
    this.answer = null;
  }

  /** Call it between two steps of LeafPeek, as often as you like. It begins a save when something changed and one is due, and does not wait for it. */
  look(): void {
    if (this.saves && !this.saving && this.clock() >= this.due) this.save();
  }

  /** Saves whatever is not saved yet, for the last time: LeafPeek must have ended. Null when nothing is left to save, else why it could not be. Then it can be called again. */
  async last(): Promise<string | null> {
    await this.saving;
    if (!this.saves) return null; // the page has said that nothing is kept
    this.save();
    await this.saving;
    return this.told.state === "on" || !this.saves ? null : this.told.why;
  }

  close(): void {
    this.store?.close();
    this.store = null;
  }

  private get saves(): boolean {
    return this.store !== null && ["on", "failing", "full"].includes(this.told.state);
  }

  private save(): void {
    const began = this.clock(), now = this.date();
    try {
      const found = this.kept(), size = sum(found.map((file) => file.size));
      if (size.bytes > MOST_KEPT.bytes || size.files > MOST_KEPT.files) {
        this.due = began + EVERY;
        return this.say({ state: "full", why: "it holds as much as LeafPeek keeps in a browser", ...size });
      }
      const changed = found.filter((file) => !same(file, this.saved.get(file.path)));
      const there = new Set(found.map(({ path }) => path)), gone = [...this.saved.keys()].filter((path) => !there.has(path));
      if (changed.length === 0 && gone.length === 0) return this.say({ state: "on", why: null, ...size });
      const copies = new Map(changed.map(({ path }) => [path, this.folder.read(path)]));
      const list: List = { format: this.format, savedAt: now, files: new Map(found.map((file) => [file.path, copies.get(file.path)?.length ?? file.size])) };
      this.saving = this.store!.save(copies, gone, list).then(() => {
        this.saved = new Map(found.map((file) => [file.path, surely(file, now)]));
        this.due = began + Math.max(EVERY, TIMES * (this.clock() - began));
        this.say({ state: "on", why: null, savedAt: now, ...size });
      }).catch((error: unknown) => this.failed(error)).then(() => void (this.saving = null));
    } catch (error) {
      this.failed(error);
    }
  }

  /** The state before stays in the store, whole. */
  private failed(error: unknown): void {
    if (this.store?.lost()) return this.stop(TAKEN_AWAY); // nothing is written back: clearing the site's data is how a player removes them
    this.due = this.clock() + AGAIN;
    this.say({ state: "failing", why: words(error) });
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
