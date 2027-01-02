// What sold of an item: pieces that shops showed as sold, each once however many visits saw them, and the sales that were noticed between two visits. After `sold`, `sales` and what they ask in rust/market/src/store/reading.rs.
import type { Check } from "../checks.js";
import { Dates, type Visited, sameShop } from "../dates.js";
import { canBeRows, canBeSlot } from "../slot-sales.js";
import { type Piece, type Priced, Seen, sales } from "../sold.js";
import { isWholeStack, pricedAs } from "../stacks.js";
import { countsFor } from "../worlds.js";
import { type Asked, type StoredShop, isNumber, isText, isWhole, knownWorlds, orNull, readable, readableOf, shopOf } from "./before.js";
import { anything, namesOfWorlds, numberOf, textOr, wholeOr, within } from "./listings.js";
import { CHECK, CHECK_SHAPE, type StoredCheck, checkFrom } from "./looked.js";

/** A piece that was seen sold, or several alike ones without a check that were seen sold together. */
export interface SoldPiece {
  readonly visit: number;
  /** When the visit began that first saw it sold, put right where the computer's clock was wrong (`Dates.right`). */
  readonly time: number;
  /** That date is still to come: a clock was ahead, and nothing says by how much. Such a piece counts in no price (`forPrices`), and is shown all the same. */
  readonly isAhead: boolean;
  readonly seller: string;
  /** The world that the visit counts for. */
  readonly server: string | null;
  readonly title: string | null;
  readonly channel: number | null;
  readonly map: string | null;
  readonly own: boolean | null;
  readonly price: number;
  readonly perBundle: number;
  readonly each: number;
  readonly rows: number;
  readonly check: Check | null;
}

/** Those that prices are made from. */
export const forPrices = (pieces: readonly SoldPiece[]): readonly SoldPiece[] => pieces.filter(({ isAhead }) => !isAhead);

/** What the visits of some shops saw of one item. */
interface Records {
  readonly seen: Map<number, Seen>;
  readonly checks: Map<string, Check>;
  /** Visits of which something cannot be read. They are left out whole: with one row less such a visit could take a sale back, and the next one would count it again. */
  readonly damaged: Set<number>;
  /** The item's number, where a row that sold has one. */
  id: number | null;
}

const pieceText = ({ priced: { price, bundle }, stats, left, read }: Piece): string => JSON.stringify([price, bundle, stats, left, read]);

/** A shop whose visits count for one world, or for none that is known. */
interface SellingShop extends StoredShop { readonly name: string; readonly server: string | null }

/**
 * The shops that showed one of these sold since then, in a visit written after the first one dated so: its own date can be wrong. All their visits are asked afterwards, since an older one can have seen the piece sold. In the own
 * shop a row can still say for sale what its place, or its check, says is sold.
 */
function shopsThatSold(db: Asked, name: string, since: number, world: string | null): readonly SellingShop[] {
  const shows = ["offer", "looked", "slot"].map((table) => `select v.seller, v.world from item i cross join ${table} l on l.item = i.id cross join visit v on v.id = l.visit
    where i.name = ?1 and l.sold is not 0 and l.sold is not null and v.id >= (select min(id) from visit where started >= ?2) and ${within("?3")}`);
  const { rows } = readable<{ name: string; server: string | null; world: number | null }>(db, { name: isText, server: orNull(isText), world: orNull(isWhole) },
    `select s.name, w.name as server, v.world from (${shows.join(" union ")}) v join seller s on s.id = v.seller left join world w on w.id = v.world order by s.name, w.name`, [name, since, numberOf(db, world)]);
  const found = new Map<string, SellingShop>();
  for (const { name: seller, server, world: number } of rows) {
    const shop = shopOf(db, { seller, server });
    if (!shop) continue;
    const isNameless = server === null && number !== null, worlds = isNameless ? [number] : shop.worlds, key = JSON.stringify([shop.seller, worlds]);
    if (!found.has(key)) found.set(key, { name: seller, seller: shop.seller, worlds, server: isNameless ? null : countsFor(server, knownWorlds(db, seller)) });
  }
  return [...found.values()];
}

