// The sums of a day a second time, with loops over plain objects and without SQL: what `market_analyzer/store/days.ts` writes is held against it, row by row. Written from sections 3 and 5 of the spec of "The Market Analyzer is written
// with the plugin kit". Slow, and only for stores of a few visits.

const DAY = 86_400;

export interface Item { id: number; isStack: boolean; spot: number | null }
export interface ModelRow { item: number; price: number; bundle: number; count: number; sold: 0 | 1; rows: number }
export interface ModelSale { item: number; each: number; pieces: number }
export interface ModelPiece { item: number; price: number; bundle: number; stats: number; left: number; sold: 0 | 1; ended: number | null }
/** A visit, or a look at a shop whose seller did not read: `seller` is null then. */
export interface ModelVisit { id: number; seller: number | null; world: number | null; title: string | null; seen: number; own: 0 | 1 | null; rows: ModelRow[]; sales: ModelSale[]; pieces: ModelPiece[] }

/** Always the same numbers for one seed (splitmix32). */
export function chance(seed: number): (below: number) => number {
  return (below) => {
    seed = (seed + 0x9e3779b9) | 0;
    let z = seed;
    z = Math.imul(z ^ (z >>> 16), 0x21f0aaad);
    z = Math.imul(z ^ (z >>> 15), 0x735a2d97);
    return ((z ^ (z >>> 15)) >>> 0) % below;
  };
}

type Sums = (number | null)[][];
/** What a list of things has under each key, in the order in which the keys come. */
function grouped<T>(all: readonly T[], key: (one: T) => unknown[]): T[][] {
  const groups = new Map<string, T[]>();
  for (const one of all) {
    const its = JSON.stringify(key(one));
    groups.set(its, [...(groups.get(its) ?? []), one]);
  }
  return [...groups.values()];
}
const sum = (all: readonly number[]): number => all.reduce((many, one) => many + one, 0);
const most = (all: readonly number[]): number => Math.max(0, ...all);
const upwards = (all: readonly number[]): number[] => [...all].sort((one, other) => one - other);
/** The middle one, or the mean of the two in the middle. */
function middle(all: readonly number[]): number {
  const sorted = upwards(all), half = sorted.length / 2;
  return Number.isInteger(half) ? (sorted[half - 1]! + sorted[half]!) / 2 : sorted[Math.floor(half)]!;
}
/** The quarters, by the place in the order: (shops - 1) / 4 and three times as much, rounded down and to the nearest. */
const lowerQuarter = (all: readonly number[]): number => upwards(all)[Math.floor((all.length - 1) / 4)]!;
const upperQuarter = (all: readonly number[]): number => upwards(all)[Math.floor((3 * (all.length - 1)) / 4 + 0.5)]!;

export class Model {
  readonly #items: Map<number, Item>;
  readonly #visits: ModelVisit[];
  readonly #looks: ModelVisit[];

  constructor(items: readonly Item[], all: readonly ModelVisit[]) {
    this.#items = new Map(items.map((one) => [one.id, one]));
    this.#visits = all.filter(({ seller }) => seller !== null);
    this.#looks = all.filter(({ seller }) => seller === null);
  }

  /** The world for which it counts, or null for none of several. 0 is "not known". */
  #worldOf(one: ModelVisit): number | null {
    if (one.world !== null) return one.world;
    if (one.seller === null) return 0;
    const worlds = new Set(this.#visits.filter((other) => other.seller === one.seller && other.world !== null).map((other) => other.world!));
    return worlds.size > 1 ? null : ([...worlds][0] ?? 0);
  }

