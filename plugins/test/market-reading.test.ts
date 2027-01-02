// The rules of the Market Analyzer's questions to its store that the book `market-store` does not ask, by rows laid by hand: what was summed up, and where the answer is another one than that of the version in Rust on purpose.
import type { Database } from "@leafpeek/plugin-kit";
import { describe, expect, test } from "vitest";
import { sumUp } from "../market_analyzer/store/days.js";
import { type Now, earlierOf, had } from "../market_analyzer/store/earlier.js";
import { type Listing, checkedListings, inPlaces, listingsOf, newestListings, ownHad, ownListings, unnamedOf } from "../market_analyzer/store/listings.js";
import { counts, identity, items, lastSeen, listingCount, newestWorld, worlds } from "../market_analyzer/store/names.js";
import { type SoldPiece, forPrices, noticedSales, soldPieces } from "../market_analyzer/store/sold-pieces.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { opened } from "./market-database.js";

const DAY = 86_400, NOW = 200 * DAY;
/** At noon of this day. */
const on = (day: number): number => day * DAY + DAY / 2;

const WORLDS = "insert into world(name) values ('Windia'), ('Bera')", SELLERS = "insert into seller(name) values ('Seller A'), ('Seller B'), ('Hero A')";
/** Two items called Opal, a glove that only a description named, and one with a name of its own. */
const ITEMS = "insert into item(name, number, category) values ('Opal', null, null), ('Opal', 7, 'Etc'), ('Opal', 8, 'Use'), ('Blue Avenger', null, 'Equip')";
interface Of { seller?: number; world?: number | null; own?: number; finished?: number; title?: string }
const visit = (id: number, seen: number, { seller = 1, world = 1, own = 0, finished = 1, title = "Wares" }: Of = {}): string[] => [
  `insert into visit(id, seller, world, channel, map, title, started, seen, finished, own, pages) values (${id}, ${seller}, ${world}, 3, 'Market', '${title}', ${seen - 10}, ${seen}, ${finished}, ${own}, 1)`,
  ...(world === null ? [] : [`insert or ignore into seller_world values (${seller}, ${world})`]),
];
const offer = (item: number, of: number, { n = 1, price = 700, bundle = 1, count = 1, sold = 0, rows = 1, was = null as number | null } = {}): string => `insert into offer values (${item}, ${of}, ${n}, ${price}, ${bundle}, ${count}, ${sold}, ${rows}, ${was})`;
const look = (id: number, seen: number, world: number | null = 1, title = "Ores"): string => `insert into unnamed values (${id}, ${world}, 3, 'Market', '${title}', ${seen - 10}, ${seen})`;
const lookOffer = (item: number, of: number, { n = 1, price = 700, rows = 1 } = {}): string => `insert into unnamed_offer values (${item}, ${of}, ${n}, ${price}, 1, 1, 0, ${rows})`;

async function store(...rows: readonly (string | readonly string[])[]): Promise<Database> {
  const { db } = await opened();
  makeTables(db);
  for (const sql of [WORLDS, SELLERS, ITEMS, ...rows.flat()]) db.change(sql);
  return db;
}

/** What is left of a visit that this item has no row of any more: its name, and a place that names it. */
const PLACE = "insert into slot values (1, 1, 1, 1, 700, 1, 1, 0, 5, null)";

