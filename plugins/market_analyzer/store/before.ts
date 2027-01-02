// What the store has of a shop's visits before one that is to be written: the one that it is compared with, by which sales are found, and the old price of a stack. After rust/market/src/store/earlier.rs, without what two programs
// on one file needed.
//
// Visits go by their numbers, the order in which they were written, and never by their dates: the computer's clock can have been set back. One dated later than now would otherwise be compared with every visit until that date, and a
// sale since counted each time.
import type { Database, DatabaseValue } from "@leafpeek/plugin-kit";
import { Counts } from "../counts.js";
import { bySlot } from "../later.js";
import type { Row } from "../rows.js";
import { type Place, type Sight, canBeRows, canBeSlot, storedPages } from "../slot-sales.js";
import { isWholeStack, pricedAs } from "../stacks.js";
import { countedRows } from "../visit.js";
import type { Shop, VisitRecord } from "../visits.js";
import { countsFor } from "../worlds.js";
import { problemOf } from "./problem.js";

export type Asked = Pick<Database, "ask">;

// What a column of a stored record has to hold
export const isText = (value: unknown): value is string => typeof value === "string";
export const isNumber = (value: unknown): value is number => Number.isFinite(value) && Math.abs(value as number) <= Number.MAX_SAFE_INTEGER; // a larger one could not be asked for again
export const isWhole = (value: unknown): value is number => Number.isSafeInteger(value);
export const orNull = <Value>(is: (value: unknown) => value is Value) => (value: unknown): value is Value | null => value === null || is(value);

/** So many more questions are asked at most to find the rows that cannot be read: some 50 of them in a list of 1,000, and all of those of one visit. What is not found by then is left out too. */
const MOST_TO_ASK = 1000;

/**
 * The rows that a question gives of stored records, and whether those are all. One that holds something else than it should is left out.
 *
 * A file can be sound and hold a value that nobody wrote: a number beyond 2 to the power of 53, a text that is no UTF-8, bytes. The kit refuses the whole answer for one of them, and without this one damaged record would stop every later
 * visit to its shop. So whatever is read of stored records is asked for here, and who asks says what a row that is missing means. What belongs to a day's sums is in days.ts.
 *
 * @param shape what each column has to be
 * @param sql without a `limit`
 */
export function readable<Row extends object>(db: Asked, shape: { readonly [Name in keyof Row]: (value: unknown) => value is Row[Name] }, sql: string, values: readonly DatabaseValue[] = []): { readonly rows: readonly Row[]; readonly isAll: boolean } {
  const names = Object.keys(shape) as (keyof Row)[], isSound = (row: Row): boolean => names.every((name) => shape[name](row[name]));
  let all: readonly Row[], isAll = true;
  try {
    all = db.ask<Row>(sql, values);
  } catch (error) {
    if (problemOf(error) !== "refused") throw error;
    // Wrong SQL is refused here once more, and is an error of the plugin's
    const [{ many } = { many: 0 }] = db.ask<{ many: number }>(`select count(*) as many from (${sql})`, values);
    isAll = false;
    let asked = 0;
    /** What can be read of so many rows from this place on. Those that are refused are halved, until each that is at fault stands alone. */
    const part = (from: number, many: number): readonly Row[] => {
      if (many === 0 || asked >= MOST_TO_ASK) return [];
      asked += 1;
      try {
        return db.ask<Row>(`${sql} limit ${many} offset ${from}`, values);
      } catch (wrong) {
        if (problemOf(wrong) !== "refused") throw wrong;
        return many === 1 ? [] : halves(from, many);
      }
    };
    const halves = (from: number, many: number): readonly Row[] => { const half = Math.ceil(many / 2); return [...part(from, half), ...part(from + half, many - half)]; };
    all = many === 1 ? [] : halves(0, many);
  }
  const rows = all.filter(isSound);
  return { rows, isAll: isAll && rows.length === all.length };
}

/** The place of a record: its visit, and its number among those of the visit. */
export interface Placed { readonly visit: number; readonly n: number }

/**
 * As `readable`, and says also of which visits a row could not be read.
 *
 * @param key the columns `visit` and `n`, by which a row is known
 * @param columns the others
 * @param from the rest of the question, from the first table on
 */
