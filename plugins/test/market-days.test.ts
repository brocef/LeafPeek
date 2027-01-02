// The Market Analyzer's tables, and how a day of shop visits is summed up: days reckoned by hand, stores made by chance, and what becomes of a day when a statement fails. That no price changes by it shows `node tools/market-year.mjs`.
import type { Database } from "@leafpeek/plugin-kit";
import { beforeEach, describe, expect, test } from "vitest";
import { dayOf, daysBefore, due, sumUp } from "../market_analyzer/store/days.js";
import { makeTables, TABLES, VERSION } from "../market_analyzer/store/tables.js";
import { opened } from "./market-database.js";
import { chance } from "./market-days-model.js";

const DAY = 86_400;
/** Long after every day that is summed up here. */
const NOW = 30_000 * DAY;
const [MEAT, STAR, CAP] = [1, 2, 3], [A, B] = [1, 2];

/** A row of a shop. */
interface Row { item: number; price: number; bundle: number; count: number; sold: 0 | 1; rows: number }
const sold = (rows: number, price = 100): Row => ({ item: MEAT, price, bundle: 1, count: 0, sold: 1, rows });
const offered = (price: number, more: Partial<Row> = {}): Row => ({ item: MEAT, price, bundle: 1, count: 1, sold: 0, rows: 1, ...more });

interface Visit {
  hour?: number;
  world?: number | null;
  title?: string;
  own?: 0 | 1;
  /** Noticed sales. */
  sales?: { each: number; pieces: number; item?: number }[];
  /** Looks at equipment: its price, and whether it was sold. */
  looks?: { price: number; sold: 0 | 1; stats?: number; left?: number; ended?: number | null }[];
}

/** A store with three items, two worlds, and as many visits as a test writes. */
class Store {
  #number = 0;
  constructor(readonly db: Database) {}

  /** As it was made, with nothing in it but the items and the worlds. */
  begin(): void {
    this.#number = 0;
    const { db } = this, tables = db.ask<{ name: string }>("select name from sqlite_schema where type = 'table' and name <> 'total'");
    db.whole(() => {
      for (const { name } of tables) db.change(`delete from ${name}`);
      db.change("update total set many = 0");
      db.change("insert into item values (1, 'Meat', 1, 'Etc', null, null, 100000), (2, 'Star', 2070005, 'Use', null, null, null), (3, 'Cap', 1000, 'Equip', null, null, null)");
      db.change("insert into world values (1, 'A', null), (2, 'B', null)");
      db.change("insert into totals values (1, '[]'), (2, '[1]')");
      db.change("insert into stats values (1, '[]', 1), (2, '[1]', 2)");
    });
  }

