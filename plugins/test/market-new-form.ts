// An old store of the Market Analyzer, as the version in Rust writes it, in the form of the new tables. This is a tool for tests, and no player's store goes through it: what changes that one is held to this (plan, step 8).
//
// Node's own SQLite reads the old file. Only the kit's touches the new one, since it alone refuses what a plugin may not ask.
import { DatabaseSync, type SQLInputValue, type SQLOutputValue } from "node:sqlite";
import type { Database, DatabaseValue, ItemsTable } from "@leafpeek/plugin-kit";
import { SpotPrices } from "../market_analyzer/spot-price.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { opened } from "./market-database.js";

type Table = "visits" | "listings" | "sales" | "checks" | "slots" | "stocked" | "counted" | "places" | "unnamed" | "unnamed_rows";

/** The old tables with their columns. An older file can lack a table, and the columns `own`, `pages` and `checks.slot`: all that it lacks is null, as Rust takes it when it opens the file. */
const COLUMNS: Readonly<Record<Table, string>> = {
  visits: "id, seller, server, channel, map, title, started, seen, finished, own, pages",
  listings: "visit, name, item_id, category, price, per_bundle, count, sold, rows, was",
  sales: "visit, name, item_id, category, each, items, time",
  checks: "visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot",
  slots: "visit, slot, certain, name, item_id, price, per_bundle, count, sold, seen, read",
  stocked: "seller, server",
  counted: "visit, opened, sold",
  places: "visit, pages, shown",
  unnamed: "id, server, channel, map, title, started, seen",
  unnamed_rows: "unnamed, name, item_id, category, price, per_bundle, count, sold, rows",
};
type Value = Exclude<SQLOutputValue, bigint | Uint8Array>;
type Row = Value[];

/** So many visits come over in one transaction, and so many rows go into one statement. */
const [VISITS, ROWS] = [100, 250];

/** The rows of an old table, in their order, with all columns. `which` says which of them. */
function readerOf(old: DatabaseSync): (table: Table, which: string, ...given: SQLInputValue[]) => Row[] {
  const has = (table: string): Set<string> => new Set(old.prepare(`select name from pragma_table_info('${table}')`).all().map(({ name }) => String(name)));
  const columns = new Map(Object.entries(COLUMNS).map(([table, all]) => { const there = has(table); return [table, there.size === 0 ? null : all.split(", ").map((name) => (there.has(name) ? name : `null as ${name}`)).join(", ")]; }));
  return (table, which, ...given) => {
    const its = columns.get(table);
    return its ? old.prepare(`select ${its} from ${table} ${which}`).all(...given).map((row) => Object.values(row) as Row) : [];
  };
}

const isStack = (number: Value): boolean => typeof number === "number" && number >= 2_070_000 && number <= 2_079_999;

/**
 * The old price of a stack of throwing stars, as Rust works it out at each question (`stack_was` in `store/reading.rs`): the lowest of the same seller's last finished visit before, unless this visit has one of its prices still. What an older
 * LeafPeek stored can be the price of a single star. The new store keeps it once and for all, since the visit before can be summed up by the time somebody asks.
 */
function stackWas(old: DatabaseSync): (visit: Value, name: Value) => number | null {
  const shop = old.prepare("select seller, server from visits where id = ?"), worlds = old.prepare("select distinct server from visits where seller = ? and server is not null");
  const before = old.prepare("select max(id) as id from visits where seller = ?1 and finished = 1 and id < ?2 and (server is ?3 or (?4 and server is null))"), prices = old.prepare("select price from listings where visit = ? and name = ?");
  const found = new Map<string, number | null>();
  const of = (visit: Value, name: Value): number[] => prices.all(visit, name).map(({ price }) => Number(price));
  return (visit, name) => {
    const key = JSON.stringify([visit, name]);
    if (!found.has(key)) {
      const { seller, server } = shop.get(visit) as { seller: string; server: string | null }, known = worlds.all(seller).map((one) => one.server as string);
      // A visit without a world is of the only one in which the seller was seen, and goes with that one's; where there are several, only with others that have none
      const world = server ?? (known.length === 1 ? known[0]! : null), { id } = before.get(seller, visit, world, Number(world !== null && known.length === 1)) as { id: number | null };
      const [then, now] = [id === null ? [] : of(id, name), of(visit, name)];
      found.set(key, then.length === 0 || then.some((price) => now.includes(price)) ? null : Math.min(...then));
    }
    return found.get(key)!;
  };
}