describe("items, and what is known of a name", () => {
  test("an item that no record has is not shown: one that was misread once, and one that only a place or a description names", async () => {
    const db = await store(visit(1, on(190)), PLACE, "insert into looked(item, visit, n) values (4, 1, 1)", offer(2, 1, { rows: 0 }));
    expect([items(db, 0), identity(db, "Blue Avenger")]).toEqual([[], { id: null, category: "" }]);
    db.change(offer(4, 1, { n: 2, rows: 2 }));
    expect([items(db, 0), identity(db, "Blue Avenger")]).toEqual([[{ name: "Blue Avenger", id: null, category: "Equip", seen: on(190), listings: 2 }], { id: null, category: "Equip" }]);
  });

  test("the category and number come from rows, and never from the first item of that name, which only a place names", async () => {
    const db = await store(visit(1, on(190)), PLACE, offer(2, 1));
    expect([items(db, 0), identity(db, "Opal")]).toEqual([[{ name: "Opal", id: 7, category: "Etc", seen: on(190), listings: 1 }], { id: 7, category: "Etc" }]);
  });

  test("two items of one name: none of the numbers is told in the list, and the page shows the older visit's, whichever was written last", async () => {
    // Visit 2 was written first, and then visit 1 once more: Rust's rows then have higher numbers, and it shows the other one
    const db = await store(visit(1, on(190)), visit(2, on(191)), offer(2, 2), offer(3, 1));
    expect(items(db, on(191))).toEqual([{ name: "Opal", id: null, category: "Use", seen: on(191), listings: 1 }]);
    expect(identity(db, "Opal")).toEqual({ id: 8, category: "Use" });
  });

  test("the one listed most comes first, then the one seen last, then by the letters' codes", async () => {
    const db = await store("insert into item(name) values ('a'), ('Z'), ('é'), ('z')", visit(1, on(190)), visit(2, on(191)), offer(2, 1, { rows: 3 }), offer(4, 2), ...[5, 6, 7, 8].map((item) => offer(item, 1)));
    expect(items(db, 0).map(({ name }) => name)).toEqual(["Opal", "Blue Avenger", "Z", "a", "z", "é"]);
    expect(items(db, on(191)).map(({ name, listings }) => [name, listings])).toEqual([["Blue Avenger", 1], ["Opal", 0], ["Z", 0], ["a", 0], ["z", 0], ["é", 0]]);
  });

  test("an item that only shops without a seller had is among them, and gives way to a visit", async () => {
    const db = await store(look(1, on(190)), look(2, on(192)), lookOffer(3, 1, { rows: 2 }), lookOffer(2, 2));
    expect([items(db, on(192)), identity(db, "Opal")]).toEqual([[{ name: "Opal", id: null, category: "Use", seen: on(192), listings: 1 }], { id: 8, category: "Use" }]);
    for (const sql of [...visit(1, on(191)), offer(2, 1)]) db.change(sql);
    expect([items(db, 0), identity(db, "Opal")]).toEqual([[{ name: "Opal", id: null, category: "Use", seen: on(192), listings: 4 }], { id: 7, category: "Etc" }]);
  });
});

describe("what was summed up still counts", () => {
  const FILLED = [visit(1, on(100)), visit(2, on(100), { seller: 2, world: 2 }), visit(3, on(150)), offer(3, 1), offer(2, 2, { rows: 4 }), offer(2, 2, { n: 2, rows: 0 }), offer(2, 3, { rows: 2 }), offer(4, 2, { n: 3 })].flat();
  const told = (db: Database): unknown => ({ items: items(db, on(150)), opal: identity(db, "Opal"), worlds: worlds(db), newest: newestWorld(db), counts: counts(db), last: lastSeen(db) });

  test("items, their first record, worlds and counts are the same after it, and only the listings are fewer", async () => {
    const db = await store(FILLED), before = told(db);
    expect(before).toEqual({
      items: [{ name: "Opal", id: null, category: "Use", seen: on(150), listings: 2 }, { name: "Blue Avenger", id: null, category: "Equip", seen: on(100), listings: 0 }], opal: { id: 8, category: "Use" },
      worlds: ["Bera", "Windia"], newest: "Windia", counts: { visits: 3, rows: 8 }, last: on(150),
    });
    expect(listingCount(db)).toBe(4);
    sumUp(db, 100, NOW);
    expect([told(db), listingCount(db)]).toEqual([before, 1]);
  });

  test("all of it is: when a shop was last seen is known still", async () => {
    const db = await store(FILLED), before = told(db);
    for (const day of [100, 150]) sumUp(db, day, NOW);
    // Only what was listed lately is asked of whole visits alone: nobody asks it for so long ago
    const old = before as { items: object[] };
    expect([told(db), listingCount(db)]).toEqual([{ ...old, items: old.items.map((one) => ({ ...one, listings: 0 })) }, 0]);
  });

  test("the looks too, where the item that came first stays the first", async () => {
    const db = await store(look(1, on(100)), look(2, on(150)), lookOffer(3, 1), lookOffer(2, 2));
    const before = [items(db, on(150)), identity(db, "Opal")];
    sumUp(db, 100, NOW);
    expect([items(db, on(150)), identity(db, "Opal")]).toEqual(before);
    expect(before[1]).toEqual({ id: 8, category: "Use" });
  });
});

