// What JavaScript's `Map` and its order of texts do not do by themselves. After rust/market/src/ordered.rs, and after the map in small.rs: a `Map` that entries can be taken out of does for both.

/** Where a unit of a JavaScript text stands among the letters: the halves of letters beyond U+FFFF come after all others. */
const place = (unit: number): number => (unit < 0xd800 ? unit : unit < 0xe000 ? unit + 0x2000 : unit - 0x800);

/**
 * The order of two texts by their letters' codes, as Rust and SQLite have it: below 0 when the first comes first. JavaScript's own order, by units of 16 bits, is another one between a letter from U+E000 on and one
 * beyond U+FFFF, which is written as two units from U+D800 on.
 */
export function compareTexts(one: string, other: string): number {
  const length = Math.min(one.length, other.length);
  for (let at = 0; at < length; at += 1) {
    const [unit, its] = [one.charCodeAt(at), other.charCodeAt(at)];
    if (unit !== its) return place(unit) - place(its);
  }
  return one.length - other.length;
}

/**
 * A map whose keys are made of several values. Two keys are the same when `textOf` gives the same text for them, so that has to tell apart all that differs.
 *
 * It goes through its entries in the order in which their keys first came, and that order is part of many answers. A new value keeps the key's place; a key that was taken out and comes back stands at the end.
 */
export class Keyed<K, V> {
  readonly #textOf: (key: K) => string;
  readonly #entries = new Map<string, readonly [key: K, value: V]>();

  constructor(textOf: (key: K) => string, entries: Iterable<readonly [K, V]> = []) {
    this.#textOf = textOf;
    for (const [key, value] of entries) this.set(key, value);
  }

  get size(): number { return this.#entries.size; }

  get(key: K): V | undefined { return this.#entries.get(this.#textOf(key))?.[1]; }

  has(key: K): boolean { return this.#entries.has(this.#textOf(key)); }

  set(key: K, value: V): this {
    const text = this.#textOf(key);
    this.#entries.set(text, [this.#entries.get(text)?.[0] ?? key, value]);
    return this;
  }

  delete(key: K): boolean { return this.#entries.delete(this.#textOf(key)); }

  clear(): void { this.#entries.clear(); }

  /** Takes out those for which the function gives false. */
  retain(keep: (key: K, value: V) => boolean): void {
    for (const [text, [key, value]] of [...this.#entries]) if (!keep(key, value)) this.#entries.delete(text);
  }

  /** Another one with the same entries, in the same order. The values themselves are not copied. */
  copy(): Keyed<K, V> { return new Keyed(this.#textOf, this.entries()); }

  entries(): readonly (readonly [key: K, value: V])[] { return [...this.#entries.values()]; }

  keys(): K[] { return this.entries().map(([key]) => key); }

  values(): V[] { return this.entries().map(([, value]) => value); }
}
