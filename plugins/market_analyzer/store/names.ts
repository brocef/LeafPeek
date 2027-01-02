// What the store knows in all: each item's name, the worlds, and how much was recorded. After rust/market/src/store/reading.rs and the questions of store.rs.
//
// What a day's sums keep (`item.first`, `item.seen`, `world.last`, `total`) is written only when that day is summed up (tables.ts). So each answer here takes that and the whole visits together.
import type { Field } from "../field.js";
import { type Name, idOf, together } from "../names.js";
import { compareTexts } from "../ordered.js";
import { type Asked, isNumber, isText, isWhole, orNull, readable } from "./before.js";

/** A recorded name. */
export interface Item {
  readonly name: string;
  /** null when it is not known, or the records give more than one. */
  readonly id: Field;
  /** "" when not known. */
  readonly category: Field;
  /** When it was last seen. */
  readonly seen: number;
  /** How many rows listed it lately. */
  readonly listings: number;
}

// Sums and highest values are made by SQLite, where one damaged number would spoil the whole answer. So they take only what a record can have
/** The rows of an offer `l` that say how many there are. */
export const SOUND_ROWS = "typeof(l.rows) = 'integer' and l.rows between 1 and 1000"; // `canBeRows` in slot-sales.ts
/** A time that can be read. A text comes after every number. */
export const soundTime = (time: string): string => `${time} between -9007199254740991 and 9007199254740991`;

/** All worlds that a visit had, in the order of their letters. One that only shops without a seller had is none of them. */
export const worlds = (db: Asked): string[] =>
  readable<{ name: string }>(db, { name: isText }, "select name from world where last is not null or id in (select world from seller_world)").rows.map(({ name }) => name).sort(compareTexts);

/** The world of the last visit that has one. null where none has. */
export function newestWorld(db: Asked): string | null {
  const known = new Map(readable<{ id: number; name: string; last: number | null }>(db, { id: isWhole, name: isText, last: orNull(isWhole) }, "select id, name, last from world").rows.map((world) => [world.id, world]));
  if (known.size === 0) return null;
  const [whole] = db.ask<{ world: number }>(`select world from visit where world in (${[...known.keys()].join(", ")}) order by id desc limit 1`);
  // A whole visit can be older than one that was summed up, but then it was dated wrongly, and the other one is gone for 40 days. Only its number counts
  const [summed] = [...known.values()].filter(({ last }) => last !== null).sort((one, other) => other.last! - one.last!);
  if (!whole || !summed) return known.get(whole?.world ?? summed?.id ?? NaN)?.name ?? null;
  const [its] = db.ask<{ id: number }>("select id from visit where world = ? order by id desc limit 1", [whole.world]);
  return known.get(its!.id > summed.last! ? whole.world : summed.id)!.name;
}

/** How many visits there were, and how many rows they saw. What was summed up counts too. */
export function counts(db: Asked): { readonly visits: number; readonly rows: number } {
  const summed = new Map(readable<{ what: string; many: number }>(db, { what: isText, many: isWhole }, "select what, many from total where what in ('visits', 'rows')").rows.map(({ what, many }) => [what, many]));
  const [whole] = db.ask<{ visits: number; rows: number }>(`select (select count(*) from visit) as visits, ifnull((select sum(l.rows) from offer l where ${SOUND_ROWS}), 0) as rows`);
  return { visits: whole!.visits + (summed.get("visits") ?? 0), rows: whole!.rows + (summed.get("rows") ?? 0) };
}

/** How many records "Newest listings" has in all: alike rows of a visit are one. Only whole visits have them still. */
export const listingCount = (db: Asked): number => db.ask<{ many: number }>(`select count(*) as many from offer l where ${SOUND_ROWS}`)[0]!.many;