describe("worlds", () => {
  test("the newest is that of the visit with the highest number, whole or summed up, and never that of a shop without a seller", async () => {
    const db = await store("insert into world(name) values ('Scania')", look(1, on(199), 3));
    expect([worlds(db), newestWorld(db)]).toEqual([[], null]);
    // A day that waits kept visit 1, and visit 5 is gone
    for (const sql of [...visit(1, on(90)), "update world set last = 5 where id = 2"]) db.change(sql);
    expect([worlds(db), newestWorld(db)]).toEqual([["Bera", "Windia"], "Bera"]);
    for (const sql of [...visit(6, on(91)), ...visit(7, on(92), { world: null })]) db.change(sql);
    expect(newestWorld(db)).toBe("Windia");
  });

  test("before the first visit", async () => {
    const db = await store();
    expect([counts(db), listingCount(db), lastSeen(db), items(db, 0), worlds(db), newestWorld(db)]).toEqual([{ visits: 0, rows: 0 }, 0, null, [], [], null]);
  });
});

/** What a visit has of a piece: `item` 4 is the glove. */
const looked = (id: number, n: number, { price = 700, slot = null as number | null, read = 5, ended = null as number | null, sold = 0 } = {}): string =>
  `insert into looked values (4, ${id}, ${n}, ${price}, 1, 1, 7, 0, null, null, ${read}, ${ended}, ${sold}, ${slot})`;
const STATS = ["insert into totals values (1, '[[\"STR\",5]]')", `insert into stats values (1, '[["STR", 5, 0]]', 1)`];
const place = (id: number, slot: number, { item = 4, price = 700, sold = 0 } = {}): string => `insert into slot values (${id}, ${slot}, ${item}, 1, ${price}, 1, 1, ${sold}, 5, null)`;
const where = (rows: readonly Listing[]): unknown[] => rows.map(({ visit: of, price }) => [of, price]);

describe("listings", () => {
  test("of two visits last seen at one moment the older one comes first, also when it was written again after the younger one", async () => {
    // Rust goes by its rows' numbers, which visit 1 got anew when it was written again: it shows visit 2 first
    const db = await store(visit(1, on(190)), visit(2, on(190), { seller: 2 }), visit(3, on(191)), offer(2, 2, { price: 20 }), offer(2, 3, { price: 30 }), offer(2, 1, { price: 11 }), offer(2, 1, { n: 2, price: 12 }));
    const all = [[3, 30], [1, 11], [1, 12], [2, 20]];
    expect([where(listingsOf(db, "Opal", 0, null)), where(newestListings(db, 9, 0)), where(newestListings(db, 2, 1))]).toEqual([all, all, all.slice(1, 3)]);
  });

  test("the look-back begins at its moment, and neither rows that were not seen nor bundles of 0 are listed", async () => {
    const db = await store(visit(1, on(190)), visit(2, on(191)), offer(2, 1), offer(2, 2), offer(2, 2, { n: 2, rows: 0 }), offer(2, 2, { n: 3, bundle: 0 }), offer(3, 2, { n: 4, price: 800, bundle: 100 }));
    expect([where(listingsOf(db, "Opal", on(190), null)), where(listingsOf(db, "Opal", on(190) + 0.5, null))]).toEqual([[[2, 700], [2, 800], [1, 700]], [[2, 700], [2, 800]]]);
    expect(listingsOf(db, "Opal", on(191), null).map(({ each, id, category }) => [each, id, category])).toEqual([[700, 7, "Etc"], [8, 8, "Use"]]);
  });

  test("a clock that was set back: a visit that came later and is dated before the look-back is no answer, and the one behind it is", async () => {
    const db = await store(visit(1, on(190)), visit(2, on(100)), visit(3, on(191)), ...[1, 2, 3].map((id) => offer(2, id)));
    expect(where(listingsOf(db, "Opal", on(150), null))).toEqual([[3, 700], [1, 700]]);
  });

  test("a world's prices: its own visits, those of sellers who were seen there alone, and those of whom nobody knows a world", async () => {
    // Seller A was seen in Windia, Seller B in both, and the hero in none
    const db = await store(visit(1, on(190)), visit(2, on(190), { world: null }), visit(3, on(190), { seller: 2 }), visit(4, on(190), { seller: 2, world: 2 }), visit(5, on(190), { seller: 2, world: null }), visit(6, on(190), { seller: 3, world: null }),
      ...[1, 2, 3, 4, 5, 6].map((id) => offer(2, id)), look(1, on(190)), look(2, on(190), 2), look(3, on(190), null), ...[1, 2, 3].map((id) => lookOffer(2, id)));
    const visits = (world: string | null): unknown[] => [...listingsOf(db, "Opal", 0, world), ...unnamedOf(db, "Opal", 0, world)].map(({ visit: of }) => of);
    expect(["Windia", "Bera", "Scania", null].map(visits)).toEqual([[1, 2, 3, 6, -1, -3], [4, 6, -2, -3], [6, -3], [1, 2, 3, 4, 5, 6, -1, -2, -3]]);
    expect(listingsOf(db, "Opal", 0, "Windia").map(({ server }) => server)).toEqual(["Windia", null, "Windia", null]);
  });

  test("a shop without a seller: the number below 0, no seller, and not the own one", async () => {
    const db = await store(look(1, on(190)), look(2, on(191), null, "More"), lookOffer(2, 2), lookOffer(2, 1, { rows: 2 }), lookOffer(2, 1, { n: 2, rows: 0 }));
    expect(unnamedOf(db, "Opal", 0, null)).toEqual([
      { name: "Opal", id: 7, category: "Etc", price: 700, perBundle: 1, count: 1, sold: false, rows: 1, was: null, visit: -2, seller: null, title: "More", server: null, channel: 3, map: "Market", time: on(191), own: false, each: 700 },
      { name: "Opal", id: 7, category: "Etc", price: 700, perBundle: 1, count: 1, sold: false, rows: 2, was: null, visit: -1, seller: null, title: "Ores", server: "Windia", channel: 3, map: "Market", time: on(190), own: false, each: 700 },
    ]);
    expect(unnamedOf(db, "Opal", on(191), null)).toHaveLength(1);
  });
});

