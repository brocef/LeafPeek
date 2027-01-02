// Writes what was seen: a shop's visit with its rows, a look at a shop whose seller did not read, the note that a shop is being stocked, and a channel that was learned later. Each is done whole or not at all. After
// rust/market/src/store/writing.rs and store/unnamed.rs, without what two programs on one file needed.
//
// What outlives the visits (`item.first`, `item.seen`, `world.last`, `own_price`, `total`) is not written here, but when a day is summed up (tables.ts).
import type { Database, DatabaseValue, ItemsTable } from "@leafpeek/plugin-kit";
import type { Check } from "../checks.js";
import { Counts } from "../counts.js";
import type { OneLook } from "../looks.js";
import { type Row, type Sale, eachOf } from "../rows.js";
import type { Sight } from "../slot-sales.js";
import { SpotPrices } from "../spot-price.js";
import { isWholeStack } from "../stacks.js";
import type { Visit } from "../visit.js";
import { type Shop, compare, soldSince } from "../visits.js";
import { type Since, type StoredShop, type StoredSince, SAME_OPENING, belowOf, comparedWith, lastFinished, recordOf, salesOf, shopOf, sinceOpening, soldSinceOpening, stackWas } from "./before.js";

/** A database that is open: what `Records` hands in. */
export type Writing = Pick<Database, "ask" | "change" | "whole">;
export type Items = Pick<ItemsTable, "allNamed" | "npcPrice">;

/** So many rows go into one statement at most, for which the kit has a limit. */
const ROWS = 250;

function into(db: Writing, table: string, rows: readonly (readonly DatabaseValue[])[]): void {
  for (let from = 0; from < rows.length; from += ROWS) {
    const some = rows.slice(from, from + ROWS), one = `(${some[0]!.map(() => "?").join(", ")})`;
    db.change(`insert into ${table} values ${some.map(() => one).join(", ")}`, some.flat());
  }
}

/** The number of a row that stands in its table once, and is written when it is not there. */
function once(db: Writing, find: readonly [sql: string, values: readonly DatabaseValue[]], make: () => readonly [sql: string, values: readonly DatabaseValue[]]): number {
  const [its] = db.ask<{ id: number }>(...find);
  return its?.id ?? db.change(...make()).last!;
}

const named = (db: Writing, table: "world" | "seller", name: string): number => once(db, [`select id from ${table} where name = ?`, [name]], () => [`insert into ${table}(name) values (?)`, [name]]);
const worldOf = (db: Writing, name: string | null): number | null => (name === null ? null : named(db, "world", name));