/** What all visits of these sellers saw of the item. */
function recordsOf(db: Asked, name: string, sellers: readonly number[]): Records {
  const records: Records = { seen: new Map(), checks: new Map(), damaged: new Set(), id: null };
  const of = (visit: number): Seen => { const its = records.seen.get(visit) ?? new Seen(); records.seen.set(visit, its); return its; };
  const theirs = `where i.name = ? and v.seller in (${sellers.map(() => "?").join(", ")})`, given = [name, ...sellers];
  const leaveOut = (visits: Iterable<number>): void => { for (const visit of visits) records.damaged.add(visit); };
  const isSold = (value: unknown): value is 1 => value === 1;

  interface Offer { price: number; per_bundle: number; rows: number; sold: 1; id: unknown }
  const offers = readableOf<Offer>(db, { price: isWhole, per_bundle: isWhole, rows: (value): value is number => isWhole(value) && canBeRows(value), sold: isSold, id: anything }, "l.visit, l.n", "l.price, l.per_bundle, l.rows, l.sold, i.number as id",
    `item i cross join offer l on l.item = i.id cross join visit v on v.id = l.visit ${theirs} and l.sold is not 0 order by l.visit, l.n`, given);
  leaveOut(offers.damaged);
  for (const { visit, price, per_bundle: bundle, rows, id } of offers.rows) {
    const { sold } = of(visit), priced = { price, bundle };
    sold.set(priced, (sold.get(priced) ?? 0) + rows);
    records.id = wholeOr(id) ?? records.id;
  }

  const looked = readableOf<StoredCheck & { ended: number | null; slot: number | null }>(db, { ...CHECK_SHAPE, ended: orNull(isNumber), slot: orNull(isWhole) }, "c.visit, c.n", `${CHECK}, c.ended, c.slot`,
    `item i cross join looked c on c.item = i.id cross join visit v on v.id = c.visit left join stats t on t.id = c.stats ${theirs} order by c.visit, c.n`, given);
  leaveOut(looked.damaged);
  for (const row of looked.rows) {
    const check = checkFrom(row), its = of(row.visit);
    if (!check) { records.damaged.add(row.visit); continue; }
    const piece: Piece = { priced: { price: row.price, bundle: row.per_bundle }, stats: row.stats, left: row.left, read: row.read };
    its.checks.set(piece, { sold: check.sold, ended: row.ended !== null });
    if (row.slot !== null) its.places.set(piece, row.slot);
    records.checks.set(pieceText(piece), { ...check, sold: true });
  }

  const slots = readableOf<{ certain: number | null; price: number; per_bundle: number; sold: number | null }>(db, { certain: orNull(isWhole), price: isWhole, per_bundle: isWhole, sold: orNull(isWhole) }, "l.visit, l.slot as n", "l.certain, l.price, l.per_bundle, l.sold",
    `item i cross join slot l on l.item = i.id cross join visit v on v.id = l.visit ${theirs} order by l.visit, l.slot`, given);
  leaveOut(slots.damaged);
  /** How many places of a visit showed it sold. */
  const shown = new Map<string, { visit: number; priced: Priced; times: number }>();
  for (const { visit, n: slot, certain, price, per_bundle: bundle, sold } of slots.rows) {
    if (!canBeSlot(slot)) { records.damaged.add(visit); continue; }
    const priced = { price, bundle };
    if (certain) of(visit).slots.set(slot, { priced, sold: !!sold });
    if (!sold) continue;
    const key = `${visit} ${price} ${bundle}`, its = shown.get(key) ?? { visit, priced, times: 0 };
    its.times += 1;
    shown.set(key, its);
  }
  // A row has the most that one page showed
  for (const { visit, priced, times } of shown.values()) { const { sold } = of(visit); sold.set(priced, Math.max(times, sold.get(priced) ?? 0)); }
  return records;
}

interface Sighting extends Visited { readonly channel: unknown; readonly own: unknown; readonly last: number; readonly read: number; readonly certain: number }

/** All visits of a seller that count for one world, or for none that is known, by their numbers, the first one first. Those of each shop that was set up (`sameShop`) stand by themselves. */
function visitsOf(db: Asked, { seller, worlds }: StoredShop, damaged: ReadonlySet<number>, now: number): { readonly dates: Dates; readonly shops: readonly (readonly Sighting[])[] } {
  const shape = { number: isWhole, title: orNull(isText), map: orNull(isText), started: isNumber, seen: isNumber, channel: anything, own: anything, last: isWhole, read: isWhole, certain: isWhole };
  let left = readable<Sighting>(db, shape, `select id as number, title, map, started, seen, channel, own, coalesce(last, 0) as last, coalesce(reads, 0) as read, coalesce(certain, 1) as certain from visit
    where seller = ? and (${worlds.map(() => "world is ?").join(" or ") || "0"}) order by id desc`, [seller, ...worlds]).rows.filter(({ number }) => !damaged.has(number));
  const dates = new Dates(left, now), shops: (readonly Sighting[])[] = [];
  for (let [last] = left; last; [last] = left) {
    // By its dates it can end before it began: the clock was set back meanwhile
    const many = Math.max(1, sameShop(left, null, null, Math.min(last.started, last.seen), dates));
    shops.push(left.slice(0, many).reverse());
    left = left.slice(many);
  }
  return { dates, shops };
}

