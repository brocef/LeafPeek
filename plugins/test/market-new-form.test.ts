// An old store of the Market Analyzer goes into the new tables, and the questions of market-old-rows.ts give every row back. Steps 6 and 11 of the move rest on that: there the same questions say what the plugin wrote.
import { readFileSync } from "node:fs";
import type { Database } from "@leafpeek/plugin-kit";
import { playBookInTurn } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { daysBefore, sumUp } from "../market_analyzer/store/days.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { type Fields, bookFrom, storeNow } from "./market-book.js";
import { opened } from "./market-database.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { type Laid, comeOver, madeWith, oldStore } from "./market-new-form.js";
import { OLD_ROWS } from "./market-old-rows.js";

const { items } = LEAFPEEK;
const WIDE: Record<string, number> = { visits: 11, listings: 10, sales: 7, checks: 14, slots: 11, stocked: 2, counted: 3, places: 3, unnamed: 7, unnamed_rows: 9 };

/** One database for all, since each store begins with none of the rows of the one before. */
const { db } = await opened();
makeTables(db);
const tables = db.ask<{ name: string }>("select name from sqlite_schema where type = 'table' and name <> 'total'").map(({ name }) => name);

function gives(question: string, from: Database = db): unknown[][] { return from.ask(question).map((row) => Object.values(row)); }

/** What the old tables hold by the new ones, when this store has come over. */
function back(laid: Laid): Record<string, unknown[][]> {
  db.whole(() => { for (const name of tables) db.change(`delete from ${name}`); });
  const old = oldStore(laid);
  try {
    comeOver(old, db, { items });
  } finally {
    old.close();
  }
  return Object.fromEntries(Object.entries(OLD_ROWS).map(([table, question]) => [table, gives(question)]));
}

/** A book's rows as the questions give them: by what stands first after the row's number, and else in their order. The columns that an older file lacks are null. */
function wanted(rows: Laid["rows"]): Record<string, unknown[][]> {
  return Object.fromEntries(Object.entries(OLD_ROWS).map(([table, question]) => {
    const numbered = / as row, /.test(question), its = [...(rows[table] ?? [])].sort(([one], [other]) => Number(one) - Number(other));
    const all = its.map((row) => [...row, ...Array<null>(WIDE[table]! + 1 - row.length).fill(null)]).map((row) => (numbered ? row : row.slice(1)));
    return [table, numbered ? all : all.sort(([one], [other]) => (one === other ? 0 : (one as number) < (other as number) ? -1 : 1))];
  }));
}

test("from which price an offer is for the shop's spot", () => {
  const laid = oldRows();
  back(laid);
  const from = Object.fromEntries(gives("select name, spot from item"));
  expect(from).toMatchObject({ "Silver Ore": 100_000, "Amethyst Ore": 200_000, "Work Gloves": null, "Subi Throwing-Stars": null, "An item that no table has": null });
});

test("without the game's item tables it ends with an error", () => {
  const old = oldStore(oldRows());
  expect(() => comeOver(old, db, { items: undefined as never })).toThrow();
  old.close();
});

const SCHEMA = [
  "create table visits (id integer primary key, seller text not null, server text, channel integer, map text, title text, started real not null, seen real not null, finished integer not null, own integer, pages integer)",
  "create table listings (visit integer not null, name text not null, item_id integer, category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null, rows integer not null, was real)",
  "create table sales (visit integer not null, name text not null, item_id integer, category text, each real not null, items integer not null, time real not null)",
  "create table checks (visit integer not null, name text not null, item_id integer, price integer not null, per_bundle integer not null, stats text not null, slots integer not null, improved integer, gender text, type text, read real not null, ended real, sold integer not null, slot integer)",
  "create table slots (visit integer not null, slot integer not null, certain integer not null, name text, item_id integer, price integer, per_bundle integer, count integer, sold integer, seen real not null, read real, primary key (visit, slot))",
  "create table stocked (seller text not null, server text)",
  "create table counted (visit integer primary key, opened real not null, sold text not null)",
  "create table places (visit integer primary key, pages integer, shown text not null)",
  "create table unnamed (id integer primary key, server text, channel integer, map text, title text not null, started real not null, seen real not null)",
  "create table unnamed_rows (unnamed integer not null, name text not null, item_id integer, category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null, rows integer not null)",
];