describe("listings with their checks", () => {
  test("the checks go to the first of alike rows, those of a slot first, and none that ended", async () => {
    const db = await store(STATS, visit(1, on(190)), offer(4, 1), offer(4, 1, { n: 2, count: 2 }), offer(4, 1, { n: 3, sold: 1 }), looked(1, 1, { read: 4 }), looked(1, 2, { slot: 9 }), looked(1, 3, { slot: 2, read: 6 }), looked(1, 4, { ended: 7 }), looked(1, 5, { sold: 1 }));
    const found = checkedListings(db, "Blue Avenger", 0, null);
    expect(found.map(({ checks, alike }) => [checks.map(({ slot, check }) => [slot, check.read]), alike])).toEqual([[[[2, 6], [9, 5], [null, 4]], 3], [[], 1], [[[null, 5]], 1]]);
    expect(found[0]!.checks[0]!.check).toEqual({ name: "Blue Avenger", id: null, price: 700, perBundle: 1, stats: [["STR", 5, 0]], slots: 7, improved: 0, gender: null, typeShown: null, read: 6, sold: false, ended: null, spot: null, soldHere: false });
  });

  test("how many alike rows there are on all pages: as many as places showed them, without those that sold meanwhile", async () => {
    const db = await store(visit(1, on(190)), offer(4, 1, { rows: 3 }), offer(4, 1, { n: 2, sold: 1 }), place(1, 1), place(1, 2), place(1, 7), place(1, 8), place(1, 9, { sold: 1 }), place(1, 10, { sold: 1 }), visit(2, on(191)), offer(4, 2), place(2, 1, { sold: 1 }));
    expect(checkedListings(db, "Blue Avenger", 0, null).map(({ visit: of, sold, alike }) => [of, sold, alike])).toEqual([[2, false, 0], [1, false, 4], [1, true, 2]]);
  });

  test("rows of visits by the places, but of the own shop by the rows alone", async () => {
    const db = await store(visit(1, on(190)), visit(2, on(191), { seller: 3, own: 1 }), ...[1, 2].flatMap((id) => [offer(4, id), offer(4, id, { n: 2, price: 800, rows: 2 }), place(id, 1), place(id, 2), place(id, 7), place(id, 8, { price: 800 })]));
    const places = inPlaces(db, "Blue Avenger", 0), rows = listingsOf(db, "Blue Avenger", 0, null);
    expect(places.rows(rows, () => "all")).toEqual([{ by: "all", visit: 2, rows: 3 }, { by: "all", visit: 1, rows: 5 }]);
    expect(places.rows(rows, ({ price }) => String(price))).toEqual([{ by: "700", visit: 2, rows: 1 }, { by: "800", visit: 2, rows: 2 }, { by: "700", visit: 1, rows: 3 }, { by: "800", visit: 1, rows: 2 }]);
  });

  test("a place of a visit in whose rows the item is not says nothing", async () => {
    const db = await store(visit(1, on(190)), place(1, 1));
    expect(inPlaces(db, "Blue Avenger", 0).of({ visit: 1, price: 700, perBundle: 1, sold: false })).toBe(0);
  });
});