/** Numbers for what stands in a table of its own once. */
class Once {
  readonly #numbers: Map<string, number>;
  #last: number;
  #fresh: DatabaseValue[][] = [];
  /** @param there what the table has already: each one's number, and what it is known by */
  constructor(there: Iterable<readonly [number: number, key: string]>) {
    this.#numbers = new Map([...there].map(([number, key]) => [key, number]));
    this.#last = Math.max(0, ...this.#numbers.values());
  }
  /** @param row the rest of its row, asked for when it is new */
  of(key: string, row: () => DatabaseValue[]): number {
    let number = this.#numbers.get(key);
    if (number === undefined) {
      this.#numbers.set(key, (number = this.#last += 1));
      this.#fresh.push([number, ...row()]);
    }
    return number;
  }
  /** The rows that are new since the last time. */
  take(): DatabaseValue[][] { const fresh = this.#fresh; this.#fresh = []; return fresh; }
}

function into(db: Database, table: string, rows: readonly DatabaseValue[][]): void {
  for (let from = 0; from < rows.length; from += ROWS) {
    const some = rows.slice(from, from + ROWS), one = `(${Array(some[0]!.length).fill("?").join(", ")})`;
    db.change(`insert into ${table} values ${Array(some.length).fill(one).join(", ")}`, some.flat());
  }
}

export interface Coming {
  items: Pick<ItemsTable, "allNamed" | "npcPrice">;
  /** Visits that were seen before this moment, and are summed up next, come without the places of their list. Those of a day that has to wait (`daysBefore`) bring them. */
  placesSince?: number;
  /** The moment of the change-over, in seconds since 1970. A visit dated later, by a clock that was ahead, holds up no day, as in `daysBefore`. */
  now?: number;
  /** Only visits that were seen from the first moment on, and before the second. By it a store can be filled day by day. */
  seen?: readonly [from: number, to: number];
}

/**
 * Brings an old store into a database with the new tables, which has none of these visits yet. Visits that a damaged file names without having them bring nothing.
 *
 * How far it has come is not written down (`came`), nor what outlives the visits, since nothing is summed up yet.
 */
export function comeOver(old: DatabaseSync, db: Database, { items, placesSince = -Infinity, now = Infinity, seen: [from, to] = [-Number.MAX_VALUE, Number.MAX_VALUE] }: Coming): void {
  const rows = readerOf(old), there = (sql: string): [number, string][] => db.ask<{ id: number; key: string }>(sql).map(({ id, key }) => [id, key]);
  const [worlds, sellers, stats, totals] = ["name as key from world", "name as key from seller", "text as key from stats", "text as key from totals"].map((sql) => new Once(there(`select id, ${sql}`))) as [Once, Once, Once, Once];
  const known = new Set(there("select seller as id, seller || ',' || world as key from seller_world").map(([, key]) => key)), pairs = new Map<string, number>();
  const names = new Once(db.ask<{ id: number; name: string; number: number | null; category: string | null }>("select id, name, number, category from item order by id").map(({ id, name, number, category }) => {
    const pair = JSON.stringify([name, number]);
    if (!pairs.has(pair)) pairs.set(pair, id);
    return [id, JSON.stringify([name, number, category])] as const;
  }));
  const item = (name: Value, number: Value, category: Value): number => {
    const its = names.of(JSON.stringify([name, number, category]), () => [name, number, category, null, null, SpotPrices.of(String(name), items).from]), pair = JSON.stringify([name, number]);
    if (!pairs.has(pair)) pairs.set(pair, its);
    return its;
  };
  /** The same where nobody wrote down the category: the first item with that name and number. */
  const itemOf = (name: Value, number: Value): number => pairs.get(JSON.stringify([name, number])) ?? item(name, number, null);
  const world = (name: Value): number | null => (name === null ? null : worlds.of(String(name), () => [name, null]));
  const statsOf = (text: Value): number => stats.of(String(text), () => {
    const numbers = JSON.stringify((JSON.parse(String(text)) as [string, number, number][]).map(([name, total]) => [name, total]).sort(([one], [other]) => (one < other ? -1 : Number(one > other))));
    return [text, totals.of(numbers, () => [numbers])];
  });
  /** Gives each row its place among those of its visit. */
  const placed = (its: Row[], made: (row: Row, n: number) => DatabaseValue[]): DatabaseValue[][] => {
    const counts = new Map<Value, number>();
    return its.map((row) => { const n = (counts.get(row[0]!) ?? 0) + 1; counts.set(row[0]!, n); return made(row, n); });
  };
  const was = stackWas(old), [first] = old.prepare("select min(id) as id from visits where seen >= ? and seen <= ?").all(placesSince, now);
  const waiting = new Set(first!.id === null ? [] : old.prepare("select distinct cast(seen / 86400 as integer) as day from visits where seen < ? and id > ?").all(placesSince, first!.id!).map(({ day }) => day));
  const bringsPlaces = (seen: number): boolean => seen >= placesSince || waiting.has(Math.trunc(seen / 86_400));
  const names_ = (): void => {
    for (const [table, its] of [["item", names], ["world", worlds], ["seller", sellers], ["totals", totals], ["stats", stats]] as const) into(db, table, its.take());
  };

  db.whole(() => {
    db.change("delete from stocked");
    into(db, "stocked", rows("stocked", "order by rowid"));
  });
  for (let last: Value = null; ;) {
    const visits = rows("visits", `where seen >= ? and seen < ? ${last === null ? "" : "and id > ?"} order by id limit ?`, from, to, ...(last === null ? [] : [last]), VISITS);
    if (visits.length === 0) break;
    const first = visits[0]![0]!, whole = new Set(visits.filter((row) => bringsPlaces(Number(row[7]))).map(([id]) => id));
    last = visits.at(-1)![0]!;
    const here = new Set(visits.map(([id]) => id)), its = (table: Table): Row[] => rows(table, "where visit between ? and ? order by visit, rowid", first, last).filter(([visit]) => here.has(visit!));
    const sights = new Map<Value, { last: number; reads: number; certain: number }>(), slots = its("slots");
    for (const [visit, slot, certain, name] of slots) {
      const one = sights.get(visit!) ?? { last: 0, reads: 0, certain: 1 };
      sights.set(visit!, { last: Math.max(one.last, Number(slot)), reads: one.reads + Number(name !== null), certain: Math.min(one.certain, Number(certain)) });
    }
    const visit = visits.map(([id, seller, server, ...more]): DatabaseValue[] => {
      const sight = sights.get(id!) ?? { last: 0, reads: 0, certain: 1 };
      return [id!, sellers.of(String(seller), () => [seller!]), world(server!), ...more, sight.last, sight.reads, sight.certain];
    });
    const seen = visit.filter((row) => row[2] !== null).map((row): [number, number] => [row[1] as number, row[2] as number]).filter((pair) => !known.has(pair.join()) && known.add(pair.join()));
    // The items in the order in which the old store has them: listings, sales, checks and slots
    const offer = placed(its("listings"), ([of, name, number, category, ...more], n) => [item(name!, number!, category!), of!, n, ...more.slice(0, -1), isStack(number!) && more.at(-1) !== null ? was(of!, name!) : more.at(-1)!]);
    const sale = placed(its("sales"), ([of, name, number, category, each, pieces, time], n) => [item(name!, number!, category!), time!, of!, n, each!, pieces!]);
    const looked = placed(its("checks"), ([of, name, number, price, bundle, text, ...more], n) => [itemOf(name!, number!), of!, n, price!, bundle!, statsOf(text!), ...more]);
    const slot = slots.filter(([of]) => whole.has(of!)).map(([of, at, certain, name, number, ...more]): DatabaseValue[] => [of!, at!, name === null ? null : itemOf(name!, number!), certain!, ...more]);
    db.whole(() => {
      names_();
      into(db, "visit", visit);
      into(db, "seller_world", seen);
      into(db, "offer", offer);
      into(db, "sale", sale);
      into(db, "looked", looked);
      into(db, "slot", slot);
      into(db, "place", its("places").filter(([of]) => whole.has(of!)));
      into(db, "counted", its("counted"));
    });
  }
  const unnamed = rows("unnamed", "where seen >= ? and seen < ? order by id", from, to).map(([id, server, ...more]): DatabaseValue[] => [id!, world(server!), ...more]), looks = new Set(unnamed.map(([id]) => id));
  const itsRows = looks.size === 0 ? [] : rows("unnamed_rows", "where unnamed between ? and ? order by rowid", unnamed[0]![0] as number, unnamed.at(-1)![0] as number).filter(([of]) => looks.has(of!));
  const unnamedOffer = placed(itsRows, ([of, name, number, category, ...more], n) => [item(name!, number!, category!), of!, n, ...more]);
  db.whole(() => {
    names_();
    into(db, "unnamed", unnamed);
    into(db, "unnamed_offer", unnamedOffer);
  });
}

/** What a book lays in place of a database: the statements that make it, and for each table its rows, each with its number first. */
export interface Laid { schema: string[]; rows: Record<string, unknown[][]> }

/** A number that the kit refuses, in an answer and as a value: a whole one above 2 to the power of 53, or one without an end. */
export const isOdd = (value: unknown): boolean => typeof value === "bigint" || (typeof value === "number" && (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value))));