/** The same rows, with this old price of every stack of throwing stars that has one. */
const withStars = (rows: Laid["rows"], was: number | null): Laid["rows"] => ({ ...rows, listings: rows.listings!.map((row) => (Number(row[3]) >= 2_070_000 && Number(row[3]) <= 2_079_999 && row.at(-1) !== null ? [...row.slice(0, -1), was] : row)) });

/** An old store with one of everything: items with one name and two numbers or categories, sellers in both worlds and in none, rows of one visit in an order that no column tells. */
function oldRows(): Laid {
  const ATTACK = '[["Weapon Attack", 3, 2], ["DEX", 1, 0]]', SAME = '[["DEX", 1, 1], ["Weapon Attack", 3, 0]]';
  return {
    schema: SCHEMA,
    rows: {
      visits: [
        [3, 3, "Hero A", "World A", 5, "Market 1", "Ores", 1000.25, 1010.5, 1, 0, 2], [4, 4, "Hero B", null, null, null, null, 2000, 2000, 1, null, null], [9, 9, "Hero A", "World B", 1, "Market 2", "Caps", 3000, 3001, 1, 0, 1],
        [12, 12, "Mine", "World A", 1, "Market 1", "My shop", 4000, 4100, 0, 1, 1],
      ],
      listings: [
        [7, 9, "Work Gloves", 1082002, "Equip", 500, 1, 1, 0, 2, null], [8, 3, "Silver Ore", 4010002, "Etc", 900, 10, 3, 0, 1, 95.5], [9, 3, "An item that no table has", null, null, 5, 1, 1, 1, 1, null], [10, 3, "Amethyst Ore", 4020001, "Etc", 7, 1, 1, 0, 1, null],
        [11, 3, "Silver Ore", 4010002, "Use", 901, 10, 3, 0, 1, null], [12, 3, "Silver Ore", 4010003, "Etc", 902, 10, 3, 1, 1, null], [13, 12, "Subi Throwing-Stars", 2070000, "Use", 644444, 700, 1, 0, 0, 5.5], [14, 3, "Silver Ore", 4010002, "Etc", 900, 10, 2, 0, 1, null],
      ],
      sales: [[1, 9, "Work Gloves", 1082002, "Equip", 500, 1, 3000.5], [2, 3, "Silver Ore", 4010002, "Etc", 90.5, 20, 1009], [3, 3, "Silver Ore", 4010002, "Etc", 90.5, 10, 1005]],
      checks: [
        [1, 9, "Work Gloves", 1082002, 500, 1, ATTACK, 3, 2, "Female", "Gloves", 3000.1, null, 0, 1], [2, 9, "Work Gloves", 1082002, 500, 1, SAME, 3, null, null, null, 3000, 3000.9, 1, null], [3, 9, "A cap of which only a check tells", 77, 1, 1, ATTACK, 0, 0, "", "", 3000, null, 0, 2],
      ],
      slots: [[1, 9, 1, 1, "Work Gloves", 1082002, 500, 1, 1, 0, 3001, 3000.1], [2, 9, 2, 0, null, null, null, null, null, null, 3001, null], [3, 9, 4, 1, "A slot's own item", null, 5, 1, 1, 1, 3001, null], [4, 3, 1, 1, "Silver Ore", 4010002, 900, 10, 3, 0, 1010, null]],
      stocked: [[1, "Mine", "World B"], [2, "Another", null], [3, "Mine", null]],
      counted: [[12, 12, 4000, '[["Silver Ore", 90, 20]]']],
      places: [[9, 9, 1, '[[1, "Work Gloves", 500, 1, 1, 0, 0]]'], [3, 3, null, "[]"]],
      unnamed: [[2, 2, "World C", 5, "Market 1", "Ores", 1020, 1030], [5, 5, null, null, null, "", 1040, 1041]],
      unnamed_rows: [[1, 5, "Silver Ore", 4010002, "Etc", 3, 1, 1, 0, 1], [2, 2, "Only a look has this", null, "", 3, 1, 1, 0, 1], [3, 2, "Amethyst Ore", 4020001, "Etc", 3, 2, 1, 1, 1]],
    },
  };
}

