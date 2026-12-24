// Stores without a browser, for keeping.test.ts, pair.test.ts and deleting.test.ts.
import { type Mock, vi } from "vitest";
import type { Copy, List, Store } from "../../src/reader/store.js";

export const bytes = (text: string) => new TextEncoder().encode(text);
export const text = (data: Uint8Array | undefined) => data && new TextDecoder().decode(data);

export class MadeUpStore implements Store {
  held: List | null = null;
  files = new Map<string, Uint8Array>();
  gone: ReturnType<Store["lost"]> = null;
  refuses: Error | null = null;
  /** Which files cannot be read. */
  unreadable = new Set<string>();
  /** Saves wait for `settle` when this is set. */
  waits = false;
  settle: () => void = () => undefined;
  list = async () => this.held;
  paths = async () => [...this.files.keys()];
  read = async (path: string) => { if (this.unreadable.has(path)) throw new Error("NotReadableError"); return this.files.get(path); };
  save = vi.fn(async (changed: ReadonlyMap<string, Uint8Array>, gone: readonly string[], list: List) => {
    if (this.waits) await new Promise<void>((done) => (this.settle = done));
    if (this.refuses) throw this.refuses;
    for (const [path, data] of changed) this.files.set(path, data);
    for (const path of gone) this.files.delete(path);
    this.held = list;
  });
  isBehind = false;
  behind = () => this.isBehind;
  cleared: () => Promise<void> = async () => undefined;
  lost = () => this.gone;
  close: Mock<() => void> = vi.fn();
  /** As an earlier visit left it. */
  fill(files: Record<string, string>, format = 1): void {
    this.files = new Map(Object.entries(files).map(([path, what]) => [path, bytes(what)]));
    this.held = { format, savedAt: 5, files: new Map([...this.files].map(([path, data]) => [path, data.length])) };
  }
  all = () => Object.fromEntries([...this.files].map(([path, data]) => [path, text(data)]));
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