/** When a shop was last seen. null before the first. Where all visits are summed up, it is when anything was. */
export function lastSeen(db: Asked): number | null {
  const last = (table: string): number | null => db.ask<{ seen: number | null }>(`select max(seen) as seen from ${table} where ${soundTime("seen")}`)[0]!.seen;
  return last("visit") ?? last("item");
}

/** Every recorded name, the one listed most since then first. The shops whose seller did not read count too. */
export function items(db: Asked, since: number): Item[] {
  interface One { item: number; much: number }
  const sums = (sql: string, values: readonly number[] = []): readonly One[] => readable<One>(db, { item: isWhole, much: isNumber }, sql, values).rows;
  const seen = new Map<number, number>(), lately = new Map<number, number>();
  for (const sql of [
    `select l.item, max(v.seen) as much from offer l cross join visit v on v.id = l.visit where ${SOUND_ROWS} and ${soundTime("v.seen")} group by l.item`,
    `select l.item, max(u.seen) as much from unnamed_offer l cross join unnamed u on u.id = l.unnamed where ${SOUND_ROWS} and ${soundTime("u.seen")} group by l.item`,
  ]) for (const { item, much } of sums(sql)) seen.set(item, Math.max(seen.get(item) ?? -Infinity, much));
  for (const sql of [
    `select l.item, sum(l.rows) as much from visit v cross join offer l on l.visit = v.id where v.seen >= ? and ${soundTime("v.seen")} and ${SOUND_ROWS} group by l.item`,
    `select l.item, sum(l.rows) as much from unnamed u cross join unnamed_offer l on l.unnamed = u.id where u.seen >= ? and ${soundTime("u.seen")} and ${SOUND_ROWS} group by l.item`,
  ]) for (const { item, much } of sums(sql, [since])) lately.set(item, (lately.get(item) ?? 0) + much);

  const names = new Map<string, Name>();
  for (const { id, name, number, category, seen: summed } of readable<{ id: number; name: string; number: number | null; category: string | null; seen: number | null }>(
    db, { id: isWhole, name: isText, number: orNull(isWhole), category: orNull(isText), seen: orNull(isNumber) }, "select id, name, number, category, seen from item").rows) {
    const whole = seen.get(id);
    // One picture misread it, or only a place or a description names it: nobody has recorded this item
    if (summed === null && whole === undefined) continue;
    const its: Name = { low: number, high: number, category: category ?? "", seen: Math.max(summed ?? -Infinity, whole ?? -Infinity), records: 0, rows: lately.get(id) ?? 0 }, kept = names.get(name);
    names.set(name, kept ? together(kept, its) : its);
  }
  return [...names].map(([name, one]): Item => ({ name, id: idOf(one), category: one.category, seen: one.seen, listings: one.rows }))
    .sort((one, other) => other.listings - one.listings || other.seen - one.seen || compareTexts(one.name, other.name));
}

/**
 * An item's number and category, as its first record has them: of two items with one name the page shows that one. The older visit comes first, whichever was written last. A shop without a seller is asked only where no visit had it.
 * One that was summed up is older than all that are whole, and of those the lower number was met first.
 */
export function identity(db: Asked, name: string): { readonly id: number | null; readonly category: string } {
  const NEVER = Number.MAX_SAFE_INTEGER, whole = "(select l.visit * 1000 + l.n from offer l where l.item = i.id order by l.visit, l.n limit 1)", look = "(select l.unnamed * 1000 + l.n from unnamed_offer l where l.item = i.id order by l.unnamed, l.n limit 1)";
  const [first] = readable<{ number: number | null; category: string | null }>(db, { number: orNull(isWhole), category: orNull(isText) },
    `select number, category from (select i.id, i.number, i.category, i.seen, min(ifnull(i.first, ${NEVER}), ifnull(${whole}, ${NEVER})) as first, ${look} as look from item i where i.name = ?)
     where first < ${NEVER} or look is not null or seen is not null order by first, seen is null, case when seen is null then look end, id`, [name]).rows;
  return { id: first?.number ?? null, category: first?.category ?? "" };
}