test("an old store with one of everything comes back row by row, in the order within each visit", () => {
  const laid = oldRows();
  expect(back(laid)).toEqual(wanted(withStars(laid.rows, null)));
  expect(gives("select last, reads, certain from visit order by id")).toEqual([[1, 1, 1], [0, 0, 1], [4, 2, 0], [0, 0, 1]]);
  expect(gives("select s.name as seller, w.name as world from seller_world b join seller s on s.id = b.seller join world w on w.id = b.world order by s.name, w.name")).toEqual([["Hero A", "World A"], ["Hero A", "World B"], ["Mine", "World A"]]);
  // Two looks with the same numbers of which scrolls added others: two stats with one total
  expect(gives("select count(*) as stats, count(distinct totals) as totals from stats")).toEqual([[2, 1]]);
});

describe("the old price of a stack of throwing stars is worked out as the store comes over", () => {
  type Before = [id: number, seller: string, world: string | null, finished: number, prices: number[]];
  /** What the last of these visits has as its old price, where an older LeafPeek stored that of a single star. */
  const was = (...visits: Before[]): unknown => {
    const rows = {
      visits: visits.map(([id, seller, world, finished]) => [id, id, seller, world, 1, "m", "t", id, id + 1, finished, 0, 1]),
      listings: visits.flatMap(([id, , , , prices]) => prices.map((price, at) => [id * 10 + at, id, "Subi Throwing-Stars", 2070000, "Use", price, 700, 1, 0, 1, 5.5])),
    };
    back({ schema: SCHEMA, rows });
    return gives(`select was from offer where visit = ${visits.at(-1)![0]} order by n limit 1`)[0]![0];
  };
  const now: Before = [9, "A", "World A", 1, [300]];
  test.each<[string, Before[], number | null]>([
    ["the lowest of the visit before", [[3, "A", "World A", 1, [100]], [4, "A", "World A", 1, [500, 400]], now], 400],
    ["none where a price is there still", [[4, "A", "World A", 1, [300, 200]], now], null],
    ["none where the visit before had no such stack", [[3, "A", "World A", 1, [100]], [4, "A", "World A", 1, []], now], null],
    ["not of another seller, of another world, or of a visit that did not end well", [[3, "A", "World A", 1, [400]], [5, "B", "World A", 1, [1]], [6, "A", "World B", 1, [2]], [7, "A", "World A", 0, [3]], now], 400],
    ["of a visit without a world too, where the seller was seen in no other", [[3, "A", "World A", 1, [100]], [4, "A", null, 1, [400]], now], 400],
    ["and not where the seller was", [[3, "A", "World A", 1, [400]], [4, "A", null, 1, [1]], [5, "A", "World B", 1, [2]], now], 400],
    ["without a world: that of the only one", [[3, "A", "World A", 1, [400]], [9, "A", null, 1, [300]]], 400],
    ["without a world where there are two: of the last that has none either", [[2, "A", null, 1, [400]], [3, "A", "World A", 1, [1]], [4, "A", "World B", 1, [2]], [9, "A", null, 1, [300]]], 400],
  ])("%s", (_, visits, wanted) => expect(was(...visits)).toBe(wanted));
});

test.each([
  ["item", ["listings", "sales", "checks", "slots", "unnamed_rows"]], ["stats", ["checks"]], ["seller", ["visits"]], ["world", ["visits", "unnamed"]],
])("a row whose %s is missing does not fall out, and says so", (table, shows) => {
  const before = back(oldRows());
  db.change(`delete from ${table}`);
  for (const [name, question] of Object.entries(OLD_ROWS)) {
    const [then, now] = [before[name] as unknown[][], gives(question)];
    expect(now.length, name).toBe(then.length);
    expect(new RegExp(`"${table} \\d+ is missing"`).test(JSON.stringify(now)), name).toBe(shows.includes(name));
    if (!shows.includes(name)) expect(now, name).toEqual(then);
  }
});

