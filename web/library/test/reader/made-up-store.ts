// A store without a browser, for keeping.test.ts and pair.test.ts.
import { type Mock, vi } from "vitest";
import type { List, Store } from "../../src/reader/store.js";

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
  lost = () => this.gone;
  close: Mock<() => void> = vi.fn();
  /** As an earlier visit left it. */
  fill(files: Record<string, string>, format = 1): void {
    this.files = new Map(Object.entries(files).map(([path, what]) => [path, bytes(what)]));
    this.held = { format, savedAt: 5, files: new Map([...this.files].map(([path, data]) => [path, data.length])) };
  }
  all = () => Object.fromEntries([...this.files].map(([path, data]) => [path, text(data)]));
}
