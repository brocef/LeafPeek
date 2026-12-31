// LeafPeek's folder without its program, for keeping.test.ts and pair.test.ts.
import { vi } from "vitest";
import type { Folder } from "../../src/reader/keeping.js";
import { PART, partsIn } from "../../src/reader/store.js";
import { bytes, text } from "./made-up-store.js";

const part = (data: Uint8Array | undefined, number: number) => Buffer.from(data?.subarray(number * PART, (number + 1) * PART) ?? []);

/** Counts its changes as the real one does (rust/files/src/memory.rs). */
export class MadeUpFolder implements Folder {
  program = 1;
  /** `version`, `made` and each of `parts`: the numbers of the last change of any kind, of the one that made the file, and of the last one of each part. */
  readonly files = new Map<string, { data: Uint8Array; changed: number; version: number; made: number; parts: number[] }>();
  private version = 0;
  private coming = new Uint8Array();
  /** @param clock milliseconds since 1970 */
  constructor(private readonly clock: () => number) {}
  walk = () => ({ version: this.version, files: [...this.files].map(([path, { data, changed, version }]) => ({ path, size: data.length, changed, version })) });
  changed = vi.fn((path: string, since: number) => {
    const { made, parts } = this.files.get(path)!, all = made > since;
    return { all, parts: [...parts.keys()].filter((number) => all || parts[number] > since) };
  });
  read = vi.fn((path: string, at: number, length: number) => this.files.get(path)!.data.slice(at, at + length));
  take = vi.fn((path: string, size: number, at: number, data: Uint8Array) => {
    if (at === 0) this.coming = new Uint8Array(size);
    this.coming.set(data, at);
    if (at + data.length < size) return;
    this.write(path, this.coming);
    this.coming = new Uint8Array();
  });
  letGo = vi.fn(() => { this.coming = new Uint8Array(); });
  clear = vi.fn(() => this.files.clear());
  /** What it was told last of files that are held back. */
  holdBack = vi.fn<Folder["holdBack"]>();
  /** As LeafPeek writes a file: only the parts that have got other bytes count as changed. */
  write(path: string, data: Uint8Array): void {
    const old = this.files.get(path), number = ++this.version;
    const parts = Array.from({ length: partsIn(data.length) }, (_, one) => (part(old?.data, one).equals(part(data, one)) ? old!.parts[one] : number));
    this.files.set(path, { data: data.slice(), changed: this.clock(), made: old?.made ?? number, parts, version: old?.data.length === data.length && !parts.includes(number) ? old.version : number });
  }
  /** Another program has the files, and its numbers begin again. */
  anew(): void {
    const files = [...this.files];
    this.program += 1;
    this.version = 0;
    this.files.clear();
    for (const [path, { data }] of files) this.write(path, data);
  }
  /** Gives a file another name. It keeps its time, and is new at its path (`rename` in rust/files/src/memory.rs). */
  move(from: string, to: string): void {
    const file = this.files.get(from)!, number = ++this.version;
    this.files.delete(from);
    this.files.set(to, { ...file, version: number, made: number, parts: file.parts.map(() => number) });
  }
  put(path: string, what: string): void { this.write(path, bytes(what)); }
  all = () => Object.fromEntries([...this.files].map(([path, { data }]) => [path, text(data)]));
}
