// How many of each item were sold, by its name and its price for one. After rust/market/src/counts.rs. The order in which the items stand counts too, since the database gets them in it.
import { Keyed, compareTexts } from "./ordered.js";
import type { Sale } from "./rows.js";

/** An item, by its name and its price for one. */
export interface Sold {
  readonly name: string;
  readonly each: number;
}

export type Times = readonly [one: Sold, items: number];

/** An item and its price as a text, for `Keyed`. The number stands first, so a name can hold any sign. 0 and -0 are one number. */
export const soldText = ({ name, each }: Sold): string => `${each} ${name}`;

const isLeft = ([, items]: Times): boolean => items > 0;

export class Counts {
  readonly #counts: Keyed<Sold, number>;

  constructor(counts: Iterable<Times> = []) { this.#counts = new Keyed(soldText, counts); }

  static sold(sales: Iterable<Sale>): Counts {
    const found = new Counts();
    for (const { name, each, items } of sales) found.add({ name, each }, items);
    return found;
  }

  of(one: Sold): number { return this.#counts.get(one) ?? 0; }

  add(one: Sold, items: number): void { this.#counts.set(one, this.of(one) + items); }

  entries(): readonly Times[] { return this.#counts.entries(); }

  get isEmpty(): boolean { return this.#counts.size === 0; }

  /** One that is counted 0 times is the same as one that is missing. */
  equals(other: Counts): boolean {
    return this.entries().every(([one, items]) => other.of(one) === items) && other.entries().every(([one, items]) => this.of(one) === items);
  }

  /** First those that stand here, then those that only the other has, without those of which there is none. */
  #joined(other: Counts, both: (one: number, two: number) => number): Counts {
    const mine = this.entries().map(([one, items]): Times => [one, both(items, other.of(one))]);
    return new Counts([...mine, ...other.entries().filter(([one]) => !this.#counts.has(one))].filter(isLeft));
  }

  /** Of each the larger number. */
  most(other: Counts): Counts { return this.#joined(other, Math.max); }

  /** Of each both numbers together. */
  and(other: Counts): Counts { return this.#joined(other, (one, two) => one + two); }

  /** Less those of the other, which can leave some below 0. */
  less(other: Counts): Counts {
    const found = new Counts(this.entries());
    for (const [one, items] of other.entries()) found.add(one, -items);
    return found;
  }

  /** Without those of which none is left. */
  left(): Counts { return new Counts(this.entries().filter(isLeft)); }

  /** By name and price. */
  sorted(): Times[] { return [...this.entries()].sort(([one], [other]) => compareTexts(one.name, other.name) || one.each - other.each); }

  /** As the table `counted` has them. The version in Rust writes 1000.0 where this writes 1000, and each reads both. */
  written(): string { return JSON.stringify(this.entries().map(([{ name, each }, items]) => [name, each, items])); }

  /** What `written` gave, or null where the record is damaged. */
  static read(text: string): Counts | null {
    let list: unknown;
    try {
      list = JSON.parse(text);
    } catch {
      return null;
    }
    if (!Array.isArray(list)) return null;
    const found: Times[] = [];
    for (const one of list as unknown[]) {
      if (!Array.isArray(one) || one.length !== 3) return null;
      const [name, each, items] = one as unknown[];
      if (typeof name !== "string" || typeof each !== "number" || !Number.isFinite(each) || !Number.isSafeInteger(items)) return null;
      found.push([{ name, each }, items as number]);
    }
    return new Counts(found);
  }
}