export function readableOf<Row extends object>(db: Asked, shape: { readonly [Name in keyof Row]: (value: unknown) => value is Row[Name] }, key: string, columns: string, from: string, values: readonly DatabaseValue[]):
{ readonly rows: readonly (Row & Placed)[]; readonly damaged: ReadonlySet<number> } {
  const place = { visit: isWhole, n: isWhole }, { rows, isAll } = readable<Row & Placed>(db, { ...shape, ...place } as never, `select ${key}, ${columns} from ${from}`, values);
  if (isAll) return { rows, damaged: new Set() };
  const text = ({ visit, n }: Placed): string => `${visit} ${n}`, sound = new Set(rows.map(text));
  return { rows, damaged: new Set(readable<Placed>(db, place, `select ${key} from ${from}`, values).rows.filter((its) => !sound.has(text(its))).map(({ visit }) => visit)) };
}

/** A shop in the store: its seller's number, and what its visits can have as their world. */
export interface StoredShop {
  readonly seller: number;
  /** null: it is not known. Worlds that the store does not know are left out. */
  readonly worlds: readonly (number | null)[];
}

/** Stands for a world whose name is damaged. No world of the game is called so: a seller who was seen there and in one more was seen in two. */
const NO_NAME = "a world whose name is damaged";

/** In which worlds the seller was seen, by name. */
function worldsOf(db: Asked, seller: string): { readonly name: string; readonly id: number }[] {
  const { rows, isAll } = readable<{ name: string; id: number }>(db, { name: isText, id: isWhole }, "select w.name, w.id from seller s join seller_world b on b.seller = s.id join world w on w.id = b.world where s.name = ? order by w.name", [seller]);
  return [...rows, ...(isAll ? [] : [{ name: NO_NAME, id: 0 }])];
}

/**
 * The shop of a visit with this seller and world, stored or not. A visit without a world is of the only one in which the seller was seen, and goes with that one's. Where there are several, it goes only with others that have none.
 *
 * null: no visit of the seller is stored.
 */
export function shopOf(db: Asked, { seller, server }: Shop): StoredShop | null {
  const [its] = db.ask<{ id: number }>("select id from seller where name = ?", [seller]);
  if (!its) return null;
  const numbers = new Map(worldsOf(db, seller).map(({ name, id }) => [name, id]));
  const known = [...new Set([...numbers.keys(), ...(server === null ? [] : [server])])], world = countsFor(server, known);
  if (world === null) return { seller: its.id, worlds: [null] };
  const number = numbers.get(world);
  return { seller: its.id, worlds: [...(number === undefined ? [] : [number]), ...(known.length === 1 ? [null] : [])] };
}

/** Whether the visit with this number is one of the shop's, so that the shop's other visits are compared with it. */
export const isOfShop = (db: Asked, { seller, worlds }: StoredShop, number: number): boolean =>
  worlds.some((world) => db.ask("select 1 as one from visit where id = ? and seller = ? and world is ?", [number, seller, world]).length > 0);

/**
 * Whether a visit with a higher number than this one is gone. Only summing up takes visits away, and no number is given twice (tables.ts). So a visit that was written later than this one is summed up already.
 */
export const isOneGoneSince = (db: Asked, number: number): boolean =>
  db.ask<{ gone: number }>("select (select seq from sqlite_sequence where name = 'visit') - ?1 > (select count(*) from visit where id > ?1) as gone", [number])[0]?.gone === 1;

/**
 * The number of the shop's last finished visit with a lower number than this one. null where there is none, and where a later visit than that one is summed up: a day that waits can keep an old visit when newer ones of the shop
 * are gone. The shop then counts as new.
 */
export function lastFinished(db: Asked, { seller, worlds }: StoredShop, below: number): number | null {
  const query = "select id from visit where seller = ? and finished = 1 and world is ? and id < ? order by id desc limit 1";
  const found = Math.max(...worlds.flatMap((world) => db.ask<{ id: number }>(query, [seller, world, below])).map(({ id }) => id));
  return Number.isFinite(found) && !isOneGoneSince(db, found) ? found : null;
}