/**
 * The pieces of an item that were seen sold since then, the newest first, each once however many visits saw it (sold.ts). A shop that was set up anew is another one, whose sold rows count from nothing.
 *
 * @param world only those that count for its prices; null: of all worlds
 * @param now by the computer's clock
 */
export function soldPieces(db: Asked, name: string, since: number, world: string | null, now: number): SoldPiece[] {
  const selling = shopsThatSold(db, name, since, world), records = recordsOf(db, name, [...new Set(selling.map(({ seller }) => seller))]);
  const found = selling.flatMap((shop) => {
    const { dates, shops } = visitsOf(db, shop, records.damaged, now);
    return shops.flatMap((visits) => {
      const seen = visits.map(({ number, last, read, certain }) => Object.assign(new Seen(), records.seen.get(number), { last, read, certain: certain !== 0 }));
      return sales(seen).map(({ visit, priced: { price, bundle }, piece, rows }): SoldPiece => {
        const { number, started, title, channel, map, own } = visits[visit]!, time = dates.right(number, started);
        return {
          visit: number, time, isAhead: time > now, seller: shop.name, server: shop.server, title, channel: wholeOr(channel), map, own: own === null ? null : own !== 0, price, perBundle: bundle, each: price / pricedAs(records.id, bundle), rows,
          check: (piece && records.checks.get(pieceText(piece))) ?? null,
        };
      });
    });
  });
  return found.filter(({ time, each }) => time >= since && Number.isFinite(each)).sort((one, other) => other.time - one.time);
}

/** A sale that was noticed between two visits. */
export interface Noticed {
  readonly each: number;
  readonly items: number;
  readonly time: number;
  readonly seller: string;
}

/** An item's noticed sales since then, the first one first. `world`: only those that count for its prices. */
export function noticedSales(db: Asked, name: string, since: number, world: string | null): Noticed[] {
  const { rows } = readable<Noticed & { visit: number; id: unknown }>(db, { each: isNumber, items: isWhole, time: isNumber, seller: isText, visit: isWhole, id: anything }, `select l.each, l.pieces as items, l.time, s.name as seller, l.visit, i.number as id
    from item i cross join sale l on l.item = i.id cross join visit v on v.id = l.visit cross join seller s on s.id = v.seller where i.name = ?1 and l.time >= ?2 and ${within("?3")} order by l.time, l.visit, l.n`, [name, since, numberOf(db, world)]);
  return rows.map(({ visit, id, each, items, time, seller }) => ({ ...(isWholeStack(wholeOr(id)) ? stacksSold(db, name, visit, each, items) : { each, items }), time, seller })).filter(({ items }) => items !== 0);
}

/**
 * The price and the number of the stacks of throwing stars in a stored sale. One that an older LeafPeek stored can have the price of a single star, and can be a stack that only held fewer stars than before. A stack that was sold is a
 * sold row of the visit, so there are no more than those: than all of them at its price, or, by the price of a single star, than those that held as many stars, since the others have a sale of their own.
 */
function stacksSold(db: Asked, name: string, visit: number, each: number, items: number): { readonly each: number; readonly items: number } {
  const { rows } = readable<{ price: number; bundle: number; rows: number }>(db, { price: isNumber, bundle: isNumber, rows: isWhole },
    "select l.price, l.per_bundle as bundle, l.rows from item i cross join offer l on l.item = i.id where i.name = ? and l.visit = ? and l.sold = 1 order by l.n", [name, visit]);
  const whole = rows.filter(({ price }) => price === each), its = whole.length > 0 ? whole : rows.filter(({ price, bundle }) => price / bundle === each), price = its[0]?.price ?? each;
  return { each: price, items: Math.min(items, its.filter((row) => row.price === price).reduce((sum, row) => sum + row.rows, 0)) };
}
