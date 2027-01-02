// The sums of a day, held row by row against a second reckoning without SQL (market-days-model.ts), on small shops made by chance: few sellers, titles, items and prices, so that they often meet.
import { expect, test } from "vitest";
import { daysBefore, sumUp } from "../market_analyzer/store/days.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { chance, type Item, Model, type ModelVisit } from "./market-days-model.js";
import { opened } from "./market-database.js";

const DAY = 86_400, FIRST = 20_600;
const STORES = Number(process.env.LEAFPEEK_MARKET_STORES ?? 1200);
/** The first and the last throwing star, the numbers beside them, and two items with a price from which on an offer is for the spot. */
const NUMBERS: [number | null, number | null][] = [[2_070_000, null], [2_079_999, null], [2_069_999, null], [2_080_000, null], [4_010_002, 100], [null, 120]];
const ITEMS: Item[] = NUMBERS.map(([number, spot], at) => ({ id: at + 1, isStack: number === 2_070_000 || number === 2_079_999, spot }));
/** Two stats have the same numbers. */
const totals = (stats: number): number => (stats === 3 ? 2 : stats);

function shops(one: (below: number) => number): ModelVisit[] {
  const pick = <T>(all: readonly T[]): T => all[one(all.length)]!, some = <T>(below: number, make: () => T): T[] => Array.from({ length: one(below) }, make);
  const items = [1 + one(6), 1 + one(6)], days = 2 + one(4), price = (): number => pick([80, 100, 100, 120, 200, 240]), bundle = (): number => pick([1, 1, 1, 2, 2, 0]);
  return Array.from({ length: 2 + one(10) }, (_, at) => {
    const isLook = one(3) === 0;
    return {
      id: at + 1, seller: isLook ? null : 1 + one(3), world: pick(isLook ? [1, 1, 2, null, null] : [1, 1, 1, 2, null]), title: pick(isLook ? ["a", "b"] : ["a", "a", "b", null]), own: isLook ? null : pick([0, 0, 0, 1, null] as const),
      // Also at the first and in the last moment of a day, and two at the same
      seen: (FIRST + one(days)) * DAY + pick([0, 3600, 3600, 50_000, DAY - 1]),
      rows: some(5, () => ({ item: pick(items), price: price(), bundle: bundle(), count: one(3), sold: pick([0, 1, 1] as const), rows: pick([0, 1, 1, 2]) })),
      sales: isLook ? [] : some(3, () => ({ item: pick(items), each: pick([50, 80, 100, 120]), pieces: 1 + one(4) })),
      pieces: isLook ? [] : some(5, () => ({ item: pick(items), price: pick([100, 100, 200]), bundle: pick([1, 1, 1, 2]), stats: pick([1, 1, 2, 3]), left: pick([0, 0, 1]), sold: pick([0, 1, 1] as const), ended: pick([null, null, null, null, 5]) })),
    };
  });
}