test("an older file lacks tables and columns, and a visit that is not there brings nothing", () => {
  const schema = [SCHEMA[0]!.replace(", own integer, pages integer", ""), SCHEMA[1]!, SCHEMA[2]!, SCHEMA[3]!.replace(", slot integer", "")];
  const rows = { visits: [[1, 1, "Hero A", null, 1, "m", "t", 5, 6, 1]], listings: [[1, 1, "Apple", 2010000, "Use", 5, 1, 1, 0, 1, null]], checks: [[1, 1, "Cap", 5, 5, 1, "[]", 0, 0, null, null, 5, null, 0]] };
  expect(back({ schema, rows })).toEqual(wanted(rows));
  const lost = { ...rows, listings: [...rows.listings, [2, 77, "Apple", 2010000, "Use", 5, 1, 1, 0, 1, null]] };
  expect(back({ schema, rows: lost })).toEqual(wanted(rows));
});

test("old visits can come without their places, and keep what these said of their number", () => {
  const old = oldStore(oldRows());
  db.whole(() => { for (const name of tables) db.change(`delete from ${name}`); });
  comeOver(old, db, { items, placesSince: 3001 });
  expect([gives("select distinct visit from slot"), gives("select visit from place"), gives("select last from visit where id = 3")]).toEqual([[[9]], [[9]], [[1]]]);
  // Visit 12 was dated too early by a clock that was behind: it waits, and with it all that is dated on that day
  old.exec("update visits set seen = 86400 * 9 where id = 9; update visits set seen = 86400 * 5 + 7 where id in (3, 12); insert into places values (12, 1, '[]'), (4, 1, '[]')");
  db.whole(() => { for (const name of tables) db.change(`delete from ${name}`); });
  comeOver(old, db, { items, placesSince: 86_400 * 9 });
  old.close();
  expect(gives("select visit from place order by visit")).toEqual([[3], [9], [12]]);
});

test("an early evening with a clock a year ahead makes no old visit bring its places", () => {
  // 200 days with a visit each, of which the sixth is dated a year later
  const day = (id: number): number => (id === 6 ? 371 : id), ids = Array.from({ length: 200 }, (_, at) => at + 1);
  const old = oldStore({ schema: SCHEMA, rows: { visits: ids.map((id) => [id, id, "Hero A", "World A", 1, "m", "t", day(id) * 86_400, day(id) * 86_400 + 60, 1, 0, 1]), places: ids.map((id) => [id, id, 1, "[]"]) } });
  const now = 200 * 86_400 + 100, limit = 161;
  db.whole(() => { for (const name of tables) db.change(`delete from ${name}`); });
  comeOver(old, db, { items, placesSince: limit * 86_400, now });
  old.close();
  // Those of the 40 whole days, and the one with the wrong date, which stays
  const whole = [6, ...ids.filter((id) => id >= limit)];
  expect(gives("select visit from place order by visit").flat()).toEqual(whole);
  expect(daysBefore(db, limit, now)).toEqual(ids.filter((id) => id < limit && id !== 6));
});

test("a store that comes over in two parts is the same as in one, and what came before is not taken for new", () => {
  const all = back(oldRows()), old = oldStore(oldRows());
  db.whole(() => { for (const name of tables) db.change(`delete from ${name}`); });
  comeOver(old, db, { items, seen: [0, 1020] });
  expect(gives("select id from visit")).toEqual([[3]]);
  comeOver(old, db, { items, seen: [1020, 9999] });
  old.close();
  const found = Object.fromEntries(Object.entries(OLD_ROWS).map(([table, question]) => [table, gives(question)]));
  expect(found).toEqual(all);
  expect(gives("select count(*) as many, count(distinct name) as names from seller")).toEqual([[3, 3]]);
});

const bookOf = (name: string): ReturnType<typeof bookFrom> => bookFrom(readFileSync(new URL(`../../rust/books/${name}.jsonl.gz`, import.meta.url)));
type Changes = Record<string, { gone?: unknown[][]; new?: unknown[][] }>;