const isTrigger = (sql: string): boolean => /^\s*create trigger\b/i.test(sql);

/** An old store in memory with what a book lays. */
export function oldStore({ schema, rows }: Laid): DatabaseSync {
  const old = new DatabaseSync(":memory:", { enableForeignKeyConstraints: false });
  for (const sql of schema.filter((one) => !isTrigger(one))) old.exec(sql);
  for (const [table, its] of Object.entries(rows)) {
    const columns = old.prepare(`select name from pragma_table_info('${table}')`).all().map(({ name }) => String(name));
    const insert = old.prepare(`insert into ${table} (rowid, ${columns.join(", ")}) values (${["?", ...columns.map(() => "?")].join(", ")})`);
    for (const row of its) insert.run(...(row as SQLInputValue[]));
  }
  return old;
}

/** The one trigger that a book has: the visits of a seller are refused (`market-refused`). */
function triggerOf(sql: string): string {
  const [, name, seller, why] = /^\s*create trigger (\w+) before insert on visits when new\.seller = ('[^']*') begin select raise\(abort, ('[^']*')\); end\s*$/i.exec(sql) ?? [];
  if (!name) throw new Error(`no new form is known of this trigger: ${sql}`);
  return `create trigger ${name} before insert on visit when (select name from seller where id = new.seller) = ${seller} begin select raise(abort, ${why}); end`;
}

/** Makes the bytes of a new store out of what a book lays: `made` of `playBookInTurn`. */
export const madeWith = (items: Coming["items"], room?: number) => async (laid: Laid): Promise<Uint8Array> => {
  const old = oldStore(laid), { db, bytes } = await opened({ room });
  try {
    makeTables(db);
    comeOver(old, db, { items });
    for (const sql of laid.schema.filter(isTrigger)) db.run(triggerOf(sql));
    return await bytes();
  } finally {
    old.close();
    await db.close();
  }
};