describe("the player's own last price", () => {
  const MINE = { seller: 3, own: 1 };
  test("is that of the newest record with the item, also of rows that were only stocked, and not one for the shop's place", async () => {
    const db = await store("update item set spot = 100000 where name = 'Opal'", visit(1, on(189), MINE), visit(2, on(190), MINE), visit(3, on(191), MINE), visit(4, on(192)), offer(2, 1), offer(2, 2, { price: 800, rows: 0 }), offer(3, 2, { n: 2, price: 900, sold: 1 }),
      offer(2, 2, { n: 3, price: 100_000 }), offer(2, 3, { price: 100_000 }), offer(2, 4, { price: 5 }));
    const rows = [{ price: 800, perBundle: 1, sold: false, category: "Etc", id: 7 }, { price: 900, perBundle: 1, sold: true, category: "Use", id: 8 }];
    expect([ownListings(db, "Opal", null), ownHad(db, "Opal", null)]).toEqual([{ seen: on(190), rows }, true]);
    expect([ownListings(db, "Blue Avenger", null), ownHad(db, "Blue Avenger", null)]).toEqual([null, false]);
    // Only for the place: the shop had it, and no price is known
    for (const id of [1, 2]) db.change(`delete from offer where visit = ${id}`);
    expect([ownListings(db, "Opal", null), ownHad(db, "Opal", null)]).toEqual([null, true]);
  });

  test("is the same after its day is summed up, in each world, and a newer whole visit goes before it", async () => {
    const db = await store(visit(1, on(100), MINE), visit(2, on(101), { ...MINE, world: 2 }), visit(3, on(150)), offer(2, 1), offer(3, 1, { n: 2, price: 710 }), offer(2, 2, { price: 800 }));
    const told = (): unknown => [null, "Windia", "Bera", "Scania"].map((world) => [ownListings(db, "Opal", world), ownHad(db, "Opal", world)]), before = told();
    expect(before).toEqual([[{ seen: on(101), rows: [expect.objectContaining({ price: 800 })] }, true], [{ seen: on(100), rows: [expect.objectContaining({ price: 700 }), expect.objectContaining({ price: 710 })] }, true], [{ seen: on(101), rows: [expect.anything()] }, true], [null, false]]);
    for (const day of [100, 101]) sumUp(db, day, NOW);
    expect(told()).toEqual(before);
    for (const sql of [...visit(4, on(150), MINE), offer(2, 4, { price: 900 })]) db.change(sql);
    expect([ownListings(db, "Opal", "Windia"), ownListings(db, "Opal", "Bera")]).toEqual([{ seen: on(150), rows: [expect.objectContaining({ price: 900 })] }, { seen: on(101), rows: [expect.objectContaining({ price: 800 })] }]);
  });
});