/** Each database of a book: as it is laid, and as it is when the run ends. */
function storesOf(name: string): { of: string; laid: Laid }[] {
  const found: { of: string; laid: Laid }[] = [];
  let now: { of: string; laid: Laid } | undefined;
  const begins = (of: string, its: Fields): void => {
    const { schema, rows = {} } = its as unknown as { schema: (string | [string, string, string])[]; rows?: Laid["rows"] };
    const laid = { schema: schema.map((one) => (typeof one === "string" ? one : one[2])), rows };
    found.push({ of, laid });
    now = { of: `${of}, at its end`, laid: { schema: SCHEMA, rows: { ...rows } } }; // Rust gives an older file what it lacks
  };
  const ends = (): void => { if (now) found.push(now); now = undefined; };
  for (const { line } of (name === "market-store" ? storeNow() : bookOf(name)).lines) {
    if (line.opening !== undefined) {
      ends();
      const { tables: rows, schema } = line.answer as Fields;
      if (schema) begins(`opening: ${String(line.opening)}`, { schema, rows });
      now = undefined;
      continue;
    }
    if (typeof line.function === "string") continue;
    if (name === "market-store" ? line.run !== undefined : "web" in line) {
      ends();
      const its = name === "market-store" ? line.database : (line.laid as Fields | undefined)?.["scans.sqlite3"] && ((line.laid as Record<string, Fields>)["scans.sqlite3"]!.database);
      if (its) begins(String(line.run), its as Fields);
      else now = { of: `${String(line.run)}, at its end`, laid: { schema: SCHEMA, rows: {} } };
    }
    const changes = (name === "market-store" ? line.rows : line.database) as Changes | undefined;
    for (const [table, { gone = [], new: added = [] }] of Object.entries(changes ?? {})) {
      const left = new Set(gone.map(([number]) => number));
      now!.laid.rows[table] = [...(now!.laid.rows[table] ?? []).filter(([number]) => !left.has(number)), ...added];
    }
  }
  ends();
  return found;
}

/**
 * The runs of `market-store` that have a visit with a number which the kit refuses, in an answer and as a value: a whole one above 2 to the power of 53, or one without an end. No reader gives such a price. A player's store with one
 * is step 8's. Here these visits are left out, and the others have to come back.
 */
const ODD: Record<string, number[]> = {
  "hovered by chance 2457": [4, 6, 7, 10, 11, 13, 14, 17, 18, 20, 21],
  "hovered by chance 4013": [3],
  "hovered by chance 4033": [1, 5, 6],
  "hovered by chance 4061": [1, 4, 5, 6, 9, 10, 11],
  "hovered by chance 4069": [1, 2, 3, 4, 6, 7, 11, 12, 17, 18, 19, 22],
  "hovered by chance 4173": [1, 2, 3, 5, 7],
  "hovered by chance 4249": [1, 2, 3, 4, 5, 7],
  "test_market_page.py::test_a_wrong_field_in_the_store_refuses_no_drawing[update listings set price = 1e400] (1)": [1, 2, 3, 4, 5],
  "test_market_page.py::test_a_wrong_field_in_the_store_refuses_no_drawing[update listings set price = 9007199254740993] (1)": [1, 2, 3, 4, 5],
  "test_market_page.py::test_a_wrong_field_in_the_store_refuses_no_drawing[update visits set seen = 1e300] (1)": [1, 2, 3, 4, 5],
  "test_market_page.py::test_one_wrong_field_shows_as_a_dash_and_costs_nothing_else[update listings set count = 9e300-0] (1)": [1, 2, 3, 4],
};
const isOdd = (value: unknown): boolean => typeof value === "bigint" || (typeof value === "number" && (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value))));

/** The store without the visits that have such a number, and their numbers. */
function withoutOdd({ schema, rows }: Laid): { laid: Laid; odd: number[] } {
  const odd = new Set(Object.values(rows).flatMap((its) => its.filter((row) => row.some(isOdd)).map(([, visit]) => visit as number)));
  return { laid: { schema, rows: Object.fromEntries(Object.entries(rows).map(([table, its]) => [table, its.filter(([, visit]) => !odd.has(visit as number))])) }, odd: [...odd].sort((one, other) => one - other) };
}