/** The numbers of the items of one visit or look. */
class ItemNumbers {
  readonly #db: Writing;
  readonly #items: Items;
  constructor(db: Writing, items: Items) { [this.#db, this.#items] = [db, items]; }

  /** One item is its name, number and category: a name can have several. */
  of({ name, id, category }: Pick<Row, "name" | "id"> & { readonly category: string | null }): number {
    return once(this.#db, ["select id from item where name = ?1 and ifnull(number, -1) = ifnull(?2, -1) and ifnull(category, '-') = ifnull(?3, '-')", [name, id, category]],
      () => ["insert into item(name, number, category, spot) values (?, ?, ?, ?)", [name, id, category, SpotPrices.of(name, this.#items).from]]);
  }

  /** The same for a check or a slot, of which the store never had the category: the first item with that name and number. One that is in no row yet is added without a category, and the row's own item comes beside it. */
  like({ name, id }: Pick<Row, "name" | "id">): number {
    const [its] = this.#db.ask<{ id: number }>("select id from item where name = ?1 and ifnull(number, -1) = ifnull(?2, -1) order by id limit 1", [name, id]);
    return its?.id ?? this.of({ name, id, category: null });
  }
}

/** A list as a text in the form of the version in Rust, and of Python before it, with a blank after each comma. Old stores have such texts, and the same text is to stand in the tables once. */
const listed = (list: readonly unknown[]): string => `[${list.map((one) => (Array.isArray(one) ? listed(one) : JSON.stringify(one))).join(", ")}]`;

const shownIn = ({ places }: Sight): string => listed([...places].map(([number, place]) => (place ? [number, place.kind.name, place.kind.price, place.kind.bundle, place.count, Number(place.sold), Number(place.whole)] : [number])));

/** The number of what was read of a piece, and with it that of its numbers alone, by which pieces are summed up. */
function statsOf(db: Writing, { stats }: Check): number {
  const text = listed(stats);
  return once(db, ["select id from stats where text = ?", [text]], () => {
    const numbers = JSON.stringify(stats.map(([name, total]): [string, number] => [name, total]).sort(([one], [other]) => (one < other ? -1 : Number(one > other))));
    return ["insert into stats(text, totals) values (?, ?)", [text, once(db, ["select id from totals where text = ?", [numbers]], () => ["insert into totals(text) values (?)", [numbers]])]];
  });
}

/** The shop is stocked no more: that of the same seller, where both have the same world or one of them has none. */
const opensNow = (db: Writing, { seller, server }: Shop): void => { db.change("delete from stocked where seller = ?1 and (world is ?2 or world is null or ?2 is null)", [seller, server]); };

/** What all records since an opening have together, but for this visit's. */
interface Evening {
  /** All that any of them knows to be sold since. */
  readonly known: Counts;
  /** What they have as sales. null: nobody knows, since one of them is damaged in both. */
  readonly stored: Counts | null;
}

/**
 * Records of the same opening, where both visits have the same world or one of them has none. Also one that began with it and keeps nothing of it, as an old store can have, and one that began later and has a damaged time of its opening.
 *
 * Whatever a record knows to be sold, one of the evening has stored. So where stored sales are damaged, at least those that are known count as stored.
 */
function eveningOf(db: Writing, { seller }: StoredShop, { number, server }: Visit, opened: number): Evening {
  const its = db.ask<{ id: number }>(
    `select v.id from visit v left join counted c on c.visit = v.id
     where v.seller = ?1 and (?2 is null or v.world is null or v.world = (select id from world where name = ?2)) and v.id is not ?3
       and (abs(c.opened - ?4) <= ${SAME_OPENING} or (v.own = 1 and abs(v.started - ?4) <= ${SAME_OPENING}) or (c.visit is not null and v.started >= ?4 - ${SAME_OPENING} and not (typeof(c.opened) = 'real' and abs(c.opened) <= 9007199254740991))) order by v.id`,
    [seller, server, number, opened]);
  let known = new Counts(), stored = new Counts(), isAll = true, isSure = true;
  for (const { id } of its) {
    const sold = soldSinceOpening(db, id), sales = salesOf(db, id);
    known = known.most(sold ?? sales.sold);
    stored = stored.and(sales.sold);
    isAll &&= sales.isAll;
    isSure &&= sales.isAll || sold !== null;
  }
  return { known, stored: !isSure ? null : isAll ? stored : stored.most(known) };
}

interface Found {
  readonly sales: readonly Sale[];
  /** What the record keeps of the time since the shop's opening; null where nobody saw it. */
  readonly since: Since | null;
}

/**
 * The sales of a part of the own shop's evening that is not its first. Each part keeps all that sold since the opening, and no sale is stored that the evening's other parts have already.
 *
 * With one program that is just what sold since the part before. In an old store two can have recorded one evening, and each left out what the other one had.
 */
function laterInEvening(db: Writing, shop: StoredShop, visit: Visit, { number, since: { opened, sold: before } }: { readonly number: number; readonly since: StoredSince }, sales: readonly Sale[]): Found {
  // Which evening it was nobody knows, nor what is stored of it already. So this part counts nothing, and the next one is held against it alone
  if (opened === null) return { sales: [], since: null };
  const { known, stored } = eveningOf(db, shop, visit, opened);
  // Where the part before is damaged, it knew at least what it has stored itself. That can be too few, and then a sale is left out, but none is stored twice
  const sold = (before ?? salesOf(db, number).sold).and(Counts.sold(sales));
  const left = stored ? known.most(sold).less(stored).left().sorted() : [];
  return {
    // From here on all that is stored counts as known again, so that only this one part can lack a sale
    since: { opened, sold: before && stored ? sold : sold.most(known).most(stored ?? new Counts()) },
    sales: left.flatMap(([{ name, each }, items]) => { const its = sales.find((sale) => sale.name === name && sale.each === each); return its ? [{ ...its, items }] : []; }),
  };
}

/** Whether the visit's number is its own still. After the kit's "over" the store can lack a visit that was written before, and its number can be another one's. */
const isStill = (db: Writing, table: "visit" | "unnamed", number: number | null, started: number, its: readonly [sql: string, value: string]): boolean =>
  number !== null && db.ask(`select 1 as one from ${table} where id = ? and started = ? and ${its[0]}`, [number, started, its[1]]).length > 0;

const OF_SELLER = (seller: string): readonly [sql: string, value: string] => ["seller = (select id from seller where name = ?)", seller];

/** Whether the visit has a record. */
export const isStored = (db: Writing, { number, started, seller }: Visit): boolean => isStill(db, "visit", number, started, OF_SELLER(seller));

/** Does it whole, and lets what is written have its number only then. */
function numbered(db: Writing, its: { number: number | null }, does: () => number): void {
  const before = its.number;
  try {
    db.whole(() => { its.number = does(); });
  } catch (error) {
    its.number = before; // nothing of it is there, and the next shop gets the number that it had for a moment
    throw error;
  }
}

const ROWS_OF_VISIT = ["offer", "sale", "looked", "slot", "place", "counted"];

/** What stands under the number of a visit or look goes. Under a new number that is what a damaged row says: it belongs to nothing, and would keep this one and every later one from being written. */
function clear(db: Writing, tables: readonly string[], column: "visit" | "unnamed", number: number): void {
  for (const table of tables) db.change(`delete from ${table} where ${column} = ?`, [number]);
}

/**
 * A visit is given up. What is stored of it counts as ended, so that the shop's next visit is compared with that and not with an older one.
 *
 * @returns whether it is the own shop's opening and has no record. The next part must not be compared with the shop before then. The shop is noted as being stocked again, so that this holds after a new start too
 */
export function leaveVisit(db: Writing, visit: Visit): boolean {
  const hasRecord = isStored(db, visit), isOpening = visit.opened || visit.missed;
  if (hasRecord) db.change("update visit set finished = 1 where id = ?", [visit.number]);
  else if (isOpening) writeStocked(db, visit);
  return !hasRecord && isOpening;
}

/**
 * Writes a visit with all its rows, in the place of what was written of it before.
 *
 * The first part since the own shop's opening is not compared with the shop before, which was another one, and has the sales that were seen in it. It counts as ended from the start: the next visit is compared with it, whatever
 * becomes of this one.
 */
export function writeVisit(db: Writing, items: Items, visit: Visit, ended: boolean): void {
  numbered(db, visit, () => {
    if (!isStored(db, visit)) visit.number = null;
    // First all questions, while its old rows are still there: they ask nothing of this visit
    const shop = shopOf(db, visit), found = shop && comparedWith(db, shop, visit.number), record = found === null ? null : recordOf(db, found);
    const { was } = compare(visit.compared && record ? record.rows : null, visit.rows, visit.unsure), before = shop && lastFinished(db, shop, belowOf(visit.number));
    const wasOf = (row: Row): number | null => { const its = was.get({ name: row.name, each: eachOf(row) }) ?? null; return its !== null && isWholeStack(row.id) ? stackWas(db, before, row.name, visit.rows.keys()) : its; };
    const offers = visit.rows.entries().map(([row, times]) => ({ row, times, was: wasOf(row) }));
    const { sales, since } = soldIn(db, shop, visit, found, record);

    // Then what was written of it goes, so that its rows have that room again
    if (visit.number !== null) clear(db, ROWS_OF_VISIT, "visit", visit.number);
    if (visit.opened || visit.missed) opensNow(db, visit);

    const { checks } = visit, slots = checks.slots(), sight = visit.sight(), seller = named(db, "seller", visit.seller), world = worldOf(db, visit.server);
    const fields = {
      seller, world, channel: visit.channel, map: visit.map, title: visit.title, started: visit.started, seen: visit.seen, finished: ended || visit.opened, own: visit.own(), pages: checks.pages,
      last: Math.max(0, ...slots.map(({ number }) => number)), reads: slots.filter(({ row }) => row !== null).length, certain: slots.every(({ certain }) => certain),
    };
    const names = Object.keys(fields), values: DatabaseValue[] = Object.values(fields);
    let { number } = visit;
    if (number === null) number = db.change(`insert into visit(${names.join(", ")}) values (${names.map(() => "?").join(", ")})`, values).last!;
    if (visit.number === null) clear(db, ROWS_OF_VISIT, "visit", number);
    else db.change(`update visit set ${names.map((name) => `${name} = ?`).join(", ")} where id = ?`, [...values, number]);
    if (world !== null) db.change("insert or ignore into seller_world values (?, ?)", [seller, world]);

    const its = new ItemNumbers(db, items), id = number;
    into(db, "offer", offers.map(({ row, times, was: old }, at) => [its.of(row), id, at + 1, row.price, row.perBundle, row.count, row.sold, times, old]));
    into(db, "sale", sales.map((sale, at) => [its.of(sale), sale.time ?? visit.started, id, at + 1, sale.each, sale.items]));
    into(db, "looked", checks.all().map((check, at) => [its.like(check), id, at + 1, check.price, check.perBundle, statsOf(db, check), check.slots, check.improved, check.gender, check.typeShown, check.read, check.ended, check.sold, checks.slot(check)]));
    into(db, "slot", slots.map(({ number: at, certain, row, when, check }) => [id, at, row && its.like(row), certain, row && row.price, row && row.perBundle, row && row.count, row && row.sold, when, check && check.read]));
    into(db, "place", [[id, sight.pages, shownIn(sight)]]);
    if (since) db.change("insert into counted values (?, ?, ?)", [id, since.opened, since.sold.written()]);
    return id;
  });
}

/** What sold in a visit. `found`: the number of the one that it is compared with, and `record` what that one saw. */
function soldIn(db: Writing, shop: StoredShop | null, visit: Visit, found: number | null, record: ReturnType<typeof recordOf> | null): Found {
  if (visit.opened) {
    const sales = visit.seenSold();
    return { sales, since: { opened: visit.started, sold: new Counts().and(Counts.sold(sales)) } };
  }
  // What sold since the opening is not known. So this part begins the evening
  if (visit.missed) return { sales: [], since: { opened: visit.started, sold: new Counts() } };
  const sales = soldSince(record, visit), last = found === null ? null : sinceOpening(db, found);
  return shop && found !== null && last ? laterInEvening(db, shop, visit, { number: found, since: last }, sales) : { sales, since: null };
}

/** Keeps that a shop is being stocked, until the first part since its opening is written. */
export function writeStocked(db: Writing, shop: Shop): void {
  db.whole(() => {
    opensNow(db, shop);
    db.change("insert into stocked values (?, ?)", [shop.seller, shop.server]);
  });
}

/** Writes the channel of a visit that was stored without one. */
export function writeChannel(db: Writing, visit: Visit): void {
  if (isStored(db, visit)) db.change("update visit set channel = ? where id = ? and channel is null", [visit.channel, visit.number]);
}

/** Writes a look with its rows, in the place of what was written of it before. */
export function writeLook(db: Writing, items: Items, look: OneLook): void {
  numbered(db, look, () => {
    if (!isStill(db, "unnamed", look.number, look.started, ["title = ?", look.title])) look.number = null;
    if (look.number !== null) clear(db, ["unnamed_offer"], "unnamed", look.number);
    const values = [worldOf(db, look.server), look.channel, look.map, look.title, look.started, look.seen];
    let { number } = look;
    if (number === null) number = db.change("insert into unnamed(world, channel, map, title, started, seen) values (?, ?, ?, ?, ?, ?)", values).last!;
    else db.change("update unnamed set world = ?, channel = ?, map = ?, title = ?, started = ?, seen = ? where id = ?", [...values, number]);
    if (look.number === null) clear(db, ["unnamed_offer"], "unnamed", number);
    const its = new ItemNumbers(db, items), id = number;
    into(db, "unnamed_offer", look.rows.entries().map(([row, times], at) => [its.of(row), id, at + 1, row.price, row.perBundle, row.count, row.sold, times]));
    return id;
  });
}
