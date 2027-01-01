// Stores without a browser, for keeping.test.ts, pair.test.ts and deleting.test.ts.
import { type Mock, vi } from "vitest";
import { type Changed, checked, type Copy, IN_ONE, lengthOf, type List, PART, partsIn, sizesIn, type Store } from "../../src/reader/store.js";

export const bytes = (text: string) => new TextEncoder().encode(text);
export const text = (data: Uint8Array | undefined) => data && new TextDecoder().decode(data);

export class MadeUpStore implements Store {
  held: List | null = null;
  /** What lies there as one value. */
  files = new Map<string, Uint8Array>();
  /** What lies there in parts, by their numbers. */
  parts = new Map<string, Map<number, Uint8Array>>();
  gone: ReturnType<Store["lost"]> = null;
  refuses: Error | null = null;
  /** Which files cannot be read. */
  unreadable = new Set<string>();
  /** Saves wait for `settle` when this is set. */
  waits = false;
  settle: () => void = () => undefined;
  /** As the real one, which answers nothing once its connection has ended. */
  private answers(): void {
    if (this.gone) throw new DOMException("The database connection is closing.", "InvalidStateError");
  }
  list = async () => { this.answers(); return this.held; };
  paths = async () => [...new Set([...this.files.keys(), ...this.parts.keys()])];
  /** The bytes of a file in either form, or undefined. A part that is missing leaves a hole of nothing. */
  bytesOf(path: string): Uint8Array | undefined {
    const parts = this.parts.get(path);
    return this.files.get(path) ?? (parts && Uint8Array.from([...parts].sort(([one], [two]) => one - two).flatMap(([, part]) => [...part])));
  }
  read: Store["read"] = async (path, size, take) => {
    this.answers();
    if (this.unreadable.has(path)) throw new Error("NotReadableError");
    const data = this.files.get(path), parts = this.parts.get(path);
    if (!data && parts) { // as the real one, which finds a part of a wrong length only when it comes to it
      if (parts.size !== partsIn(size)) return false;
      for (let number = 0; number < parts.size; number++) {
        const part = parts.get(number);
        if (part?.length !== lengthOf(number, size)) return false;
        take(number * PART, part);
      }
      return true;
    }
    if (data?.length !== size) return false;
    take(0, data);
    return true;
  };
  asOneValue = () => new Set(this.files.keys());
  /** As the real one: it refuses the same, and what lies behind the new end goes. */
  save = vi.fn(async (changed: ReadonlyMap<string, Changed>, gone: readonly string[], list: List) => {
    this.answers();
    if (this.waits) await new Promise<void>((done) => (this.settle = done));
    if (this.refuses) throw this.refuses;
    checked(changed, gone, list, this.asOneValue(), sizesIn(this.held));
    for (const [path, { size, parts, all }] of changed) {
      if (all) this.unreadable.delete(path); // what is written anew lies elsewhere
      const now = new Map([...this.parts.get(path) ?? [], ...parts].filter(([number]) => number < partsIn(size)));
      if (size > IN_ONE) {
        this.files.delete(path);
        this.parts.set(path, now);
        continue;
      }
      this.parts.delete(path);
      this.files.set(path, Uint8Array.from([...parts].flatMap(([, part]) => [...part])));
    }
    for (const path of gone) for (const form of [this.files, this.parts]) form.delete(path);
    this.held = list;
  });
  other = () => null;
  unread = () => new Set<string>();
  isBehind = false;
  behind = () => this.isBehind;
  cleared: () => Promise<void> = async () => undefined;
  lost = () => this.gone;
  close: Mock<() => void> = vi.fn();
  /** As an earlier visit left it. */
  fill(files: Record<string, string>, format = 1): void {
    this.parts.clear();
    this.files = new Map(Object.entries(files).map(([path, what]) => [path, bytes(what)]));
    this.held = { format, savedAt: 5, files: new Map([...this.files].map(([path, data]) => [path, data.length])) };
  }
  all = () => Object.fromEntries([...this.files.keys(), ...this.parts.keys()].map((path) => [path, text(this.bytesOf(path))]));
}

/** A place for one copy. `there` is what lies in it, and null when nothing does. */
export class Place implements Copy {
  there: MadeUpStore | null = null;
  open = vi.fn(async (): Promise<Store> => (this.there ??= new MadeUpStore()));
  find = vi.fn(async (): Promise<Store | null> => this.there);
  /** Whether it remembers that it held something. */
  had = false;
  remember = vi.fn(async () => { this.had = true; });
  remembers = vi.fn(async () => this.had);
  forget = vi.fn(async () => { this.had = false; });
  remove = vi.fn(async () => { [this.there, this.had] = [null, false]; });
  /** As a save with this count left it. */
  holds(count: number, files: Record<string, string>): MadeUpStore {
    this.there = new MadeUpStore();
    this.there.fill(files);
    this.there.held = { ...this.there.held!, count, savedAt: count };
    return this.there;
  }
}

/** Once everything that waits for nothing else is done. */
export const settled = async () => { for (let turn = 0; turn < 100; turn++) await Promise.resolve(); };