describe("earlier visits of a shop", () => {
  const NOW_THERE: Now = { seller: "Seller A", server: "Windia", title: "Wares", map: "Market", started: on(192) };
  /** When each of them began, as far as the checks that were hovered in them say it. */
  const reads = (db: Database, now: Partial<Now> = {}, below = Infinity): unknown[] => earlierOf(db, { ...NOW_THERE, ...now }, below).map(({ loose }) => loose.map(({ read }) => read));
  /** Three visits of one shop, a day apart, with one check each. */
  const three = (...more: (string | readonly string[])[]): Promise<Database> =>
    store(STATS, ...[1, 2, 3].flatMap((id) => [...visit(id, on(188 + id)), `update visit set title = 'Wares', map = 'Market' where id = ${id}`, offer(4, id), looked(id, 1, { read: on(188 + id) })]), ...more);

  test("the last one first, and only those with a lower number and of the same shop", async () => {
    const db = await three(), [one, two, last] = [1, 2, 3].map((id) => [on(188 + id)]);
    expect([reads(db), reads(db, {}, 3), reads(db, {}, 1)]).toEqual([[last, two, one], [two, one], []]);
    expect([reads(db, { title: "Others" }), reads(db, { title: "" }), reads(db, { server: "Bera" }), reads(db, { seller: "Nobody" }), reads(db, { started: on(199) })]).toEqual([[], [], [], [], []]);
    db.change("update visit set title = 'Others' where id = 2");
    expect(reads(db)).toEqual([last]);
  });

  test("they end before one that is older than a visit that was summed up", async () => {
    const db = await three(visit(4, on(100), { seller: 2 }), visit(5, on(191))), all = reads(db);
    expect(all).toHaveLength(4);
    for (const [gone, left] of [[4, 1], [2, 1]] as const) { db.change(`delete from visit where id = ${gone}`); expect(reads(db)).toHaveLength(left); }
    db.change("delete from visit where id = 5");
    expect(reads(db)).toEqual([]);
  });

  test("they end before one of which anything cannot be read: an older check could stand on another piece", async () => {
    const damages = [
      "update visit set title = x'00' where id = 2", "update visit set seen = 'x' where id = 2", "update visit set finished = 'x' where id = 2", "update visit set pages = 'x' where id = 2", "update looked set price = 'x' where visit = 2",
      "update looked set ended = 'x' where visit = 2", "update looked set stats = 9 where visit = 2", "insert into slot values (2, 1, 4, 1, 'x', 1, 1, 0, 5, null)", "insert into slot values (2, 1, 77, 1, 700, 1, 1, 0, 5, null)",
      "insert into slot values (2, 35184372088832, 4, 1, 700, 1, 1, 0, 5, null)", "update offer set rows = 'x' where visit = 2", "update offer set price = 9223372036854775807 where visit = 2", "update offer set item = 77 where visit = 2",
      "update looked set left = 9223372036854775807 where visit = 2",
    ];
    for (const damage of damages) expect([damage, reads(await three(damage))]).toEqual([damage, [[on(191)]]]);
    expect(reads(await three("update offer set count = 'x', was = 'x' where visit = 2"))).toHaveLength(3); // nobody asks for these
  });

  test("had: in rows, checks or places, of this seller alone", async () => {
    const db = await store(STATS, visit(1, on(190)), visit(2, on(190), { seller: 2 }), "insert into item(id, name) values (9, 'Garnet')", offer(2, 1), looked(1, 1), place(1, 1, { item: 9 }));
    expect(["Opal", "Blue Avenger", "Garnet", "Nothing"].map((name) => [had(db, "Seller A", name), had(db, "Seller B", name)])).toEqual([[true, false], [true, false], [true, false], [false, false]]);
  });
});

