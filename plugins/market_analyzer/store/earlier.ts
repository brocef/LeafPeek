// A shop's earlier visits, by which its equipment asks for no second hover (later.ts), and whether a seller ever had an item. After `earlier`, `saw` in rust/market/src/store/earlier.rs and `had` in rust/market/src/store.rs.
import type { Key } from "../checks.js";
import { Dates, type Visited, sameShop } from "../dates.js";
import { type Earlier, NOT_STORED, Pieces, type Shown, bySlot, pieceIn } from "../later.js";
import { Keyed } from "../ordered.js";
import { type Kind, PAGE, canBeSlot, kindText } from "../slot-sales.js";
import type { Visit } from "../visit.js";
import { type Asked, isNumber, isOneGoneSince, isText, isWhole, orNull, readable, shopOf } from "./before.js";
import { CHECK, CHECK_SHAPE, type StoredCheck, checkFrom } from "./looked.js";

/** What of a visit says which earlier ones are of its shop. */
export type Now = Pick<Visit, "seller" | "server" | "title" | "map" | "started">;

/**
 * The visits before this one that are of the same shop still, the last one first. None where the visit's title was not read.
 *
 * They end before the first that cannot be read, and before one that is older than a visit that was summed up: what that one said against a check is not known, and a check on a wrong piece is worse than one more hover.
 *
 * @param below the visit's number if it has a record, and else Infinity
 */
export function earlierOf(db: Asked, visit: Now, below: number): readonly Earlier[] {
  const shop = visit.title ? shopOf(db, visit) : null;
  if (!shop) return [];
  const isOfIt = `seller = ? and (${shop.worlds.map(() => "world is ?").join(" or ") || "0"}) and finished is not 0 and id < ?`, given = [shop.seller, ...shop.worlds, Number.isFinite(below) ? below : Number.MAX_SAFE_INTEGER];
  const isEnded = (value: unknown): value is 1 => value === 1;
  const { rows, isAll } = readable<Visited & { finished: 1 }>(db, { number: isWhole, title: orNull(isText), map: orNull(isText), started: isNumber, seen: isNumber, finished: isEnded }, `select id as number, title, map, started, seen, finished from visit where ${isOfIt} order by id desc`, given);
  let many = sameShop(rows, visit.title, visit.map, visit.started, new Dates(rows, visit.started));
  if (!isAll) {
    const sound = new Set(rows.map(({ number }) => number)), first = db.ask<{ id: number }>(`select id from visit where ${isOfIt} order by id desc`, given).find(({ id }) => !sound.has(id));
    if (first) many = Math.min(many, rows.filter(({ number }) => number > first.id).length);
  }
  // If a later visit than this one is gone, one is gone too since each that is older
  let from = 0;
  while (from < many) {
    const middle = (from + many) >> 1;
    if (isOneGoneSince(db, rows[middle]!.number)) many = middle;
    else from = middle + 1;
  }
  const found: Earlier[] = [];
  for (const { number, title, started } of rows.slice(0, many)) {
    const its = saw(db, number, started);
    if (!its) break;
    found.push({ ...its, gives: !!title && started <= visit.started });
  }
  return found;
}

/**
 * What one visit's own places showed and what was hovered in it. null where anything of it cannot be read.
 *
 * A place names its check by the time that was read. A check that no place names is without one, unless the visit only took it over, which it did when the check is older than the visit. Where places were stored, a sold check without
 * one is left out: its piece can be gone from the shop, which nothing stored would say. Of both the visit still says that they were `sold`.
 */
function saw(db: Asked, number: number, started: number): Omit<Earlier, "gives"> | null {
  interface Place { slot: number; certain: number | null; item: number | null; name: string | null; price: number | null; per_bundle: number | null; sold: number | null; read: number | null }
  const places = readable<Place>(db, { slot: (value): value is number => isWhole(value) && canBeSlot(value), certain: orNull(isWhole), item: orNull(isWhole), name: orNull(isText), price: orNull(isWhole), per_bundle: orNull(isWhole), sold: orNull(isWhole), read: orNull(isNumber) },
    "select s.slot, s.certain, s.item, i.name, s.price, s.per_bundle, s.sold, s.read from slot s left join item i on i.id = s.item where s.visit = ? order by s.slot", [number]);
  const looked = readable<StoredCheck & { ended: number | null }>(db, { ...CHECK_SHAPE, ended: orNull(isNumber) }, `select ${CHECK}, c.ended from looked c left join item i on i.id = c.item left join stats t on t.id = c.stats where c.visit = ? order by c.n`, [number]);
  const visit = readable<{ pages: number | null }>(db, { pages: orNull(isWhole) }, "select pages from visit where id = ?", [number]);
  if (!places.isAll || !looked.isAll || !visit.isAll) return null;

  /** The name of a check, by its piece as the shop shows it and the time of the hover. */
  const nameOf = (kind: Kind, read: number): string => JSON.stringify([kind.name, kind.price, kind.bundle, read]);
  const shown: { readonly slot: number; readonly certain: boolean; readonly what: Key | null; readonly check: string | null }[] = [];
  for (const { slot, certain, item, name, price, per_bundle: bundle, sold, read } of places.rows) {
    if (item !== null && (name === null || price === null || bundle === null)) return null;
    const kind = name === null || price === null || bundle === null ? null : { name, price, bundle };
    shown.push({ slot, certain: !!certain, what: kind && { kind, sold: !!sold }, check: kind && read !== null ? nameOf(kind, read) : null });
  }
  const named = new Set(shown.map(({ check }) => check)), held = new Map<string, Shown["check"]>();
  const loose = [], ended = new Pieces(), sold = new Pieces();
  for (const row of looked.rows) {
    const check = checkFrom(row);
    if (!check) return null;
    const piece = pieceIn(check), its = nameOf(piece.kind, check.read);
    if (check.sold) sold.add(piece);
    if (row.ended !== null) ended.add(piece);
    else if (named.has(its) && !held.has(its)) held.set(its, check);
    else if (check.read >= started && !(shown.length > 0 && check.sold)) loose.push(check);
  }
  const slots = bySlot(shown.map(({ slot, certain, what, check }) => [slot, { what, certain, check: (check !== null && held.get(check)) || null }]));

  const listings = new Keyed<Kind, number>(kindText);
  if (shown.every(({ what }) => what === null)) {
    const offers = readable<Kind & { rows: number }>(db, { name: isText, price: isWhole, bundle: isWhole, rows: isWhole },
      "select i.name, l.price, l.per_bundle as bundle, l.rows from offer l left join item i on i.id = l.item where l.visit = ? and l.rows is not 0 order by i.name, l.price, l.per_bundle", [number]);
    if (!offers.isAll) return null;
    for (const { rows, ...kind } of offers.rows) listings.set(kind, (listings.get(kind) ?? 0) + rows);
  }
  const pages = visit.rows[0]?.pages ?? null;
  return { slots, loose, listings, ended, sold, pages: pages ?? (shown.some(({ slot, certain }) => slot > PAGE && certain) ? NOT_STORED : null) };
}

/** Whether any stored visit of a seller has this item, in its rows, its checks or its places: each can have one that the others lack. */
export const had = (db: Asked, seller: string, name: string): boolean => db.ask<{ had: number }>(`with its as (select id from item where name = ?2), v as (select id from visit where seller = (select id from seller where name = ?1))
  select exists (select 1 from its cross join offer l on l.item = its.id where l.visit in v) or exists (select 1 from its cross join looked c on c.item = its.id where c.visit in v)
    or exists (select 1 from its cross join slot s on s.item = its.id where s.visit in v) as had`, [seller, name])[0]!.had === 1;