/**
 * The stacks of throwing stars in two books whose stored old price is another than the one that Rust works out at each question (`stackWas`): how many in each run.
 * Who plays this book with the new tables meets them again, as rows with the other value.
 */
const STARS: Record<string, Record<string, number>> = {
  "market-store": {
    "hovered by chance 4013": 2, "hovered by chance 4013, at its end": 2, "hovered by chance 4142": 19, "hovered by chance 4142, at its end": 19, "hovered by chance 4173": 2, "hovered by chance 4173, at its end": 2,
    "test_market_star_stacks.py::test_what_was_recorded_by_the_star_counts_by_the_stack (1), at its end": 2,
    "test_market_worlds.py::test_the_old_price_of_throwing_stars_is_that_of_the_shop_s_visit_before_whatever_its_world_was (1), at its end": 1,
  },
  "market-played": {
    "before: hovered by chance 10007": 1, "before: hovered by chance 10007, at its end": 1, "before: hovered by chance 10010": 1, "before: hovered by chance 10010, at its end": 1,
    "before: hovered by chance 21067": 18, "before: hovered by chance 21067, at its end": 18,
  },
};

/** How many stores each book has, and how many rows they have of each table. */
const MANY: Record<string, { stores: number; rows: Record<string, number> }> = {
  "market-store": { stores: 239, rows: { visits: 1644, listings: 17_114, sales: 573, checks: 4129, slots: 6718, stocked: 6, counted: 35, places: 1162, unnamed: 0, unnamed_rows: 0 } },
  "market-played": { stores: 354, rows: { visits: 2444, listings: 16_809, sales: 2951, checks: 1354, slots: 6256, stocked: 32, counted: 163, places: 1796, unnamed: 71, unnamed_rows: 198 } },
  "market-refused": { stores: 72, rows: { visits: 101, listings: 539, sales: 24, checks: 6, slots: 625, stocked: 2, counted: 0, places: 101, unnamed: 19, unnamed_rows: 48 } },
};

test.each(Object.keys(MANY))("every database of the book %s comes back row by row, as it is laid and as it is when the run ends", (name) => {
  const wrong: unknown[] = [], stores = storesOf(name), rows: Record<string, number> = {}, left: Record<string, number[]> = {}, stars: Record<string, number> = {};
  for (const { of, laid: all } of stores) {
    const { laid, odd } = withoutOdd(all), [found, its] = [back(laid), wanted(laid.rows)];
    if (odd.length > 0) left[of.replace(/, at its end$/, "")] = odd; // what is laid stays to the end
    for (const [at, row] of its.listings!.entries()) {
      const [stored, kept] = [row.at(-1) as number | null, found.listings![at]?.at(-1) as number | null], number = row[2] as number;
      if (stored === kept || !(number >= 2_070_000 && number <= 2_079_999)) continue;
      stars[of] = (stars[of] ?? 0) + 1;
      row[row.length - 1] = kept;
    }
    for (const table of Object.keys(OLD_ROWS)) {
      rows[table] = (rows[table] ?? 0) + its[table]!.length;
      const at = its[table]!.findIndex((row, place) => JSON.stringify(row) !== JSON.stringify(found[table]![place]));
      if (at >= 0 || found[table]!.length !== its[table]!.length) wrong.push({ of, table, book: its[table]![at], now: found[table]![at] });
    }
  }
  expect(wrong).toEqual([]);
  expect(left).toEqual(name === "market-store" ? ODD : {});
  expect(stars).toEqual(STARS[name] ?? {});
  expect({ stores: stores.length, rows }).toEqual(MANY[name]);
}, 120_000);