  /** The price for one, or null where a bundle has nothing in it. Of throwing stars the stack is the one, whatever stands there as its bundle. */
  #each({ item, price, bundle }: { item: number; price: number; bundle: number }): number | null { return this.#items.get(item)!.isStack ? price : bundle === 0 ? null : price / bundle; }
  #isForSpot(item: number, each: number): boolean {
    const { spot } = this.#items.get(item)!;
    return spot !== null && each >= spot;
  }
  /** Whether both can be of one shop by their title and world: the worlds are the same, or one of them nobody knows. A visit that can be in one of several worlds counts nowhere, and so is no other's shop. */
  #isOneShop(one: ModelVisit, other: ModelVisit): boolean {
    const [here, there] = [this.#worldOf(one), this.#worldOf(other)];
    return one.title === other.title && here !== null && there !== null && (here === there || here === 0 || there === 0);
  }

  /** Whether another look of the day shows this row under the same title and in a world that was read. Then that one counts, and a look whose world did not read is the same shop a second time. */
  static #isShownWithWorld(look: ModelVisit, looks: readonly ModelVisit[], is: (row: ModelRow) => boolean): boolean {
    return look.seller === null && look.world === null && looks.some((other) => other.world !== null && other.title === look.title && other.rows.some((row) => row.rows > 0 && is(row)));
  }

  static #on(all: readonly ModelVisit[], day: number): ModelVisit[] { return all.filter(({ seen }) => seen >= day * DAY && seen < (day + 1) * DAY); }
  static #after(all: readonly ModelVisit[], day: number): ModelVisit[] { return all.filter(({ seen }) => seen >= (day + 1) * DAY); }

  /** What one visit has of something that sold: so many rows together. */
  static #rows(one: ModelVisit, is: (row: ModelRow) => boolean): number { return sum(one.rows.filter((row) => row.sold === 1 && is(row)).map(({ rows }) => rows)); }

  offers(day: number): Sums {
    const visits = Model.#on(this.#visits, day), looks = Model.#on(this.#looks, day), entries: { item: number; world: number; shop: string; each: number; rows: number; pieces: number }[] = [];
    for (const one of [...visits, ...looks]) {
      const world = this.#worldOf(one);
      if (world === null) continue;
      for (const row of one.rows) {
        const each = this.#each(row);
        if (row.sold || row.rows === 0 || each === null || this.#isForSpot(row.item, each)) continue;
        const hasSeller = one.seller === null && visits.some((other) => this.#isOneShop(other, one) && other.own !== 1 && other.rows.some(({ item, rows }) => item === row.item && rows > 0));
        if (!hasSeller && !Model.#isShownWithWorld(one, looks, ({ item }) => item === row.item)) entries.push({ item: row.item, world, shop: one.seller === null ? `title ${one.title}` : `seller ${one.seller}`, each, rows: row.rows, pieces: row.rows * row.count * row.bundle });
      }
    }
    return grouped(entries, ({ item, world }) => [item, world]).map((its) => {
      const prices = grouped(its, ({ shop }) => [shop]).map((shop) => Math.min(...shop.map(({ each }) => each)));
      return [its[0]!.item, its[0]!.world, day, prices.length, sum(its.map(({ rows }) => rows)), sum(its.map(({ pieces }) => pieces)), Math.min(...prices), lowerQuarter(prices), middle(prices), upperQuarter(prices)];
    });
  }

  sales(day: number): Sums {
    const entries: { item: number; world: number; shop: string; each: number | null; rows: number; pieces: number }[] = [];
    const visits = Model.#on(this.#visits, day), later = Model.#after(this.#visits, day), laterLooks = Model.#after(this.#looks, day);
    /** Later looks without the seller, under a title that the seller's shop had in this world on this day. */
    const withoutSeller = (seller: number, world: number): ModelVisit[] => laterLooks.filter((look) => visits.some((one) => one.seller === seller && this.#worldOf(one) === world && one.own !== 1 && this.#isOneShop(one, look)));
    const inWorld = (all: readonly ModelVisit[], seller: number, world: number): ModelVisit[] => all.filter((one) => one.seller === seller && this.#worldOf(one) === world);

    // Sold rows of shops with a seller: what one visit of the day showed at most, less what a later one shows at most
    const rows = visits.flatMap((one) => one.rows.filter((row) => row.sold === 1 && row.rows > 0 && this.#worldOf(one) !== null).map((row) => ({ ...row, seller: one.seller!, world: this.#worldOf(one)! })));
    for (const [{ item, price, bundle, seller, world }] of grouped(rows, (row) => [row.item, row.price, row.bundle, row.seller, row.world]) as [typeof rows[number]][]) {
      const many = (one: ModelVisit): number => Model.#rows(one, (row) => row.item === item && row.price === price && row.bundle === bundle);
      const more = most(inWorld(visits, seller, world).map(many)) - most([...inWorld(later, seller, world), ...withoutSeller(seller, world)].map(many));
      if (more > 0) entries.push({ item, world, shop: `seller ${seller}`, each: this.#each({ item, price, bundle }), rows: more, pieces: 0 });
    }

    // And of those without: by the title, unless a seller had sold the item under it on this day
    const looks = Model.#on(this.#looks, day), own = looks.flatMap((look) => look.rows.filter((row) => row.sold === 1 && row.rows > 0).map((row) => ({ ...row, look, title: look.title, world: look.world ?? 0 })));
    for (const [{ item, price, bundle, title, world, look: its }] of grouped(own, (row) => [row.item, row.price, row.bundle, row.title, row.world]) as [typeof own[number]][]) {
      const itsSeller = visits.some((one) => this.#isOneShop(one, its) && one.own !== 1 && (Model.#rows(one, (row) => row.item === item) > 0 || one.sales.some((sale) => sale.item === item)));
      if (itsSeller || Model.#isShownWithWorld(its, looks, (row) => row.sold === 1 && row.item === item && row.price === price && row.bundle === bundle)) continue;
      const many = (one: ModelVisit): number => Model.#rows(one, (row) => row.item === item && row.price === price && row.bundle === bundle);
      const more = most(looks.filter((look) => look.title === title && (look.world ?? 0) === world).map(many)) - most([...later.filter(({ own: isOwn }) => isOwn !== 1), ...laterLooks].filter((one) => this.#isOneShop(one, its)).map(many));
      if (more > 0) entries.push({ item, world, shop: `title ${title}`, each: this.#each({ item, price, bundle }), rows: more, pieces: 0 });
    }

    // Noticed sales, as far as no sold row at that price for one shows them, on this day or later
    const noticed = visits.flatMap((one) => one.sales.filter(() => this.#worldOf(one) !== null).map((sale) => ({ ...sale, seller: one.seller!, world: this.#worldOf(one)! })));
    for (const its of grouped(noticed, ({ item, each, seller, world }) => [item, each, seller, world])) {
      const { item, each, seller, world } = its[0]!, shown = inWorld([...visits, ...later], seller, world).map((one) => Model.#rows(one, (row) => row.item === item && this.#each(row) === each));
      // Of looks without the seller each price and bundle is taken by itself, though two can have the same price for one
      const without = withoutSeller(seller, world).flatMap((one) => grouped(one.rows.filter((row) => row.sold === 1 && row.item === item && this.#each(row) === each), ({ price, bundle }) => [price, bundle]).map((row) => sum(row.map(({ rows: many }) => many))));
      entries.push({ item, world, shop: `seller ${seller}`, each, rows: Math.max(0, its.length - most([...shown, ...without])), pieces: sum(its.map(({ pieces }) => pieces)) });
    }

    return grouped(entries.filter((one): one is typeof one & { each: number } => one.each !== null && !this.#isForSpot(one.item, one.each)), ({ item, world }) => [item, world]).map((its) => {
      const prices = grouped(its, ({ shop }) => [shop]).map((shop) => middle([...new Set(shop.map(({ each }) => each))]));
      return [its[0]!.item, its[0]!.world, day, prices.length, sum(its.map((one) => one.rows)), sum(its.map(({ pieces }) => pieces)), Math.min(...prices), middle(prices), Math.max(...prices)];
    });
  }

  /** @param totals which number of `totals` the stats have */
  pieces(day: number, totals: (stats: number) => number): Sums {
    const visits = Model.#on(this.#visits, day), later = Model.#after(this.#visits, day), isSame = (one: ModelPiece, other: ModelPiece): boolean =>
      one.ended === null && one.item === other.item && totals(one.stats) === totals(other.stats) && one.left === other.left && one.sold === other.sold && one.price === other.price && one.bundle === other.bundle;
    const read = visits.flatMap((one) => one.pieces.filter(({ ended }) => ended === null && this.#worldOf(one) !== null).map((piece) => ({ piece, seller: one.seller!, world: this.#worldOf(one)! })));
    const entries = grouped(read, ({ piece, seller, world }) => [piece.item, totals(piece.stats), piece.left, piece.sold, piece.price, piece.bundle, seller, world]).map(([one]) => {
      const { piece, seller, world } = one!, many = (all: readonly ModelVisit[]): number => most(all.filter((visit) => visit.seller === seller && this.#worldOf(visit) === world).map((visit) => visit.pieces.filter((other) => isSame(other, piece)).length));
      return { piece, seller, world, each: piece.price / piece.bundle, rows: many(visits) - (piece.sold ? many(later) : 0) };
    }).filter(({ rows, piece }) => rows > 0 && piece.bundle !== 0);
    return grouped(entries, ({ piece, world }) => [piece.item, world, totals(piece.stats), piece.left, piece.sold]).map((its) => {
      const { piece, world } = its[0]!, prices = grouped(its, ({ seller }) => [seller]).map((shop) => Math.min(...shop.map(({ each }) => each)));
      return [piece.item, world, totals(piece.stats), piece.left, day, piece.sold, prices.length, sum(its.map(({ rows }) => rows)), Math.min(...prices), middle(prices), Math.max(...prices)];
    });
  }

  /** The player's own last prices of the visits up to this day: all rows of the newest visit that had such a price of the item in that world, those for the spot apart. */
  ownPrices(day: number): Sums {
    const its = this.#visits.filter((one) => one.own === 1 && one.seen < (day + 1) * DAY).flatMap((visit) => visit.rows.map((row, n) => ({ visit, row, n, world: this.#worldOf(visit) ?? -1, isSpot: row.bundle !== 0 && this.#isForSpot(row.item, row.price / row.bundle) })));
    return grouped(its, ({ row, world, isSpot }) => [row.item, world, isSpot]).flatMap((all) => {
      const newest = all.map(({ visit }) => visit).reduce((one, other) => (other.seen > one.seen || (other.seen === one.seen && other.id > one.id) ? other : one));
      return all.filter(({ visit }) => visit === newest).map(({ visit, row, n, world, isSpot }) => [row.item, world, Number(isSpot), visit.id, n, visit.seen, row.price, row.bundle, row.sold]);
    });
  }

  /** Each item with its first record (visit * 1000 + n) and its last sight, of all that was seen up to this day. */
  items(day: number): Sums {
    const until = (all: readonly ModelVisit[]): { row: ModelRow; place: number; seen: number }[] => all.filter(({ seen }) => seen < (day + 1) * DAY).flatMap((one) => one.rows.map((row, n) => ({ row, place: one.id * 1000 + n, seen: one.seen })));
    return [...this.#items.keys()].map((item) => {
      const visits = until(this.#visits).filter(({ row }) => row.item === item), seen = [...visits, ...until(this.#looks).filter(({ row }) => row.item === item)].filter(({ row }) => row.rows > 0).map((one) => one.seen);
      return [item, visits.length ? Math.min(...visits.map(({ place }) => place)) : null, seen.length ? Math.max(...seen) : null];
    });
  }

  /** Each world with the highest number of a visit up to this day that had it. */
  worlds(day: number): Sums {
    const its = this.#visits.filter(({ seen, world }) => seen < (day + 1) * DAY && world !== null);
    return grouped(its, ({ world }) => [world]).map((all) => [all[0]!.world, Math.max(...all.map(({ id }) => id))]);
  }

  /** How many offers, rows, sales and visits there were up to this day. */
  totals(day: number): number[] {
    const its = this.#visits.filter(({ seen }) => seen < (day + 1) * DAY);
    return [sum(its.map((one) => one.rows.length)), sum(its.flatMap((one) => one.rows.map(({ rows }) => rows))), sum(its.map((one) => one.sales.length)), its.length];
  }

  /** What is left after this day: the numbers of visits, looks and sellers. */
  left(day: number): number[][] {
    const [visits, looks] = [Model.#after(this.#visits, day), Model.#after(this.#looks, day)];
    return [visits.map(({ id }) => id), looks.map(({ id }) => id), [...new Set(visits.map(({ seller }) => seller!))]].map(upwards);
  }

  /** The days before this one that can go. One stays as long as something of it was written after something that is dated from `limit` on, and not later than now. */
  days(limit: number, now: number): number[] {
    const stays = [this.#visits, this.#looks].flatMap((all) => {
      const whole = all.filter(({ seen }) => seen >= limit * DAY && seen <= now).map(({ id }) => id);
      return all.filter(({ id, seen }) => seen < limit * DAY && whole.some((other) => other < id)).map(({ seen }) => Math.floor(seen / DAY));
    });
    return upwards([...new Set([...this.#visits, ...this.#looks].map(({ seen }) => Math.floor(seen / DAY)))]).filter((day) => day < limit && !stays.includes(day));
  }
}
