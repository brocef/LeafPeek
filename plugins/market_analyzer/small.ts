// How many there are of each. After `Counted` in rust/market/src/small.rs; the map beside it there is `Keyed` in ordered.ts.
import { Keyed } from "./ordered.js";

/** A count for each. One that is counted 0 times is an entry too, and is equal to one that is missing. */
export class Counted<K> {
  readonly #textOf: (one: K) => string;
  readonly #counts: Keyed<K, number>;

  /** @param textOf as for `Keyed` */
  constructor(textOf: (one: K) => string, counts: Iterable<readonly [K, number]> = []) {
    this.#textOf = textOf;
    this.#counts = new Keyed(textOf, counts);
  }

  /** Each of these once. */
  static of<K>(textOf: (one: K) => string, them: Iterable<K>): Counted<K> {
    const found = new Counted(textOf);
    for (const one of them) found.add(one, 1);
    return found;
  }

  get size(): number { return this.#counts.size; }

  count(one: K): number { return this.#counts.get(one) ?? 0; }

  has(one: K): boolean { return this.#counts.has(one); }

  set(one: K, times: number): void { this.#counts.set(one, times); }

  add(one: K, times: number): void { this.set(one, this.count(one) + times); }

  /** Raises a count to this one, if it is lower. One that was not there is there afterwards. */
  atLeast(one: K, times: number): void { this.set(one, Math.max(this.count(one), times)); }

  /** Of each the smaller count, without those that are missing from either. */
  common(other: Counted<K>): Counted<K> {
    const both = this.entries().map(([one, times]) => [one, Math.min(times, other.count(one))] as const);
    return new Counted(this.#textOf, both.filter(([, times]) => times > 0));
  }

  /** Each as often as it was counted. */
  elements(): K[] { return this.entries().flatMap(([one, times]) => Array.from({ length: times }, () => one)); }

  /** Takes out those for which the function gives false. */
  retain(keep: (one: K, times: number) => boolean): void {
    for (const [one, times] of this.entries()) if (!keep(one, times)) this.#counts.delete(one);
  }

  clear(): void { this.#counts.clear(); }

  entries(): readonly (readonly [one: K, times: number])[] { return this.#counts.entries(); }

  keys(): K[] { return this.#counts.keys(); }

  equals(other: Counted<K>): boolean {
    return this.entries().every(([one, times]) => other.count(one) === times) && other.entries().every(([one, times]) => this.count(one) === times);
  }
}