test(`${STORES} stores by chance: every sum, and everything that outlives the visits, is what a second reckoning says, after each day`, async () => {
  const { db } = await opened(), one = chance(7), momentOf = (from: typeof one): number => [0, 3600, DAY - 1][from(3)]!, added = { offers: 0, sales: 0, pieces: 0, own: 0, "stacks in bundles of 0": 0, "looks without a world beside one with": 0 };
  makeTables(db);
  const tables = db.ask<{ name: string }>("select name from sqlite_schema where type = 'table' and name <> 'total'").map(({ name }) => name);
  const rows = (question: string): unknown[][] => db.ask(question).map((row) => Object.values(row)), sorted = (all: readonly unknown[][]): string[] => all.map((row) => JSON.stringify(row)).sort();
  let waited = 0;
  for (let store = 0; store < STORES; store += 1) {
    const all = shops(one), model = new Model(ITEMS, all), until = FIRST + 1 + one(5), now = (until + one(5)) * DAY + momentOf(one);
    added["stacks in bundles of 0"] += Number(all.some(({ rows: its }) => its.some(({ item, bundle, sold, rows: many }) => ITEMS[item - 1]!.isStack && bundle === 0 && sold === 0 && many > 0)));
    added["looks without a world beside one with"] += Number(all.some((look) => look.seller === null && look.world === null && all.some((other) => other.seller === null && other.world !== null && other.title === look.title && Math.floor(other.seen / DAY) === Math.floor(look.seen / DAY))));
    db.whole(() => {
      for (const name of tables) db.change(`delete from ${name}`);
      db.change("update total set many = 0");
      db.change("insert into world values (1, 'A', null), (2, 'B', null)");
      db.change("insert into totals values (1, '1'), (2, '2')");
      db.change("insert into stats values (1, 'a', 1), (2, 'b', 2), (3, 'c', 2)");
      NUMBERS.forEach(([number, spot], at) => db.change("insert into item values (?, ?, ?, 'Use', null, null, ?)", [at + 1, `item ${at + 1}`, number, spot]));
      for (const visit of all) {
        if (visit.seller === null) {
          db.change("insert into unnamed values (?, ?, 1, 'm', ?, ?, ?)", [visit.id, visit.world, visit.title, visit.seen, visit.seen]);
          visit.rows.forEach((row, n) => db.change("insert into unnamed_offer values (?, ?, ?, ?, ?, ?, ?, ?)", [row.item, visit.id, n, row.price, row.bundle, row.count, row.sold, row.rows]));
          continue;
        }
        db.change("insert or ignore into seller values (?, ?)", [visit.seller, `s${visit.seller}`]);
        if (visit.world !== null) db.change("insert or ignore into seller_world values (?, ?)", [visit.seller, visit.world]);
        db.change("insert into visit values (?, ?, ?, 1, 'm', ?, ?, ?, 1, ?, 1, 0, 0, 1)", [visit.id, visit.seller, visit.world, visit.title, visit.seen, visit.seen, visit.own]);
        visit.rows.forEach((row, n) => db.change("insert into offer values (?, ?, ?, ?, ?, ?, ?, ?, null)", [row.item, visit.id, n, row.price, row.bundle, row.count, row.sold, row.rows]));
        visit.sales.forEach((sale, n) => db.change("insert into sale values (?, ?, ?, ?, ?, ?)", [sale.item, visit.seen, visit.id, n, sale.each, sale.pieces]));
        visit.pieces.forEach((piece, n) => db.change("insert into looked values (?, ?, ?, ?, ?, ?, ?, 0, null, null, 0, ?, ?, null)", [piece.item, visit.id, n, piece.price, piece.bundle, piece.stats, piece.left, piece.ended, piece.sold]));
      }
    });
    expect(daysBefore(db, until, now), `store ${store}, before day ${until}, at ${now}: ${JSON.stringify(all)}`).toEqual(model.days(until, now));
    waited += Number(daysBefore(db, until, now).length < daysBefore(db, until, 0).length);
    for (const day of daysBefore(db, FIRST + 100, (FIRST + 100) * DAY)) {
      sumUp(db, day, (FIRST + 100) * DAY);
      const wanted = { offers: model.offers(day), sales: model.sales(day), pieces: model.pieces(day, totals), own: model.ownPrices(day), items: model.items(day), worlds: model.worlds(day) };
      const found = {
        offers: rows(`select * from day_offer where day = ${day}`), sales: rows(`select * from day_sale where day = ${day}`), pieces: rows(`select * from day_piece where day = ${day}`),
        own: rows("select * from own_price"), items: rows("select id, first, seen from item"), worlds: rows("select id, last from world where last is not null"),
      };
      for (const name of Object.keys(wanted) as (keyof typeof wanted)[]) expect(sorted(found[name]), `store ${store}, day ${day}, ${name}: ${JSON.stringify(all)}`).toEqual(sorted(wanted[name]));
      expect(rows("select many from total order by what").flat(), `store ${store}, day ${day}`).toEqual(model.totals(day));
      expect([rows("select id from visit order by id").flat(), rows("select id from unnamed order by id").flat(), rows("select id from seller order by id").flat()]).toEqual(model.left(day));
      for (const name of ["offers", "sales", "pieces", "own"] as const) added[name] += wanted[name].length;
    }
  }
  expect(waited).toBeGreaterThan(STORES / 10);
  // A store that gives no sums would compare nothing
  for (const [name, many] of Object.entries(added)) expect(many, name).toBeGreaterThan(name.includes(" ") ? STORES / 10 : STORES);
}, 120_000);
