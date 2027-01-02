// How often the store was written, by which whoever keeps an answer knows when to ask anew. After `changes`, `changes_of_others`, `changes_but_looks` and `written_of` in rust/market/src/store.rs.
export class Changes {
  #visits = 0;
  #looks = 0;
  /** At which count anything can have changed last, since another file was opened. */
  #everything = 0;
  /** Of each seller whose visits were written: how often, at which count last, and which items those visits ever had. A visit that is written again can have lost one. */
  readonly #sellers = new Map<string, { many: number; last: number; readonly names: Set<string> }>();
  /** How often looks at shops with this title were written. */
  readonly #titles = new Map<string, number>();

  /** All of them. It only ever goes up. */
  get all(): number { return this.#visits + this.#looks; }

  /** Those of all sellers' visits but this one's: what is built from visits without a seller's own rows stays as it is while only that one's shop is written. A look is no visit. */
  ofOthers(seller: string | null): number { return this.#visits - (seller === null ? 0 : this.#sellers.get(seller)?.many ?? 0); }

  /** All but the looks with this title: what leaves those out stays as it is while only they are written. */
  butLooks(title: string | null): number { return this.all - (title === null ? 0 : this.#titles.get(title) ?? 0); }

  /**
   * Whose visits were written since there were so many changes, the newest first, and the items that those visits had in this run. null: another file was opened since, and nothing is known.
   */
  since(count: number): readonly { readonly seller: string; readonly names: ReadonlySet<string> }[] | null {
    if (this.#everything > count) return null;
    return [...this.#sellers].filter(([, { last }]) => last > count).sort(([, one], [, other]) => other.last - one.last).map(([seller, { names }]) => ({ seller, names }));
  }

  visit(seller: string, names: Iterable<string>): void {
    this.#visits += 1;
    const its = this.#sellers.get(seller) ?? { many: 0, last: 0, names: new Set<string>() };
    for (const name of names) its.names.add(name);
    [its.many, its.last] = [its.many + 1, this.all];
    this.#sellers.set(seller, its);
  }

  look(title: string): void {
    this.#looks += 1;
    this.#titles.set(title, (this.#titles.get(title) ?? 0) + 1);
  }

  /** Another file was opened, or the same one as it was before. */
  everything(): void {
    this.#visits += 1;
    this.#everything = this.all;
  }
}
