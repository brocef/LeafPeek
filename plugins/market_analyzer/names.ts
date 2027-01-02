// What the store keeps in memory of all visits, so that a new one makes nobody read the others again: for each item's name its ID, its category, when it was last seen and how often, and how many visits there are. After
// rust/market/src/names.rs.
//
// A visit is written again and again while its shop is open, and once more when the shop is seen again soon after. A lowest, a highest and a last sight cannot take a visit back, so only the older visits are summed up. The
// newest ones stand by themselves, each to be replaced.
import { type Field, compareFields } from "./field.js";

/** Visits that stand by themselves: more than anybody opens in the few minutes in which a visit can go on. */
export const APART = 100;

/** What the records say of one item's name, or of the name in one visit. */
export interface Name {
  /** The lowest and the highest ID that its records give: two different ones say that several items have the name. */
  readonly low: Field;
  readonly high: Field;
  /** "" when not known. */
  readonly category: Field;
  /** When it was last seen. */
  readonly seen: number;
  /** Its listings: alike rows of a visit are one. */
  readonly records: number;
  readonly rows: number;
}

/** The item's ID, or null where the records give none, or two. */
export const idOf = ({ low, high }: Name): Field => (compareFields(low, high) === 0 ? low : null);

const lower = (one: Field, other: Field): Field => (compareFields(other, one) < 0 ? other : one);
const higher = (one: Field, other: Field): Field => (compareFields(other, one) > 0 ? other : one);

/** What both say together. */
export function together(one: Name, other: Name): Name {
  const ids = one.low === null ? { low: other.low, high: other.high } : other.low === null ? { low: one.low, high: one.high } : { low: lower(one.low, other.low), high: higher(one.high, other.high) };
  return { ...ids, category: higher(one.category, other.category), seen: Math.max(one.seen, other.seen), records: one.records + other.records, rows: one.rows + other.rows };
}

/** Names in the order in which they were first met. */
export type ByName = ReadonlyMap<string, Name>;

/** Adds the names of a visit to what is there. */
function sum(names: ByName, into: Map<string, Name>): void {
  for (const [name, one] of names) {
    const kept = into.get(name);
    into.set(name, kept ? together(kept, one) : one);
  }
}

/** Everything that the store knows of all visits without reading them again. */
export class Names {
  /** Of all visits before `newest`. */
  readonly #older: Map<string, Name>;
  /** By the visit's number, the first one first: `write` takes none that would stand between them. */
  readonly #newest: Map<number, ByName>;
  #last: number;
  #visits: number;
  #records = 0;
  #rows = 0;
  readonly #apart: number;

  /** @param apart how many visits stand by themselves, `APART` but in a test */
  constructor(older: ByName, newest: ReadonlyMap<number, ByName>, visits: number, apart = APART) {
    this.#older = new Map(older);
    this.#newest = new Map([...newest].sort(([one], [other]) => one - other));
    this.#last = Math.max(-Infinity, ...newest.keys());
    this.#visits = visits;
    this.#apart = apart;
    this.#count();
  }

  get visits(): number { return this.#visits; }
  get records(): number { return this.#records; }
  get rows(): number { return this.#rows; }

  /** Takes in a visit as it was just stored. False when that cannot be done, since it is summed up with others: then all have to be read again. */
  write(visit: number, names: ByName): boolean {
    if (!this.#newest.has(visit)) {
      if (visit < this.#last) return false;
      this.#visits += 1;
      this.#last = visit;
    }
    this.#newest.set(visit, names);
    for (const [number, first] of this.#newest) {
      if (this.#newest.size <= this.#apart) break;
      this.#newest.delete(number);
      sum(first, this.#older);
    }
    this.#count();
    return true;
  }

  /** Every name with what all visits say of it. */
  every(): ByName {
    const found = new Map(this.#older);
    for (const names of this.#newest.values()) sum(names, found);
    return found;
  }

  #count(): void {
    [this.#records, this.#rows] = [0, 0];
    for (const names of [this.#older, ...this.#newest.values()]) {
      for (const { records, rows } of names.values()) [this.#records, this.#rows] = [this.#records + records, this.#rows + rows];
    }
  }
}