test.each(Object.keys(MANY))("every store of the book %s can be summed up, whatever stands in it", (name) => {
  let days = 0;
  for (const { of, laid: all } of storesOf(name)) {
    back(withoutOdd(all).laid);
    const now = 86_400 * 1e8, its = daysBefore(db, 1e8, now); // one visit is dated in the year 33,658
    for (const day of its) expect(() => sumUp(db, day, now), `${of}, day ${day}`).not.toThrow();
    days += its.length;
    expect(gives("select (select count(*) from visit) + (select count(*) from offer) + (select count(*) from seller) + (select count(*) from unnamed_offer) as rows"), of).toEqual([[0]]);
  }
  expect(days).toBeGreaterThan(60);
}, 120_000);

describe("a book is played with the new tables", () => {
  const laidOnce = (): Laid => { const laid = oldRows(); return { ...laid, rows: withStars(laid.rows, null) }; };
  const REFUSES = "create trigger refuses before insert on visits when new.seller = 'Hero B' begin select raise(abort, 'no visits of this seller'); end";
  const hello = { type: "hello", protocol: 1, leafpeek: "0.5.0", data_folder: "", settings: {} };
  /** The book of one run: it lays this store, and after a message these rows are new. */
  const playing = async (laid: Laid, added: Record<string, unknown[][]>, does: (db: Database) => void): ReturnType<typeof playBookInTurn> => {
    const lines = [{ book: "made up", format: 1 }, { run: "one", laid: { "scans.sqlite3": { database: laid } }, given: hello, answer: null },
      { run: "one", given: { type: "goodbye" }, answer: null, database: Object.fromEntries(Object.entries(added).map(([table, rows]) => [table, { gone: [], new: rows }])) }];
    return playBookInTurn(async ({ database, end }) => { const its = await database.open("market.sqlite3"); end(() => does(its)); }, lines.map((line) => JSON.stringify(line)).join("\n"),
      { manifest: "name: a_database\ntitle: A database\nversion: 1.0.0\nkit: 1\nreads: []\ndatabase: true\n", database: { file: "market.sqlite3", made: madeWith(items), asks: OLD_ROWS } });
  };

  test("what a visit brings is compared with the book's old rows, in their order", async () => {
    const offers = (prices: number[]) => (db: Database): void => db.whole(() => {
      db.run("insert into visit select 20, id, 1, 5, 'Market 1', 'Ores', 5000, 5001, 1, 0, 2, 0, 0, 1 from seller where name = 'Hero A'");
      prices.forEach((price, at) => db.change("insert into offer select id, 20, ?, ?, 10, 3, 0, 1, null from item where name = 'Silver Ore' and number = 4010003", [at + 1, price]));
    });
    const row = (number: number, price: number): unknown[] => [number, 20, "Silver Ore", 4010003, "Etc", price, 10, 3, 0, 1, null];
    const added = { visits: [[20, 20, "Hero A", "World A", 5, "Market 1", "Ores", 5000, 5001, 1, 0, 2]], listings: [row(30, 900), row(31, 800)] };
    expect(await playing(laidOnce(), added, offers([900, 800]))).toMatchObject({ runs: 1, different: [] });
    expect((await playing(laidOnce(), added, offers([800, 900]))).different).toMatchObject([{ why: expect.stringContaining("database/listings/") }]);
  });

  test("the trigger of `market-refused` refuses the same seller's visits, and another trigger is an error", async () => {
    const laid = { ...laidOnce(), schema: [...SCHEMA, REFUSES] }, refused: string[] = [];
    const visitOf = (name: string) => (db: Database): void => { try { db.change("insert into visit select 20, id, null, null, null, null, 5000, 5001, 1, null, null, 0, 0, 1 from seller where name = ?", [name]); } catch (error) { refused.push((error as Error).message); } };
    expect((await playing(laid, {}, visitOf("Hero B"))).different).toEqual([]);
    expect(refused).toEqual([expect.stringContaining("no visits of this seller")]);
    expect((await playing(laid, { visits: [[20, 20, "Hero A", null, null, null, null, 5000, 5001, 1, null, null]] }, visitOf("Hero A"))).different).toEqual([]);
    await expect(madeWith(items)({ ...laid, schema: [...SCHEMA, REFUSES.replace("before", "after")] })).rejects.toThrow("no new form is known of this trigger");
  });
});
