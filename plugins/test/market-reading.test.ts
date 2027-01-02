// The rules of the Market Analyzer's questions to its store that the book `market-store` does not ask, by rows laid by hand: what was summed up, and where the answer is another one than that of the version in Rust on purpose.
import type { Database } from "@leafpeek/plugin-kit";
import { describe, expect, test } from "vitest";
import { sumUp } from "../market_analyzer/store/days.js";
import { counts, identity, items, lastSeen, listingCount, newestWorld, worlds } from "../market_analyzer/store/names.js";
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