/** What a record of the own shop says of the time since its opening. */
export interface Since {
  /** When the shop opened, by the computer's clock. */
  readonly opened: number;
  /** All that sold since then. */
  readonly sold: Counts;
}

/** The same as it is stored. null: damaged. That somebody saw the opening is known all the same. */
export type StoredSince = { readonly [Name in keyof Since]: Since[Name] | null };

/** null where nobody saw the opening. */
export function sinceOpening(db: Asked, number: number): StoredSince | null {
  if (db.ask("select 1 as one from counted where visit = ?", [number]).length === 0) return null;
  const [opening] = readable<{ opened: number }>(db, { opened: isNumber }, "select opened from counted where visit = ?", [number]).rows;
  return { opened: opening?.opened ?? null, sold: soldSinceOpening(db, number) };
}

/** What a record has as sold since the opening. null where it keeps nothing of it, or something damaged. */
export function soldSinceOpening(db: Asked, number: number): Counts | null {
  const [its] = readable<{ sold: string }>(db, { sold: isText }, "select sold from counted where visit = ?", [number]).rows;
  return its ? Counts.read(its.sold) : null;
}

/** The sales that a visit has stored, and whether all of them can be read. */
export function salesOf(db: Asked, number: number): { readonly sold: Counts; readonly isAll: boolean } {
  const { rows, isAll } = readable<{ name: string; each: number; pieces: number }>(db, { name: isText, each: isNumber, pieces: isWhole }, "select i.name, t.each, t.pieces from sale t left join item i on i.id = t.item where t.visit = ?", [number]);
  const sold = new Counts();
  for (const { name, each, pieces } of rows) sold.add({ name, each }, pieces);
  return { sold, isAll };
}

/** Seconds that two records of one opening can lie apart: in an old store two programs can have seen it. Nobody opens a shop, closes it, and stocks and opens another so fast. */
export const SAME_OPENING = 5;

/** Whether a record knows of its shop's opening, and the other one does not, or is of another one. Where the time of one is damaged nobody knows, and they count as two: no sale is made up by that. */
function isOfAnotherOpening(db: Asked, one: number, other: number): boolean {
  const its = sinceOpening(db, one), theirs = sinceOpening(db, other);
  return its !== null && !(its.opened !== null && theirs !== null && theirs.opened !== null && Math.abs(its.opened - theirs.opened) <= SAME_OPENING);
}

/** A visit that is not written yet comes after all others. */
export const belowOf = (number: number | null): number => number ?? Number.MAX_SAFE_INTEGER;

/**
 * The number of the visit that this one is compared with: the shop's last one before it, but not one that knows no place of the shop, as after a glimpse or an end. Such a one has counted no sale, so what sold until then is found
 * against the one before it. Of two openings of the own shop none is compared with the other.
 *
 * @param number the visit's own, null when it has none yet
 */
export function comparedWith(db: Asked, shop: StoredShop, number: number | null): number | null {
  let found = lastFinished(db, shop, belowOf(number));
  while (found !== null && db.ask("select 1 as one from place where visit = ? and shown = '[]'", [found]).length > 0) {
    const older = lastFinished(db, shop, found);
    if (older === null || isOfAnotherOpening(db, found, older)) break;
    found = older;
  }
  return found;
}

/** What the text in `place.shown` says: each place's number, and behind it what stood there. null for one that is damaged. */
function placesOf(shown: string): Sight["places"] | null {
  let list: unknown;
  try {
    list = JSON.parse(shown);
  } catch {
    return null;
  }
  if (!Array.isArray(list)) return null;
  const found: [number, Place | null][] = [];
  for (const one of list as unknown[]) {
    const [number, ...its] = Array.isArray(one) ? one as unknown[] : [];
    if (!isWhole(number)) return null;
    if (its.length === 0) {
      found.push([number, null]);
      continue;
    }
    const [name, price, bundle, count, sold, whole] = its;
    if (typeof name !== "string" || ![price, bundle, sold, whole].every(isWhole)) return null;
    found.push([number, { kind: { name, price: price as number, bundle: bundle as number }, count: isWhole(count) ? count : null, sold: sold !== 0, whole: whole !== 0 }]);
  }
  return bySlot(found.filter(([number]) => canBeSlot(number)));
}

const NOTHING: Sight = { places: new Map(), pages: null };