describe("sold pieces", () => {
  const SOLD = { sold: 1 }, GLOVE = "Blue Avenger";
  /** Visits of a shop whose whole list was read, on these days, each with so many sold gloves. */
  const evenings = (...them: (readonly [id: number, day: number, sold: number, of?: Of])[]): string[] =>
    them.flatMap(([id, day, rows, of]) => [...visit(id, on(day) + 10, of), `update visit set last = 3, reads = 3, certain = 1 where id = ${id}`, ...(rows ? [offer(4, id, { ...SOLD, rows })] : [])]);
  const told = (pieces: readonly SoldPiece[]): unknown[] => pieces.map(({ visit: of, rows, time }) => [of, rows, time]);
  const sold = (db: Database, { since = 0, now = NOW, world = null as string | null } = {}): readonly SoldPiece[] => soldPieces(db, GLOVE, since, world, now);

  test("each once, by the visit that saw it first, also where that one is older than the look-back", async () => {
    const db = await store(evenings([1, 150, 0], [2, 151, 1], [3, 152, 1], [4, 153, 2]));
    expect(told(sold(db))).toEqual([[4, 1, on(153)], [2, 1, on(151)]]);
    expect(told(sold(db, { since: on(152) }))).toEqual([[4, 1, on(153)]]);
  });

  test("dated in the future: it counts in no price and is told all the same, until its date has come", async () => {
    // Nothing says by how much the clock was ahead: it is the shop's first visit, and nobody played until 60 days later
    const db = await store(evenings([1, 110 + 365, 1]), visit(2, on(170), { seller: 2 }));
    for (const day of [111, 170, 474]) {
      const its = sold(db, { since: on(day - 30), now: on(day) });
      expect([day, told(its), its.map(({ isAhead }) => isAhead), forPrices(its)]).toEqual([day, [[1, 1, on(475)]], [true], []]);
    }
    expect(forPrices(sold(db, { since: on(446), now: on(476) }))).toHaveLength(1);
    expect(sold(db, { since: on(476), now: on(506) })).toEqual([]);
  });

  test("a clock that was ahead for one evening between others is put right, and the piece counts", async () => {
    const its = sold(await store(evenings([1, 148, 0], [2, 150 + 365, 1], [3, 152, 1])), { now: on(153) });
    expect([told(its), forPrices(its).length]).toEqual([[[2, 1, on(148) + 10]], 1]);
  });

  test("a visit of which a row, a place or a check cannot be read is left out whole: no sale is counted twice", async () => {
    const all = evenings([1, 150, 0], [2, 151, 1], [3, 152, 1], [4, 153, 1]);
    for (const damage of [
      "update offer set rows = 'x' where visit = 3", "update offer set price = 9223372036854775807 where visit = 3", "update offer set sold = 'x' where visit = 3",
      "insert into slot values (3, 1, 4, 1, 'x', 1, 1, 1, 5, null)", "insert into slot values (3, 35184372088832, 4, 1, 700, 1, 1, 1, 5, null)", looked(3, 1, { sold: 1 }).replace(", 1, 7,", ", 99, 7,"), "update visit set title = x'00' where id = 3",
    ]) expect([damage, told(sold(await store(STATS, all, damage)))]).toEqual([damage, [[2, 1, on(151)]]]);
  });

  test("a place tells of a sold row that the list does not, and a check of which piece it was", async () => {
    const db = await store(STATS, evenings([1, 150, 0, { own: 1, seller: 3 }]), offer(4, 1), place(1, 2, { sold: 1 }), looked(1, 1, { sold: 1, slot: 2 }));
    expect(sold(db)).toEqual([expect.objectContaining({ visit: 1, rows: 1, own: true, seller: "Hero A", server: "Windia", price: 700, each: 700, check: expect.objectContaining({ stats: [["STR", 5, 0]], sold: true }) })]);
  });

  test("of a world: a seller's visits with it and without one are one shop, and those of another world another one", async () => {
    const db = await store(evenings([1, 150, 1], [2, 151, 1, { world: null }], [3, 151, 1, { seller: 2 }], [4, 152, 1, { seller: 2, world: 2 }], [5, 152, 1, { seller: 3, world: null }]));
    const visits = (world: string | null): unknown[] => sold(db, { world }).map(({ visit: of, server }) => [of, server]);
    expect([visits("Windia"), visits("Bera"), visits("Scania")]).toEqual([[[5, null], [3, "Windia"], [1, "Windia"]], [[5, null], [4, "Bera"]], [[5, null]]]);
    expect(visits(null)).toHaveLength(4);
  });

  test("noticed sales: in the order of their times, of a world, and without those that cannot be read", async () => {
    const sale = (of: number, n: number, day: number, each: number | string): string => `insert into sale values (2, ${on(day)}, ${of}, ${n}, ${each}, 3)`;
    const db = await store(visit(1, on(150)), visit(2, on(151), { seller: 2, world: 2 }), sale(1, 1, 150, 700), sale(2, 1, 149, 800), sale(1, 2, 150, "'x'"), sale(1, 3, 120, 900));
    const its = (world: string | null): unknown[] => noticedSales(db, "Opal", on(140), world).map(({ each, items: many, seller }) => [each, many, seller]);
    expect([its(null), its("Windia"), its("Scania")]).toEqual([[[800, 3, "Seller B"], [700, 3, "Seller A"]], [[700, 3, "Seller A"]], []]);
  });
});
