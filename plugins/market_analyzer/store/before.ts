// What the store has of a shop's visits before one that is to be written: the one that it is compared with, by which sales are found, and the old price of a stack. After rust/market/src/store/earlier.rs, without what two programs
// on one file needed.
//
// Visits go by their numbers, the order in which they were written, and never by their dates: the computer's clock can have been set back. One dated later than now would otherwise be compared with every visit until that date, and a
// sale since counted each time.
import type { Database } from "@leafpeek/plugin-kit";
import { Counts } from "../counts.js";
import { bySlot } from "../later.js";
import type { Row } from "../rows.js";
import { type Place, type Sight, canBeRows, canBeSlot, storedPages } from "../slot-sales.js";
import { isWholeStack, pricedAs } from "../stacks.js";
import { countedRows } from "../visit.js";
import type { Shop, VisitRecord } from "../visits.js";
import { countsFor } from "../worlds.js";

export type Asked = Pick<Database, "ask">;

/** A shop in the store: its seller's number, and what its visits can have as their world. */
export interface StoredShop {
  readonly seller: number;
  /** null: it is not known. Worlds that the store does not know are left out. */
  readonly worlds: readonly (number | null)[];
}

/**
 * The shop of a visit with this seller and world, stored or not. A visit without a world is of the only one in which the seller was seen, and goes with that one's. Where there are several, it goes only with others that have none.
 *
 * null: no visit of the seller is stored.
 */
export function shopOf(db: Asked, { seller, server }: Shop): StoredShop | null {
  const [its] = db.ask<{ id: number }>("select id from seller where name = ?", [seller]);
  if (!its) return null;
  const numbers = new Map(db.ask<{ name: string; id: number }>("select w.name, w.id from seller_world s join world w on w.id = s.world where s.seller = ?", [its.id]).map(({ name, id }) => [name, id]));
  const known = [...new Set([...numbers.keys(), ...(server === null ? [] : [server])])], world = countsFor(server, known);
  if (world === null) return { seller: its.id, worlds: [null] };
  const number = numbers.get(world);
  return { seller: its.id, worlds: [...(number === undefined ? [] : [number]), ...(known.length === 1 ? [null] : [])] };
}

/**
 * Whether a visit with a higher number than this one is gone. Only summing up takes visits away, and no number is given twice (tables.ts). So a visit that was written later than this one is summed up already.
 */
const isOneGoneSince = (db: Asked, number: number): boolean =>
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

/**
 * Whether a column has a number that the kit gives. With any other whole number it refuses the whole answer, and one damaged record would stop every later visit to that shop. In SQLite a text is larger than every number, and nothing
 * is between null and another.
 */
export const isGiven = (column: string): string => `${column} between -9007199254740991 and 9007199254740991`;

/** What a record of the own shop says of the time since its opening. */
export interface Since {
  /** When the shop opened, by the computer's clock. */
  readonly opened: number;
  /** All that sold since then. */
  readonly sold: Counts;
}

/** null where nobody saw the opening, and for a damaged record: the visit is then compared as that of any shop. In Rust it was an error, and no later visit to the own shop could be written. */
export function sinceOpening(db: Asked, number: number): Since | null {
  const [its] = db.ask<{ opened: number; sold: string }>(`select opened, sold from counted where visit = ? and ${isGiven("opened")}`, [number]);
  const sold = its ? Counts.read(its.sold) : null;
  return its && sold ? { opened: its.opened, sold } : null;
}

/** Seconds that two records of one opening can lie apart: in an old store two programs can have seen it. Nobody opens a shop, closes it, and stocks and opens another so fast. */
export const SAME_OPENING = 5;