/**
 * What is stored of a visit for the comparison with a later one. A record of an older LeafPeek has what each slot showed last, though perhaps in one picture alone: the best there is. A row that no shop can show is left out.
 *
 * Where its places or slots are damaged it says nothing of any place, and no sale is found against it.
 */
export function recordOf(db: Asked, number: number): VisitRecord {
  const rows = countedRows(), item = { name: isText, id: orNull(isWhole) }, row = { price: orNull(isWhole), per_bundle: orNull(isWhole), count: orNull(isWhole) };
  interface Shown { id: number | null; price: number | null; per_bundle: number | null; count: number | null }
  const offers = readable<Shown & { name: string; category: string | null; sold: number; rows: number | null }>(db, { ...item, ...row, category: orNull(isText), sold: isWhole, rows: orNull(isWhole) },
    "select i.name, i.number as id, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows from offer l join item i on i.id = l.item where l.visit = ? order by l.n", [number]);
  for (const { name, id, category, price, per_bundle: perBundle, count, sold, rows: times } of offers.rows) {
    if (price !== null && perBundle !== null && perBundle !== 0 && count !== null && times !== null && canBeRows(times)) rows.set({ name, id, category: category ?? "", price, perBundle, count, sold: sold !== 0 }, times);
  }
  const shown = readable<{ pages: number | null; shown: string }>(db, { pages: orNull(isWhole), shown: isText }, "select pages, shown from place where visit = ?", [number]), [place] = shown.rows;
  if (place || !shown.isAll) {
    const places = place ? placesOf(place.shown) : null;
    return { rows, sight: place && places ? { places, pages: storedPages(place.pages) } : NOTHING, byPlaces: true };
  }
  const slots = readable<Shown & { slot: number; item: number | null; name: string | null; sold: number | null }>(db, { ...row, slot: isWhole, item: orNull(isWhole), name: orNull(isText), id: orNull(isWhole), sold: orNull(isWhole) },
    "select s.slot, s.item, i.name, i.number as id, s.price, s.per_bundle, s.count, s.sold from slot s left join item i on i.id = s.item where s.visit = ? order by s.slot", [number]);
  if (!slots.isAll) return { rows, sight: NOTHING, byPlaces: true };
  const placeIn = ({ name, id, price, per_bundle: perBundle, count, sold }: (typeof slots.rows)[number]): Place | null =>
    name === null || price === null || perBundle === null ? null : { kind: { name, price, bundle: pricedAs(id, perBundle) }, count, sold: sold === 1, whole: isWholeStack(id) };
  const [visit] = readable<{ pages: number | null }>(db, { pages: orNull(isWhole) }, "select pages from visit where id = ?", [number]).rows;
  return { rows, sight: { places: bySlot(slots.rows.filter(({ slot }) => canBeSlot(slot)).map((slot) => [slot.slot, placeIn(slot)])), pages: storedPages(visit?.pages ?? null) }, byPlaces: false };
}

/**
 * The old price of each stack of throwing stars: the lowest that the seller's last finished visit before asked for the item, unless this visit still has one of its prices. That visit counts also where it knew no place of the shop.
 *
 * @param before its number (`lastFinished`)
 */
export function stackWas(db: Asked, before: number | null, name: string, now: Iterable<Row>): number | null {
  const then = before === null ? [] : readable<{ price: number }>(db, { price: isWhole }, "select l.price from offer l join item i on i.id = l.item where l.visit = ? and i.name = ?", [before, name]).rows.map(({ price }) => price);
  const has = new Set([...now].filter((row) => row.name === name).map(({ price }) => price));
  return then.length === 0 || then.some((price) => has.has(price)) ? null : Math.min(...then);
}

/** In which worlds the seller was seen. */
export const knownWorlds = (db: Asked, seller: string): string[] => worldsOf(db, seller).map(({ name }) => name);

/** The own shops that are being stocked. A note that is damaged is left out. */
export const stockedShops = (db: Asked): Shop[] =>
  readable<{ seller: string; world: string | null }>(db, { seller: isText, world: orNull(isText) }, "select seller, world from stocked order by rowid").rows.map(({ seller, world }) => ({ seller, server: world }));