  visit(seller: number, day: number, rows: readonly Row[], { hour = 1, world = A, title = `t${seller}`, own = 0, sales = [], looks = [] }: Visit = {}): number {
    const { db } = this, number = (this.#number += 1), at = day * DAY + hour * 3600;
    db.change("insert or ignore into seller values (?, ?)", [seller, `s${seller}`]);
    db.change("insert into visit values (?, ?, ?, 1, 'm', ?, ?, ?, 1, ?, 1, 0, 0, 1)", [number, seller, world, title, at, at, own]);
    if (world !== null) db.change("insert or ignore into seller_world values (?, ?)", [seller, world]);
    rows.forEach((one, n) => db.change("insert into offer values (?, ?, ?, ?, ?, ?, ?, ?, null)", [one.item, number, n, one.price, one.bundle, one.count, one.sold, one.rows]));
    sales.forEach(({ item = MEAT, each, pieces }, n) => db.change("insert into sale values (?, ?, ?, ?, ?, ?)", [item, at, number, n, each, pieces]));
    looks.forEach(({ price, sold: isSold, stats = 1, left = 0, ended = null }, n) => db.change("insert into looked values (3, ?, ?, ?, 1, ?, ?, 0, null, null, 0, ?, ?, null)", [number, n, price, stats, left, ended, isSold]));
    return number;
  }

  /** A shop whose seller did not read. */
  look(title: string, day: number, rows: readonly Row[], { hour = 1, world = A as number | null } = {}): void {
    const { db } = this, number = (this.#number += 1), at = day * DAY + hour * 3600;
    db.change("insert into unnamed values (?, ?, 1, 'm', ?, ?, ?)", [number, world, title, at, at]);
    rows.forEach((one, n) => db.change("insert into unnamed_offer values (?, ?, ?, ?, ?, ?, ?, ?)", [one.item, number, n, one.price, one.bundle, one.count, one.sold, one.rows]));
  }

  /** Sums up every day that there is. */
  all(): void { for (const day of daysBefore(this.db, 1000, 1000 * DAY)) sumUp(this.db, day, NOW); }

  rows(question: string): unknown[][] { return this.db.ask(question).map((row) => Object.values(row)); }
  /** For each day how many sold rows and noticed pieces its sums have. */
  get sales(): unknown[][] { return this.rows("select day, sum(rows) as rows, sum(pieces) as pieces from day_sale group by day order by day"); }
  get soldRows(): unknown[][] { return this.sales.map(([day, rows]) => [day, rows]); }
}

const made = await opened();
makeTables(made.db);
const store = new Store(made.db), { db } = store;
beforeEach(() => store.begin());

test("the tables are made by the kit's own SQLite, each statement by itself", async () => {
  const { db: its } = await opened();
  for (const one of TABLES) its.run(one);
  expect(its.ask("pragma user_version")).toEqual([{ user_version: VERSION }]);
  expect([VERSION, its.ask("select count(*) as tables from sqlite_schema where type = 'table' and name <> 'sqlite_sequence'")]).toEqual([2, [{ tables: 23 }]]);
  expect(its.ask("select what, many from total order by what").map(({ what, many }) => [what, many])).toEqual([["offers", 0], ["rows", 0], ["sales", 0], ["visits", 0]]);
  expect(its.ask("pragma quick_check")).toEqual([{ quick_check: "ok" }]);
});

describe("sold rows count on the last day that saw them", () => {
  test.each<[string, [day: number, rows: number][], [day: number, rows: number][]]>([
    ["2 and then 1", [[10, 2], [11, 1]], [[10, 1], [11, 1]]],
    ["1 and then 2", [[10, 1], [11, 2]], [[11, 2]]],
    ["2, 1 and 2, five days apart", [[10, 2], [15, 1], [20, 2]], [[20, 2]]],
    ["2, 1, 2, 1 and 2", [[10, 2], [15, 1], [20, 2], [25, 1], [30, 2]], [[30, 2]]],
    ["2, 1 and 2, 35 days apart in all", [[10, 2], [30, 1], [45, 2]], [[45, 2]]],
    ["the same twice on one day", [[10, 1], [10, 1]], [[10, 1]]],
  ])("%s", (_, visits, wanted) => {
    for (const [day, rows] of visits) store.visit(1, day, [sold(rows)]);
    store.all();
    expect(store.soldRows).toEqual(wanted);
  });

  test("another price, another bundle, another seller and another world are other rows", () => {
    store.visit(1, 10, [sold(1)]);
    store.visit(1, 11, [sold(1, 120), { ...sold(1, 100), bundle: 2 }]);
    store.visit(2, 11, [sold(1)]);
    store.visit(1, 11, [sold(1)], { world: B });
    store.all();
    expect(store.rows("select day, world, shops, rows, lowest, middle, highest from day_sale order by day, world")).toEqual([[10, A, 1, 1, 100, 100, 100], [11, A, 2, 3, 85, 92.5, 100], [11, B, 1, 1, 100, 100, 100]]);
  });
});

describe("noticed sales", () => {
  test("one counts once, though its sold row stands for two days", () => {
    store.visit(1, 10, [sold(1)], { sales: [{ each: 100, pieces: 2 }] });
    store.visit(1, 11, [sold(1)]);
    store.all();
    expect(store.sales).toEqual([[10, 0, 2], [11, 1, 0]]);
  });
  test("two without a row", () => {
    store.visit(1, 10, [], { sales: [{ each: 200, pieces: 3 }, { each: 200, pieces: 4 }] });
    store.all();
    expect(store.sales).toEqual([[10, 2, 7]]);
  });
  test("one, and its row seen later without the seller", () => {
    store.visit(1, 10, [], { sales: [{ each: 100, pieces: 2 }] });
    store.look("t1", 11, [sold(1)]);
    store.all();
    expect(store.sales).toEqual([[10, 0, 2], [11, 1, 0]]);
  });
  test("three, of which a later look without the seller shows 1 row at 100 and 2 bundles of two at 200: the higher number counts, and not both", () => {
    store.visit(1, 10, [], { sales: [1, 2, 3].map((pieces) => ({ each: 100, pieces })) });
    store.look("t1", 11, [sold(1), { ...sold(2, 200), bundle: 2 }]);
    store.all();
    expect(store.sales).toEqual([[10, 1, 6], [11, 3, 0]]);
  });

  test("and with the seller both count", () => {
    store.visit(1, 10, [], { sales: [1, 2, 3].map((pieces) => ({ each: 100, pieces })) });
    store.visit(1, 11, [sold(1), { ...sold(2, 200), bundle: 2 }]);
    store.all();
    expect(store.sales).toEqual([[10, 0, 6], [11, 3, 0]]);
  });

  test("the same on one day", () => {
    store.visit(1, 10, [], { sales: [{ each: 100, pieces: 2 }] });
    store.look("t1", 10, [sold(1)], { hour: 5 });
    store.all();
    expect(store.sales).toEqual([[10, 1, 2]]);
  });
  test("a stack of stars, whose row has the price of the stack", () => {
    store.visit(1, 10, [{ item: STAR, price: 5000, bundle: 700, count: 0, sold: 1, rows: 1 }], { sales: [{ item: STAR, each: 5000, pieces: 1 }] });
    store.all();
    expect(store.rows("select rows, pieces, lowest, highest from day_sale")).toEqual([[1, 1, 5000, 5000]]);
  });
});

describe("prices", () => {
  test("one for the spot counts for nothing", () => {
    store.visit(1, 10, [sold(1, 100_000), offered(100_000), offered(90, { count: 5 })], { sales: [{ each: 100_000, pieces: 1 }] });
    store.all();
    expect([store.sales, store.rows("select shops, rows, pieces, lowest from day_offer")]).toEqual([[], [[1, 1, 5, 90]]]);
  });
  test("a stack of stars has one price, and a bundle has one for each piece", () => {
    store.visit(1, 10, [{ ...offered(5000), item: STAR, bundle: 700 }, offered(500, { bundle: 10, count: 3, rows: 2 })]);
    store.all();
    expect(store.rows("select item, lowest, rows, pieces from day_offer order by item")).toEqual([[MEAT, 50, 2, 60], [STAR, 5000, 1, 700]]);
  });
  test("two shops that ask the same are two", () => {
    store.visit(1, 10, [offered(80)]);
    store.visit(2, 10, [offered(80)]);
    store.all();
    expect(store.rows("select shops, rows from day_offer")).toEqual([[2, 2]]);
  });
  test("each shop has one price, its lowest: of 1 to 7 shops the lowest, the quarters and the middle", () => {
    for (const shops of [1, 2, 3, 4, 5, 6, 7]) for (let shop = 1; shop <= shops; shop += 1) store.visit(shop, shops, [offered(shop * 10), offered(900)]);
    store.all();
    expect(store.rows("select shops, rows, lowest, quarter, middle, upper from day_offer order by day")).toEqual([
      [1, 2, 10, 10, 10, 10], [2, 4, 10, 10, 15, 20], [3, 6, 10, 10, 20, 30], [4, 8, 10, 10, 25, 30], [5, 10, 10, 20, 30, 40], [6, 12, 10, 20, 35, 50], [7, 14, 10, 20, 40, 60],
    ]);
  });
  test("a row that was only there when the own shop opened is none", () => {
    store.visit(1, 10, [offered(80, { rows: 0 })], { own: 1 });
    store.all();
    expect([store.rows("select * from day_offer"), store.rows("select seen from item where id = 1")]).toEqual([[], [[null]]]);
  });
  test("what sold in a shop at several prices counts once for the shop, at their middle", () => {
    store.visit(1, 10, [sold(1, 100), sold(5, 200), sold(1, 600)]);
    store.visit(2, 10, [sold(1, 300)]);
    store.all();
    expect(store.rows("select shops, rows, lowest, middle, highest from day_sale")).toEqual([[2, 8, 200, 250, 300]]);
  });
});

describe("a shop whose seller did not read", () => {
  const both = [offered(80, { count: 5 }), sold(1)];
  test("counts by its title", () => {
    store.look("x", 10, both);
    store.look("x", 11, [sold(1)]);
    store.all();
    expect([store.rows("select day, shops from day_offer"), store.soldRows]).toEqual([[[10, 1]], [[11, 1]]]);
  });
  test("counts once together with the same shop under its seller, on one day", () => {
    store.look("t1", 10, both);
    store.visit(1, 10, both, { hour: 2 });
    store.all();
    expect([store.rows("select shops from day_offer"), store.soldRows]).toEqual([[[1]], [[10, 1]]]);
  });
  test("does not give way to the player's own shop of that title, nor to another title or item", () => {
    store.look("t1", 10, both);
    store.look("t2", 10, both);
    store.visit(1, 10, both, { own: 1 });
    store.visit(2, 10, [{ ...offered(5), item: CAP }, { ...sold(1), item: CAP }]);
    store.all();
    expect([store.rows("select shops from day_offer where item = 1"), store.rows("select shops, rows from day_sale where item = 1")]).toEqual([[[3]], [[3, 3]]]);
  });
  test("the same shop seen without, with and without its seller counts once", () => {
    store.look("t1", 10, [sold(2)]);
    store.visit(1, 11, [sold(1)]);
    store.look("t1", 12, [sold(2)]);
    store.all();
    expect(store.soldRows).toEqual([[12, 2]]);
  });
  test("two titles of a seller on one day, and then the first without the seller", () => {
    store.visit(1, 10, [sold(1)], { world: null, title: "A" });
    store.visit(1, 10, [sold(1)], { hour: 9, title: "Z" });
    store.look("A", 11, [sold(1)]);
    store.all();
    expect(store.soldRows).toEqual([[11, 1]]);
  });
  test("without a world it counts for none", () => {
    store.look("x", 10, both, { world: null });
    store.all();
    expect([store.rows("select world, shops from day_offer"), store.rows("select world, rows from day_sale")]).toEqual([[[0, 1]], [[0, 1]]]);
  });
});

describe("worlds", () => {
  test("a visit without one counts for its seller's only one", () => {
    store.visit(1, 10, [sold(1)], { world: null });
    store.visit(1, 11, [sold(1)]);
    store.all();
    expect(store.rows("select world, day, rows from day_sale")).toEqual([[A, 11, 1]]);
  });
  test("and for none where the seller was seen in two", () => {
    store.visit(1, 10, [sold(1), offered(80)], { world: null, sales: [{ each: 50, pieces: 1 }], looks: [{ price: 500, sold: 1 }] });
    store.visit(1, 11, []);
    store.visit(1, 12, [], { world: B });
    store.all();
    expect(["day_offer", "day_sale", "day_piece"].map((table) => store.rows(`select * from ${table}`))).toEqual([[], [], []]);
  });
  test("a second one counts from when it is seen, also when the first visits are summed up", () => {
    const world = (number: number): unknown => store.rows(`select world from counts where id = ${number}`)[0]?.[0];
    store.visit(1, 10, []);
    const without = store.visit(1, 50, [], { world: null });
    sumUp(db, 10, NOW);
    expect(world(without)).toBe(A);
    store.visit(1, 51, [], { world: B });
    expect(world(without)).toBe(-1);
  });
  test("a seller who was seen in none counts for none", () => {
    store.visit(1, 10, [offered(80)], { world: null });
    store.all();
    expect(store.rows("select world from day_offer")).toEqual([[0]]);
  });
  test("the last world is known, also when no whole visit has one", () => {
    store.visit(1, 10, []);
    store.visit(2, 10, [], { world: B });
    store.visit(1, 11, [], { world: null });
    sumUp(db, 10, NOW);
    expect(store.rows("select name, last from world order by last desc")).toEqual([["B", 2], ["A", 1]]);
  });
});

describe("equipment", () => {
  test("sold pieces count as sold rows do, and what is for sale apart", () => {
    for (const [day, pieces] of [[10, 2], [15, 1], [20, 2]] as const) store.visit(1, day, [], { looks: Array(pieces).fill({ price: 500, sold: 1 }) });
    store.visit(2, 10, [], { looks: [{ price: 400, sold: 0 }] });
    store.all();
    expect(store.rows("select day, sold, shops, rows, lowest from day_piece order by sold, day")).toEqual([[10, 0, 1, 1, 400], [20, 1, 1, 2, 500]]);
  });
  test("other stats or other enhancements left are other pieces, and a look that ended is none", () => {
    store.visit(1, 10, [], { looks: [{ price: 500, sold: 1 }, { price: 300, sold: 0, ended: 5 }] });
    store.visit(1, 11, [], { looks: [{ price: 500, sold: 1, stats: 2 }, { price: 500, sold: 1, left: 1 }, { price: 700, sold: 1, left: 1 }] });
    store.visit(1, 12, [], { looks: [{ price: 500, sold: 1, ended: 5 }] });
    store.all();
    expect(store.rows("select day, stats, left, shops, rows, lowest, middle, highest from day_piece order by day, stats, left")).toEqual([[10, 1, 0, 1, 1, 500, 500, 500], [11, 1, 1, 1, 2, 500, 500, 500], [11, 2, 0, 1, 1, 500, 500, 500]]);
  });
});

describe("what outlives the visits", () => {
  test("the player's own last price, and that for the spot", () => {
    store.visit(1, 10, [offered(70), offered(75)], { own: 1 });
    store.visit(1, 11, [offered(200_000)], { own: 1 });
    store.visit(1, 12, [], { own: 1 });
    store.visit(2, 12, [offered(60)]);
    store.all();
    expect(store.rows("select spot, visit, price from own_price")).toEqual([[0, 1, 70], [0, 1, 75], [1, 2, 200_000]]);
  });
  test("a later own price takes the place of an earlier one in its world, whatever the order of the days", () => {
    store.visit(1, 12, [offered(90)], { own: 1 });
    store.visit(1, 10, [offered(70)], { own: 1 });
    store.visit(1, 10, [offered(60)], { own: 1, world: B });
    sumUp(db, 12, NOW);
    sumUp(db, 10, NOW);
    expect(store.rows("select world, price from own_price")).toEqual([[A, 90], [B, 60]]);
  });
  test("each item's first and last sight, and how much there was", () => {
    store.visit(1, 10, [offered(70), offered(80, { rows: 3 })], { sales: [{ each: 5, pieces: 1 }] });
    store.visit(1, 11, [{ ...offered(5), item: CAP }, offered(70)]);
    store.look("x", 12, [{ ...offered(5), item: STAR }, { ...offered(5), item: CAP }]);
    store.all();
    expect(store.rows("select id, first, seen from item")).toEqual([[MEAT, 1000, 11 * DAY + 3600], [STAR, null, 12 * DAY + 3600], [CAP, 2000, 12 * DAY + 3600]]);
    expect(Object.fromEntries(store.rows("select what, many from total"))).toEqual({ visits: 2, offers: 4, rows: 6, sales: 1 });
  });
  test("an own shop's opening is forgotten with its day, whatever visit tells of it", () => {
    const [first, second] = [store.visit(1, 10, [], { own: 1 }), store.visit(1, 11, [], { own: 1 })];
    for (const visit of [first, second]) db.change("insert into counted values (?, ?, '[]')", [visit, 10 * DAY + 5]);
    db.change("insert into stocked values ('s1', 'A')");
    sumUp(db, 9, NOW);
    expect(store.rows("select visit from counted")).toEqual([[first], [second]]);
    sumUp(db, 10, NOW);
    expect([store.rows("select visit from counted"), store.rows("select * from stocked")]).toEqual([[], [["s1", "A"]]]);
  });
  test("an opening is forgotten up to the last second of the day, and one in the next day's first moment is not", () => {
    const day = 20_600, next = (day + 1) * DAY;
    for (const [at, opened] of [next - 1, next].entries()) db.change("insert into counted values (?, ?, '[]')", [at + 1, opened]);
    sumUp(db, day, NOW);
    expect(store.rows("select opened from counted")).toEqual([[next]]);
  });

  test("nothing else: the day's visits go with all that is theirs, and the next day's stay", () => {
    const rows = { looks: [{ price: 500, sold: 0 as const }], sales: [{ each: 5, pieces: 1 }] };
    for (const [seller, day, hour] of [[1, 10, 0], [2, 10, 23.9999], [3, 11, 0]] as const) {
      const visit = store.visit(seller, day, [offered(70)], { hour, ...rows, looks: [{ ...rows.looks[0]!, stats: day - 9 }] });
      db.change("insert into slot values (?, 1, 1, 1, 70, 1, 1, 0, 0, null)", [visit]);
      db.change("insert into place values (?, 1, '[]')", [visit]);
      store.look(`x${seller}`, day, [offered(70)], { hour });
    }
    sumUp(db, 10, NOW);
    const left = ["visit", "offer", "sale", "looked", "slot", "place", "unnamed", "unnamed_offer", "seller", "seller_world", "stats", "day_done"].map((table) => [table, store.rows(`select count(*) as many from ${table}`)[0]?.[0]]);
    expect(left).toEqual(left.map(([table]) => [table, 1]));
    expect(store.rows("select v.seller, s.name from visit v join seller s on s.id = v.seller")).toEqual([[3, "s3"]]);
    expect(store.rows("select count(*) as many from totals")).toEqual([[2]]); // by which day_piece goes
  });
});

test("a visit that is dated into a day which is summed up already changes no sum, and counts once", () => {
  store.visit(1, 10, [offered(70)]);
  store.visit(1, 12, []);
  sumUp(db, 10, NOW);
  store.visit(2, 10, [offered(60), sold(3)], { looks: [{ price: 5, sold: 0 }] });
  sumUp(db, 10, NOW);
  expect([store.rows("select shops, lowest from day_offer"), store.sales, store.rows("select * from day_piece")]).toEqual([[[1, 70]], [], []]);
  expect([store.rows("select many from total where what = 'visits'"), store.rows("select id from visit"), store.rows("select day from day_done")]).toEqual([[[2]], [[2]], [[10]]]);
});

describe("a clock that was wrong", () => {
  test("2 sold rows that arrive dated before a day that has counted them stay 2, and the visit goes", () => {
    store.visit(1, 20, [sold(2)]);
    sumUp(db, 20, 61 * DAY);
    store.visit(1, 15, [sold(2), offered(70)], { looks: [{ price: 5, sold: 0 }] });
    sumUp(db, 15, 62 * DAY);
    expect([store.soldRows, store.rows("select * from day_offer"), store.rows("select * from day_piece"), store.rows("select day from day_done")]).toEqual([[[20, 2]], [], [], [[20]]]);
    expect([store.rows("select id from visit"), store.rows("select many from total where what = 'visits'")]).toEqual([[], [[2]]]);
  });

  test("a later day stands in the way from the very day on which it can be due", () => {
    for (const [today, isDue, wanted] of [[60, [], [[15, 2], [20, 2]]], [61, [20], [[20, 2]]]] as const) {
      store.begin();
      for (const day of [20, today, today + 1, today + 2]) store.visit(1, day, day === 20 ? [sold(2)] : []);
      expect(due(db, today * DAY, 40)).toEqual(isDue);
      sumUp(db, 20, today * DAY);
      store.visit(1, 15, [sold(2)]);
      sumUp(db, 15, today * DAY);
      expect(store.soldRows, `today is ${today}`).toEqual(wanted);
    }
  });

  /**
   * One visit on each of these days, with a sold row of its own, and the day's work with it. `dated`: on which date the clock was.
   *
   * Gives the visits that went without a sum, those that went within 30 days after they were written, and how many were whole at once.
   */
  function played(first: number, last: number, dated: (real: number) => number): { without: number[]; early: number[]; most: number } {
    const found = { without: [] as number[], early: [] as number[], most: 0 }, sums = (): number => Number(store.rows("select count(*) as days from day_done")[0]![0]);
    for (let real = first; real <= last; real += 1) {
      const now = dated(real) * DAY + 7200;
      // Each time another shop, so that every visit counts one sold row on its day
      store.visit(real, dated(real), [sold(1)]);
      for (const day of due(db, now, 40)) {
        const [its, before] = [store.rows(`select seller from visit where cast(seen / 86400 as integer) = ${day}`).flat() as number[], sums()];
        sumUp(db, day, now);
        if (sums() === before) found.without.push(...its);
        found.early.push(...its.filter((one) => real - one < 30));
      }
      found.most = Math.max(found.most, Number(store.rows("select count(*) as visits from visit")[0]![0]));
    }
    return found;
  }
  const upTo = (first: number, last: number): number[] => Array.from({ length: last - first + 1 }, (_, at) => first + at);

  test("a year ahead for two months, and right again: for a while more visits stay whole, and 41 days get no sum", () => {
    const { without, early, most } = played(1000, 1600, (real) => (real >= 1100 && real < 1160 ? real + 365 : real));
    // The clock had summed up 1465 to 1481. The days before them waited for its later dates, and then those stood in the way
    expect(without).toEqual(upTo(1441, 1481));
    // While it was ahead on three dates, what was written in the weeks before went too early: the rule of three dates lets that happen
    expect([early, most]).toEqual([upTo(1073, 1099), 169]);
  });

  test("60 days behind on one evening: its visit stays, holds up no other day, and goes without a sum when those before it are old", () => {
    expect(played(1000, 1339, (real) => (real === 1300 ? 1240 : real))).toEqual({ without: [], early: [], most: 44 });
    expect(store.rows("select seller from visit where seen < 1297 * 86400.0")).toEqual([[1300]]);
    store.begin();
    expect(played(1000, 1400, (real) => (real === 1300 ? 1240 : real))).toEqual({ without: [1300], early: [], most: 44 });
  });

  test("behind by 60 days on one evening and by 30 on another: neither goes early", () => {
    expect(played(1000, 1400, (real) => (real === 1300 ? 1240 : real === 1305 ? 1275 : real)).early).toEqual([]);
  });

  test("a visit waits from the first moment of the limit on up to now, and a look by the looks' own numbers", () => {
    for (const [moment, now, waits] of [[50 * DAY, 60 * DAY, true], [50 * DAY - 1, 60 * DAY, false], [60 * DAY, 60 * DAY, true], [60 * DAY + 1, 60 * DAY, false]] as const) {
      for (const [table, other] of [["visit", "unnamed"], ["unnamed", "visit"]]) {
        store.begin();
        const write = (into: string, id: number, seen: number): number => db.change(into === "visit" ? "insert into visit values (?, 1, 1, 1, 'm', 't', ?2, ?2, 1, 0, 1, 0, 0, 1)" : "insert into unnamed values (?, 1, 1, 'm', 't', ?2, ?2)", [id, seen]) as never;
        write(table!, 1, moment);
        write(table!, 2, 20 * DAY);
        // The same numbers in the other table say nothing
        write(other!, 1, 55 * DAY);
        write(other!, 3, 30 * DAY);
        write(other!, 2, 10 * DAY);
        expect(daysBefore(db, 50, now), `${table} at ${moment}`).toEqual(waits ? [] : moment < 50 * DAY ? [20, 49] : [20]);
      }
    }
  });

  test("what a visit that waits has sold counts on no later day", () => {
    store.visit(1, 100, []);
    store.visit(1, 41, [], { sales: [{ each: 100, pieces: 3 }] });
    store.look("Cheap", 41, []);
    // In the last seconds of day 40, and written after the visit of day 100
    const waits = store.visit(1, 40, [sold(2)]);
    store.look("Cheap", 40, [sold(2)]);
    db.change("update visit set seen = ? where id = ?", [41 * DAY - 20, waits]);
    db.change("update unnamed set seen = ? where title = 'Cheap' and seen < ?", [41 * DAY - 20, 41 * DAY]);
    sumUp(db, 41, 110 * DAY);
    expect(store.sales).toEqual([[41, 1, 3]]);
  });

  // Two times are of one opening when they are no more than 5 seconds apart (rust/market/src/store/writing.rs)
  test.each<[string, seen: number, apart: number, kept: boolean]>([
    ["5 seconds apart", 40 * DAY, 5, true],
    ["more than that apart, which is another opening", 40 * DAY, 5.5, false],
    ["told of by a visit in the last seconds of the day before", 41 * DAY - 20, 5, true],
    ["told of only by a visit of the day's first moment, which goes itself", 41 * DAY, 5, false],
    ["told of only by a visit a little later", 41 * DAY + 20, 5, false],
  ])("the own shop's opening is kept for as long as a visit that waits tells of it, also in the visits after it: %s", (_, seen, apart, kept) => {
    const [first, behind, after, other, older] = [100, 40, 101, 102, 41].map((day) => store.visit(1, day, [], { own: 1 })) as [number, number, number, number, number];
    db.change("update visit set seen = ? where id = ?", [seen, behind]);
    for (const [visit, opened] of [[first, 100 * DAY], [behind, 40 * DAY + 5], [after, 40 * DAY + 5 + apart], [other, 40 * DAY - 90], [older, 41 * DAY - 90]] as const) db.change("insert into counted values (?, ?, '[]')", [visit, opened]);
    const told = (): unknown[] => store.rows("select visit from counted order by visit").flat();
    sumUp(db, 41, 110 * DAY);
    expect(told()).toEqual([first, ...(seen < 41 * DAY ? [behind] : []), ...(kept ? [after] : [])]);
    sumUp(db, 40, 150 * DAY);
    expect(told()).toEqual([first]);
  });
});

describe("two looks at a shop without a seller, where the world of one did not read", () => {
  const sums = (): unknown[] => { store.all(); return [store.rows("select day, world, shops, rows, lowest from day_offer order by day, world"), store.rows("select day, world, shops, rows, lowest from day_sale order by day, world, lowest")]; };
  const unread = { world: null };

  test("are one shop: the one with a world counts", () => {
    store.look("Cheap", 10, [offered(50), sold(1)]);
    store.look("Cheap", 10, [offered(50), sold(1)], unread);
    expect(sums()).toEqual([[[10, A, 1, 1, 50]], [[10, A, 1, 1, 100]]]);
  });
  test("also where that one was first, another offer asks less, and more was sold", () => {
    store.look("Cheap", 10, [offered(40), sold(2)], unread);
    store.look("Cheap", 10, [offered(50), sold(1)]);
    expect(sums()).toEqual([[[10, A, 1, 1, 50]], [[10, A, 1, 1, 100]]]);
  });
  test("are one shop in each of two worlds, and no third", () => {
    for (const world of [A, B, null]) store.look("Cheap", 10, [offered(50), sold(1)], { world });
    expect(sums()).toEqual([[[10, A, 1, 1, 50], [10, B, 1, 1, 50]], [[10, A, 1, 1, 100], [10, B, 1, 1, 100]]]);
  });
  test("what only the one without a world shows still counts: another item, and a sale at another price or in another bundle", () => {
    store.look("Cheap", 10, [{ ...offered(7), item: CAP }, sold(1, 90), { ...sold(1, 200), bundle: 2 }], unread);
    store.look("Cheap", 10, [offered(50), sold(1)]);
    store.all();
    expect([store.rows("select item, world, lowest from day_offer order by item"), store.rows("select world, rows, lowest, highest from day_sale order by world")]).toEqual([[[MEAT, A, 50], [CAP, 0, 7]], [[0, 2, 95, 95], [A, 1, 100, 100]]]);
  });
  test.each<[string, () => void]>([
    ["under another title", () => store.look("Dear", 10, [offered(50), sold(1)])],
    ["on another day, for what is for sale", () => store.look("Cheap", 9, [offered(50)])],
    ["that had it no more", () => store.look("Cheap", 10, [{ ...offered(50), rows: 0 }, { ...sold(1), rows: 0 }])],
    ["without a world either", () => store.look("Cheap", 10, [], unread)],
  ])("gives way to none %s", (_, other) => {
    other();
    store.look("Cheap", 10, [offered(50), sold(1)], unread);
    store.all();
    expect([store.rows("select rows from day_offer where day = 10 and world = 0"), store.rows("select rows from day_sale where day = 10 and world = 0")]).toEqual([[[1]], [[1]]]);
  });
  test("on two days: a sold row counts on the last, whichever of them read the world", () => {
    store.look("Cheap", 10, [sold(1)], unread);
    store.look("Cheap", 11, [sold(1)]);
    store.look("Dear", 20, [sold(1)]);
    store.look("Dear", 21, [sold(1)], unread);
    store.all();
    expect(store.rows("select day, world, rows from day_sale order by day")).toEqual([[11, A, 1], [21, 0, 1]]);
  });
});

describe("a title in two worlds", () => {
  const both = [offered(50), sold(1)];
  test.each<[string, number | null, number | null, [world: number, shops: number][], [world: number, rows: number][]]>([
    ["is two shops", A, B, [[A, 1], [B, 1]], [[A, 1], [B, 1]]],
    ["is one in the same world", A, A, [[A, 1]], [[A, 1]]],
    ["is one where nobody knows the world of the shop without a seller", A, null, [[A, 1]], [[A, 1]]],
    ["is one where nobody knows the seller's", null, A, [[0, 1]], [[0, 1]]],
  ])("%s", (_, seller, look, offers, sales) => {
    store.visit(1, 10, both, { title: "Cheap", world: seller });
    store.look("Cheap", 10, both, { world: look });
    store.all();
    expect([store.rows("select world, shops from day_offer"), store.rows("select world, rows from day_sale")]).toEqual([offers, sales]);
  });

  test("a visit that can be of either world counts for none, and takes no shop away", () => {
    store.visit(1, 9, []);
    store.visit(1, 9, [], { world: B });
    store.visit(1, 10, both, { title: "Cheap", world: null });
    store.look("Cheap", 10, both);
    store.visit(1, 11, [sold(1)], { title: "Cheap", world: null });
    store.all();
    expect([store.rows("select world, shops from day_offer"), store.rows("select day, world, rows from day_sale")]).toEqual([[[A, 1]], [[10, A, 1]]]);
  });

  test("a later look without a world shows the rows of a seller's shops in both", () => {
    store.visit(1, 10, [sold(2)], { title: "Cheap" });
    store.visit(1, 10, [sold(2)], { title: "Cheap", world: B });
    store.look("Cheap", 11, [sold(1)], { world: null });
    store.all();
    expect(store.rows("select day, world, rows from day_sale order by day, world")).toEqual([[10, A, 1], [10, B, 1], [11, 0, 1]]);
  });

  test("a later visit that can be of either world shows none of a shop without a seller and a world", () => {
    store.look("Cheap", 10, [sold(1)], { world: null });
    store.visit(1, 11, []);
    store.visit(1, 11, [], { world: B });
    store.visit(1, 11, [sold(1)], { title: "Cheap", world: null });
    store.all();
    expect(store.rows("select day, world, rows from day_sale")).toEqual([[10, 0, 1]]);
  });

  test("a later visit or look in the other world shows none of a shop's sold rows", () => {
    store.look("Cheap", 10, [sold(1)]);
    store.visit(1, 10, [sold(1, 120)], { title: "Dear", sales: [{ each: 70, pieces: 1 }] });
    store.look("Cheap", 11, [sold(1)], { world: B });
    store.look("Dear", 11, [sold(1, 120), sold(1, 70)], { world: B });
    store.visit(2, 12, [sold(1)], { title: "Cheap", world: B });
    store.all();
    expect(store.rows("select day, world, rows from day_sale")).toEqual([[10, A, 3], [11, B, 2], [12, B, 1]]);
  });
});

test("a later visit shows two rows of one price apart, and a later look two items at one price", () => {
  store.visit(1, 10, [{ ...sold(1), count: 3 }, { ...sold(1), count: 4 }]);
  store.visit(1, 11, [{ ...sold(1), count: 3 }, { ...sold(1), count: 4 }]);
  store.visit(2, 20, [sold(1), { ...sold(1), item: CAP }], { title: "Cheap" });
  store.look("Cheap", 21, [sold(1), { ...sold(1), item: CAP }]);
  store.all();
  expect(store.rows("select day, item, rows from day_sale order by day, item")).toEqual([[11, MEAT, 2], [21, MEAT, 1], [21, CAP, 1]]);
});

test("a row in bundles of 0 has no price for one: it counts for nothing, and the player's own is kept as Rust shows it", () => {
  const none = { bundle: 0 };
  store.visit(1, 10, [offered(80, none), { ...sold(1), ...none }, offered(70)], { own: 1, looks: [{ price: 5, sold: 0 }] });
  db.change("update looked set per_bundle = 0");
  store.visit(2, 10, [{ ...offered(5000), item: STAR, bundle: 0 }]);
  store.all();
  expect([store.rows("select item, shops, rows, lowest from day_offer"), store.sales, store.rows("select * from day_piece")]).toEqual([[[MEAT, 1, 1, 70], [STAR, 1, 1, 5000]], [], []]);
  expect(store.rows("select price, per_bundle, spot from own_price order by n")).toEqual([[80, 0, 0], [100, 0, 0], [70, 1, 0]]);
});

/** Every table with its rows. */
const everything = (its: Database): unknown => Object.fromEntries(its.ask<{ name: string }>("select name from sqlite_schema where type = 'table' order by name").map(({ name }) => [name, its.ask(`select * from ${name}`)]));

describe("a store that is full", () => {
  /** Its bytes: 45 days of 20 visits, each with items of its own and so many places. */
  async function full(places: number): Promise<Uint8Array> {
    const { db: its, bytes } = await opened(), laid = new Store(its);
    makeTables(its);
    laid.begin();
    for (let item = 10; item < 1010; item += 1) its.change("insert into item values (?, ?, null, 'Etc', null, null, null)", [item, `Made-up item ${item}`]);
    for (let day = 100; day < 145; day += 1) {
      for (let seller = 1; seller <= 20; seller += 1) {
        const rows = Array.from({ length: 10 }, (_, at): Row => ({ ...(at % 2 ? offered(50 + at) : sold(1, day)), item: 10 + ((day * 200 + seller * 10 + at) % 1000) })), visit = laid.visit(seller, day, rows);
        if (places) its.change("insert into place values (?, 1, ?)", [visit, "x".repeat(places * 40)]);
        for (let place = 1; place <= places; place += 1) its.change("insert into slot values (?, ?, 1, 1, 70, 1, 1, 0, 0, null)", [visit, place]);
      }
    }
    return bytes();
  }

  test("is summed up without any room to spare, since the places go first", async () => {
    const file = await full(10), { db: its, bytes } = await opened({ file, room: file.length });
    expect(due(its, 145 * DAY, 40)).toEqual([100, 101]);
    for (const day of [100, 101]) sumUp(its, day, 145 * DAY);
    expect(its.ask("select (select count(*) from visit) as whole, (select many from total where what = 'visits') as summed, (select count(*) from day_sale) as sales")).toEqual([{ whole: 860, summed: 40, sales: 200 }]);
    expect((await bytes()).length).toBeLessThanOrEqual(file.length);
  });

  test("whose visits have no places, as an older LeafPeek left them, can lack the room still: then the day stays as it was", async () => {
    const file = await full(0), { db: its } = await opened({ file, room: file.length }), before = everything(its);
    expect(() => sumUp(its, 100, 145 * DAY)).toThrow(/there is no room for this/);
    expect(everything(its)).toEqual(before);
    const { db: wider } = await opened({ file, room: file.length + 100_000 });
    sumUp(wider, 100, 145 * DAY);
    expect(wider.ask("select count(*) as sales from day_sale")).toEqual([{ sales: 100 }]);
  });
});

test("3,000 stores by chance: a shop's sold rows at a price never sum up to more than one visit showed", () => {
  const one = chance(1), tooHigh: string[] = [];
  let [lower, several] = [0, 0];
  for (let number = 0; number < 3000; number += 1) {
    store.begin();
    // For each shop and price the most rows of one visit: in A, in B, and where the world did not read. In every third store there are shops in both
    const most = new Map<string, number[]>(), seen: [what: string, seller: number, day: number, hour: number, rows: number, price: number, world: number | null][] = [], worlds = number % 3 === 0 ? [A, B, null] : [A, A, null];
    const days = Array.from({ length: 1 + one(9) }, () => 10 + one(40)).sort((a, b) => a - b);
    for (const day of days) {
      const seller = 1 + one(2), rows = one(4), price = [100, 120][one(2)]!, hour = one(24), its = rows ? [sold(rows, price)] : [];
      const isLook = one(10) < 5, world = worlds[one(3)]!;
      if (isLook) store.look(`t${seller}`, day, its, { hour, world });
      else store.visit(seller, day, its, { hour, world });
      seen.push([isLook ? "look" : "visit", seller, day, hour, rows, price, world]);
    }
    for (const [what, seller, , , rows, price, world] of seen) {
      // A visit without a world is of the only one in which its seller was seen
      const known = new Set(seen.filter((other) => other[0] === "visit" && other[1] === seller && other[6] !== null).map((other) => other[6])), its = world ?? (what === "visit" && known.size === 1 ? [...known][0]! : null);
      const many = most.get(`${seller} ${price}`) ?? [0, 0, 0], at = [A, B, null].indexOf(its);
      most.set(`${seller} ${price}`, many.map((one, place) => (place === at ? Math.max(one, rows) : one)));
    }
    store.all();
    const rows = Number(store.rows("select coalesce(sum(rows), 0) as rows from day_sale")[0]![0]), wanted = [...most.values()].reduce((sum, [inA, inB, unread]) => sum + (inA! > 0 && inB! > 0 ? Math.max(inA!, unread!) + Math.max(inB!, unread!) : Math.max(inA!, inB!, unread!)), 0);
    if (rows > wanted) tooHigh.push(`${rows} ${wanted} ${JSON.stringify(seen)}`);
    lower += Number(rows < wanted);
    several += Number(days.length > 2 && wanted > 2);
  }
  expect(tooHigh.sort((a, b) => a.length - b.length).slice(0, 3)).toEqual([]);
  expect([lower < 150, several > 1500]).toEqual([true, true]);
}, 120_000);

test("all of a day is done, or nothing of it, whichever table refuses", () => {
  const visits = (): void => {
    store.visit(1, 10, [offered(70), sold(1)], { own: 1, sales: [{ each: 5, pieces: 1 }], looks: [{ price: 5, sold: 0 }] });
    db.change("insert into slot values (1, 1, 1, 1, 70, 1, 1, 0, 0, null)");
    db.change("insert into place values (1, 1, '[]')");
    db.change(`insert into counted values (1, ${10 * DAY}, '[]')`);
    store.look("x", 10, [offered(70)]);
  };
  const refuses = ["insert on day_offer", "insert on day_sale", "insert on day_piece", "insert on own_price", "update on item", "update on world", "update on total", "insert on day_done",
    ...["counted", "offer", "sale", "looked", "slot", "place", "visit", "unnamed_offer", "unnamed", "seller", "seller_world", "stats"].map((table) => `delete on ${table}`)];
  visits();
  const before = everything(db);
  for (const what of refuses) {
    db.run(`create trigger refuses before ${what} begin select raise(abort, 'not now'); end`);
    try {
      expect(() => sumUp(db, 10, NOW), what).toThrow(/not now/);
      expect(everything(db), what).toEqual(before);
    } finally {
      db.run("drop trigger refuses");
    }
  }
  sumUp(db, 10, NOW);
  expect(store.rows("select count(*) as many from visit")).toEqual([[0]]);
});

describe("which days are due", () => {
  const at = (day: number, seconds = 0): number => day * DAY + seconds;

  test("those of which every moment is as old as the setting says, to the second", () => {
    for (const day of [10, 11, 12, 200, 201, 202]) store.visit(1, day, []);
    expect([due(db, at(51) - 1, 40), due(db, at(51), 40), due(db, at(52) - 1, 40), due(db, at(52), 40)]).toEqual([[], [10], [10], [10, 11]]);
    expect([due(db, at(101) - 1, 90), due(db, at(101), 90)]).toEqual([[], [10]]);
  });
  test("counted from the third-newest date with visits at the latest, however many visits a date has", () => {
    for (const day of [10, 11, 52, 52, 53, 53, 54]) store.visit(1, day, []);
    expect(due(db, at(1000), 40)).toEqual([10, 11]);
    store.begin();
    for (const day of [10, 11, 51, 52, 53]) store.visit(1, day, [], { hour: 23 });
    expect(due(db, at(1000), 40)).toEqual([10]);
  });
  test.each([[-DAY - 1, -2], [-DAY, -1], [-1, -1], [0, 0], [5, 0], [DAY - 1, 0], [20_600 * DAY - 1e-3, 20_599], [20_600 * DAY, 20_600]])("the moment %d lies in the day %d, for a visit and for a look", (at, day) => {
    expect(dayOf(at)).toBe(day);
    store.visit(1, at / DAY, [], { hour: 0 });
    db.change("update visit set seen = ?", [at]);
    expect(daysBefore(db, 30_000, 0)).toEqual([day]);
    db.change("delete from visit");
    db.change("insert into unnamed values (1, null, 1, 'm', 'x', ?, ?)", [at, at]);
    expect(daysBefore(db, 30_000, 0)).toEqual([day]);
  });

  test("a moment before 1970, and the last one before a midnight, are due on the day that has them, and go with it", () => {
    const today = 20_600, moments = [-DAY - 1, -DAY, -1, today * DAY - 2 ** -22], days = [-2, -1, -1, today - 1];
    expect(moments.map(dayOf)).toEqual(days);
    for (const at of moments) {
      store.visit(1, at / DAY, [], { hour: 0 });
      db.change("update visit set seen = ?, started = ? where id = (select max(id) from visit)", [at, at]);
      db.change("insert into unnamed values ((select max(id) from visit), null, 1, 'm', 'x', ?, ?)", [at, at]);
    }
    for (const day of [51, 52, 53]) store.visit(1, today + day, []);
    expect(due(db, (today + 53) * DAY, 40)).toEqual([-2, -1, today - 1]);
    for (const day of due(db, (today + 53) * DAY, 40)) sumUp(db, day, NOW);
    expect([due(db, (today + 53) * DAY, 40), store.rows("select count(*) as visits from visit"), store.rows("select * from unnamed")]).toEqual([[], [[3]], []]);
  });

  test("many visits on the newest date are one date", () => {
    for (const day of [10, 11, 12, 51, 52, 53, 53, 53]) store.visit(1, day, []);
    expect(due(db, 53 * DAY + 5, 40)).toEqual([10]);
  });

  test("a clock that is a year ahead on two dates brings none", () => {
    for (const day of [10, 20, 45, 410, 411]) store.visit(1, day, []);
    expect([due(db, at(411), 40), due(db, at(46), 40)]).toEqual([[], []]);
  });
  test("at today's dates too, from the first moment of a day to its last second", () => {
    const today = 20_600;
    for (const [day, hour] of [[10, 0], [11, 24 - 1 / 3600], [12, 0], [13, 24 - 1 / 3600], [50, 24 - 1 / 3600], [51, 0], [52, 0]] as const) store.visit(1, today + day, [], { hour });
    store.look("x", today + 9, [], { hour: 24 - 1 / 3600 });
    store.look("x", today + 12, [], { hour: 0 });
    expect(daysBefore(db, today + 12, 0)).toEqual([today + 9, today + 10, today + 11]);
    expect(due(db, (today + 53) * DAY - 1, 40)).toEqual([today + 9]);
    expect(due(db, (today + 53) * DAY, 38)).toEqual([today + 9, today + 10, today + 11]);
  });

  test("none with fewer than three dates, and looks without a seller are no dates", () => {
    expect(due(db, at(1000), 40)).toEqual([]);
    for (const day of [10, 100]) store.visit(1, day, []);
    for (const day of [11, 12, 101]) store.look("x", day, []);
    expect(due(db, at(1000), 40)).toEqual([]);
    store.visit(1, 102, []);
    expect(due(db, at(1000), 40)).toEqual([]); // the third-newest is the 10th
    store.visit(1, 103, []);
    expect(due(db, at(1000), 40)).toEqual([10, 11, 12]);
  });
  test("with the days that only looks without a seller have", () => {
    for (const day of [60, 61, 62]) store.visit(1, day, []);
    for (const day of [12, 10, 10]) store.look("x", day, []);
    expect(due(db, at(62), 40)).toEqual([10, 12]);
    expect([dayOf(at(10) - 1), dayOf(at(10))]).toEqual([9, 10]);
  });
});