/** Whether a record knows when its shop was opened, and the other one does not, or is of another opening. */
function isOfAnotherOpening(db: Asked, one: number, other: number): boolean {
  const its = sinceOpening(db, one), theirs = sinceOpening(db, other);
  return its !== null && !(theirs !== null && Math.abs(its.opened - theirs.opened) <= SAME_OPENING);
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

const isWhole = (value: unknown): value is number => Number.isSafeInteger(value);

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

/** A whole number of a record, or null where it is damaged. */
const whole = (column: string): string => `case when typeof(${column}) = 'integer' and ${isGiven(column)} then ${column} end as ${column}`;

/**
 * What is stored of a visit for the comparison with a later one. A record of an older LeafPeek has what each slot showed last, though perhaps in one picture alone: the best there is. A row that no shop can show, in a damaged
 * record, is left out.
 */
export function recordOf(db: Asked, number: number): VisitRecord {
  const rows = countedRows();
  const offers = db.ask<{ name: string; id: number | null; category: string | null; price: number | null; per_bundle: number | null; count: number | null; sold: number; rows: number | null }>(
    `select i.name, i.number as id, i.category, ${whole("price")}, ${whole("per_bundle")}, ${whole("count")}, l.sold, ${whole("rows")} from offer l join item i on i.id = l.item where l.visit = ? order by l.n`, [number]);
  for (const { name, id, category, price, per_bundle: perBundle, count, sold, rows: times } of offers) {
    if (price !== null && perBundle !== null && count !== null && times !== null && canBeRows(times)) rows.set({ name, id, category: category ?? "", price, perBundle, count, sold: sold !== 0 }, times);
  }
  const [place] = db.ask<{ pages: number | null; shown: string }>(`select ${whole("pages")}, shown from place where visit = ?`, [number]);
  if (place) {
    const places = placesOf(place.shown);
    return { rows, sight: places ? { places, pages: storedPages(place.pages) } : { places: new Map(), pages: null }, byPlaces: true };
  }
  const slots = db.ask<{ slot: number; name: string | null; id: number | null; price: number | null; per_bundle: number | null; count: number | null; sold: number | null }>(
    `select s.slot, i.name, i.number as id, ${whole("price")}, ${whole("per_bundle")}, ${whole("count")}, s.sold from slot s left join item i on i.id = s.item where s.visit = ? order by s.slot`, [number]);
  const placeIn = ({ name, id, price, per_bundle: perBundle, count, sold }: (typeof slots)[number]): Place | null =>
    name === null || price === null || perBundle === null ? null : { kind: { name, price, bundle: pricedAs(id, perBundle) }, count, sold: sold === 1, whole: isWholeStack(id) };
  const [visit] = db.ask<{ pages: number | null }>(`select ${whole("pages")} from visit where id = ?`, [number]);
  return { rows, sight: { places: bySlot(slots.filter(({ slot }) => canBeSlot(slot)).map((slot) => [slot.slot, placeIn(slot)])), pages: storedPages(visit?.pages ?? null) }, byPlaces: false };
}

/**
 * The old price of each stack of throwing stars: the lowest that the seller's last finished visit before asked for the item, unless this visit still has one of its prices. That visit counts also where it knew no place of the shop.
 *
 * @param before its number (`lastFinished`)
 */
export function stackWas(db: Asked, before: number | null, name: string, now: Iterable<Row>): number | null {
  const then = before === null ? [] : db.ask<{ price: number }>(`select l.price from offer l join item i on i.id = l.item where l.visit = ? and i.name = ? and ${isGiven("l.price")}`, [before, name]).map(({ price }) => price);
  const has = new Set([...now].filter((row) => row.name === name).map(({ price }) => price));
  return then.length === 0 || then.some((price) => has.has(price)) ? null : Math.min(...then);
}

/** In which worlds the seller was seen. */
export const knownWorlds = (db: Asked, seller: string): string[] =>
  db.ask<{ name: string }>("select w.name from seller s join seller_world b on b.seller = s.id join world w on w.id = b.world where s.name = ? order by w.name", [seller]).map(({ name }) => name);

/** The own shops that are being stocked. */
export const stockedShops = (db: Asked): Shop[] => db.ask<{ seller: string; world: string | null }>("select seller, world from stocked order by rowid").map(({ seller, world }) => ({ seller, server: world }));
