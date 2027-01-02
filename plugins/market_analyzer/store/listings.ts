// What shops had for sale and as sold: the rows that prices are made from, and that the page lists. After rust/market/src/store/reading.rs and store/unnamed.rs.
//
// Only whole visits have rows. Where the visits that follow could be summed up already, only the player's own last price is kept beside them (`own_price` in tables.ts).
import type { Check } from "../checks.js";
import { compareTexts } from "../ordered.js";
import { pricedAs } from "../stacks.js";
import { type Asked, isNumber, isText, isWhole, readable } from "./before.js";
import { CHECK, CHECK_SHAPE, type StoredCheck, checkFrom } from "./looked.js";
import { SOUND_ROWS, soundTime } from "./names.js";

/** A row of a shop as a visit recorded it, with its visit. What a damaged record has in place of a field that only is shown, is null. */
export interface Listing {
  readonly name: string;
  readonly id: number | null;
  readonly category: string | null;
  readonly price: number;
  readonly perBundle: number;
  readonly count: number | null;
  readonly sold: boolean;
  /** How many such rows one picture showed. */
  readonly rows: number;
  /** What the same shop asked for one before, where that was another price. */
  readonly was: number | null;
  /** The visit's number; below 0 that of a look (`unnamedOf`), so that neither is taken for the other. */
  readonly visit: number;
  /** null where the seller's name did not read. */
  readonly seller: string | null;
  readonly title: string | null;
  readonly server: string | null;
  readonly channel: number | null;
  readonly map: string | null;
  /** When the shop was last seen in that visit. */
  readonly time: number;
  /** Whether it is the player's own shop; null: not known. */
  readonly own: boolean | null;
  /** The price for one. */
  readonly each: number;
}

/** A listing with what was read of its pieces under the mouse. */
export interface CheckedListing extends Listing {
  readonly checks: readonly { readonly check: Check; /** The number of its slot; null where that is not certain. */ readonly slot: number | null }[];
  /** How many such rows the visit saw, on all pages, where `rows` is the most that one picture showed. Of rows for sale it leaves out those that sold during the visit: 0 when none is left. */
  readonly alike: number;
}

/** A row of the player's own shop. */
export interface OwnRow {
  readonly price: number;
  readonly perBundle: number;
  readonly sold: boolean;
  /** "" when not known. */
  readonly category: string;
  readonly id: number | null;
}

/** What a listing's rows are alike in: their visit, price and bundle, and whether they are sold. */
type Alike = Pick<Listing, "visit" | "price" | "perBundle" | "sold">;
const alikeText = ({ visit, price, perBundle, sold }: Alike): string => `${visit} ${price} ${perBundle} ${sold}`;

/** How many places of a shop's list, on all its pages, showed an item's rows, by the visit. */
export class InPlaces {
  readonly #many: ReadonlyMap<string, number>;
  constructor(many: Iterable<readonly [Alike, number]>) { this.#many = new Map([...many].map(([one, times]) => [alikeText(one), times])); }

  of(one: Alike): number { return this.#many.get(alikeText(one)) ?? 0; }

  /**
   * How many rows the visits of these listings saw, for each text that `by` gives. A picture shows one page, so where the places tell of more rows than any one picture showed, they count. Not in the player's own shop: its visit is cut
   * into parts, and a part can have a row at two places after another was taken out.
   */
  rows(listings: Iterable<Listing>, by: (row: Listing) => string): { readonly by: string; readonly visit: number; readonly rows: number }[] {
    const found = new Map<string, { by: string; visit: number; own: boolean; its: Map<string, { one: Listing; times: number }> }>();
    for (const row of listings) {
      const its = by(row), key = `${row.visit} ${its}`, text = alikeText(row);
      if (!found.has(key)) found.set(key, { by: its, visit: row.visit, own: false, its: new Map() });
      const kept = found.get(key)!;
      kept.own = row.own === true;
      kept.its.set(text, { one: row, times: (kept.its.get(text)?.times ?? 0) + row.rows });
    }
    return [...found.values()].map(({ by: its, visit, own, its: rows }) => ({ by: its, visit, rows: [...rows.values()].reduce((sum, { one, times }) => sum + (own ? times : Math.max(this.of(one), times)), 0) }));
  }
}

export const anything = (value: unknown): value is unknown => value !== undefined;
export const textOr = (value: unknown): string | null => (isText(value) ? value : null);
const numberOr = (value: unknown): number | null => (isNumber(value) ? value : null);
export const wholeOr = (value: unknown): number | null => (isWhole(value) ? value : null);

/** A row without its price, bundle, number of rows or time is left out. The rest is only shown. */
const ROW_SHAPE = { name: isText, id: anything, category: anything, price: isNumber, per_bundle: isNumber, count: anything, sold: anything, rows: isWhole, was: anything, visit: isWhole, title: anything, world: anything, channel: anything, map: anything, time: isNumber, own: anything };
type StoredRow = { [Name in keyof typeof ROW_SHAPE]: (typeof ROW_SHAPE)[Name] extends (value: unknown) => value is infer Value ? Value : never };
const COLUMNS = "i.name, i.number as id, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows";

/** The world's name by its number. One whose name is damaged is not known. */
export const namesOfWorlds = (db: Asked): ReadonlyMap<unknown, string> => new Map(readable<{ id: number; name: string }>(db, { id: isWhole, name: isText }, "select id, name from world").rows.map(({ id, name }) => [id, name]));

/** The world that the visit `v` counts for, as in the view `counts` (tables.ts). */
const COUNTS_FOR = "coalesce(v.world, (select case count(*) when 0 then 0 when 1 then min(s.world) else -1 end from seller_world s where s.seller = v.seller))";
/** The world whose prices are asked, as its number. null: all worlds. One that the store does not know has the number of none. */
export const numberOf = (db: Asked, world: string | null): number | null => (world === null ? null : db.ask<{ id: number }>("select id from world where name = ?", [world])[0]?.id ?? -2);
/** Whether the visit `v` counts for the prices of that world. It does too where its seller was never seen in a known one (worlds.ts, `within`). */
export const within = (world: string): string => `(${world} is null or ${COUNTS_FOR} in (0, ${world}))`;

function listingsFrom(db: Asked, rows: readonly (StoredRow & { readonly seller: string | null })[]): Listing[] {
  const worlds = rows.length > 0 ? namesOfWorlds(db) : new Map<unknown, string>();
  return rows.flatMap((row): Listing[] => {
    const id = wholeOr(row.id), each = row.price / pricedAs(id, row.per_bundle);
    if (!Number.isFinite(each)) return []; // bundles of 0
    return [{
      name: row.name, id, category: textOr(row.category), price: row.price, perBundle: row.per_bundle, count: numberOr(row.count), sold: row.sold !== null && row.sold !== 0 && row.sold !== "", rows: row.rows, was: numberOr(row.was),
      visit: row.visit, seller: row.seller, title: textOr(row.title), server: worlds.get(row.world) ?? null, channel: wholeOr(row.channel), map: textOr(row.map), time: row.time, own: row.own === null ? null : row.own !== 0, each,
    }];
  });
}

const OF_VISIT = `${COLUMNS}, l.was, v.id as visit, s.name as seller, v.title, v.world, v.channel, v.map, v.seen as time, v.own`;
/** The newest first, and of two visits that were last seen at one moment the older one. */
const NEWEST_FIRST = "order by v.seen desc, v.id, l.n";

/** The listings of an item since then, newest first. `world`: only those that count for its prices. */
export const listingsOf = (db: Asked, name: string, since: number, world: string | null): Listing[] =>
  // Only the visits from the first one seen since then on, by their numbers: none seen since then has a lower one, whatever the clock did
  listingsFrom(db, readable<StoredRow & { seller: string }>(db, { ...ROW_SHAPE, seller: isText }, `select ${OF_VISIT} from item i cross join offer l on l.item = i.id cross join visit v on v.id = l.visit cross join seller s on s.id = v.seller
    where i.name = ?1 and l.visit >= (select min(id) from visit where seen >= ?2) and v.seen >= ?2 and ${SOUND_ROWS} and ${within("?3")} ${NEWEST_FIRST}`, [name, since, numberOf(db, world)]).rows);

/** So many of the newest listings of all items, after the first `offset`. How many there are in all says `listingCount`. */
export const newestListings = (db: Asked, many: number, offset: number): Listing[] =>
  listingsFrom(db, readable<StoredRow & { seller: string }>(db, { ...ROW_SHAPE, seller: isText }, `select ${OF_VISIT}
    from (select l.item, l.visit, l.n from visit v cross join offer l on l.visit = v.id where v.seen >= 0 and ${SOUND_ROWS} ${NEWEST_FIRST} limit ?1 offset ?2) k
    cross join offer l on l.item = k.item and l.visit = k.visit and l.n = k.n cross join visit v on v.id = l.visit cross join item i on i.id = l.item cross join seller s on s.id = v.seller ${NEWEST_FIRST}`, [many, offset]).rows);

/** The rows of an item in the shops since then whose seller did not read, the newest first. `world`: only those that count for its prices, which is also one whose world nobody knew. */
export const unnamedOf = (db: Asked, name: string, since: number, world: string | null): Listing[] =>
  listingsFrom(db, readable<StoredRow>(db, ROW_SHAPE, `select ${COLUMNS}, null as was, -u.id as visit, u.title, u.world, u.channel, u.map, u.seen as time, 0 as own
    from item i cross join unnamed_offer l on l.item = i.id cross join unnamed u on u.id = l.unnamed
    where i.name = ?1 and u.seen >= ?2 and ${SOUND_ROWS} and (?3 is null or u.world is null or u.world = ?3) order by u.seen desc, u.id, l.n`, [name, since, numberOf(db, world)]).rows.map((row) => ({ ...row, seller: null })));

/** In how many places the visits since then showed an item's rows. Nothing where an older LeafPeek did not keep the places. */
export function inPlaces(db: Asked, name: string, since: number): InPlaces {
  const { rows } = readable<{ visit: number; price: number; per_bundle: number; sold: number; many: number }>(db, { visit: isWhole, price: isNumber, per_bundle: isNumber, sold: isWhole, many: isWhole },
    `select s.visit, s.price, s.per_bundle, s.sold, count(*) as many from item i cross join slot s on s.item = i.id cross join visit v on v.id = s.visit
     where i.name = ?1 and v.seen >= ?2 and exists (select 1 from item j cross join offer l on l.item = j.id and l.visit = s.visit where j.name = ?1) group by 1, 2, 3, 4`, [name, since]);
  return new InPlaces(rows.map(({ visit, price, per_bundle: perBundle, sold, many }) => [{ visit, price, perBundle, sold: sold !== 0 }, many]));
}

/** As `listingsOf`, each with what was read of its pieces and did not end. A check that is damaged is none: the listing then counts as not hovered. */
export function checkedListings(db: Asked, name: string, since: number, world: string | null): CheckedListing[] {
  const checks = new Map<string, CheckedListing["checks"][number][]>(), listed = new Map<string, number>();
  for (const row of readable<StoredCheck & { visit: number; slot: unknown }>(db, { ...CHECK_SHAPE, visit: isWhole, slot: anything }, `select ${CHECK}, c.visit, c.slot
    from item i cross join looked c on c.item = i.id cross join visit v on v.id = c.visit cross join stats t on t.id = c.stats
    where i.name = ?1 and v.seen >= ?2 and c.ended is null order by c.slot is null, c.slot, c.read, c.visit, c.n`, [name, since]).rows) {
    const check = checkFrom(row);
    if (!check) continue;
    const key = alikeText({ ...check, visit: row.visit }), its = checks.get(key) ?? [];
    checks.set(key, its);
    its.push({ check, slot: wholeOr(row.slot) });
  }
  const places = inPlaces(db, name, since), found = listingsOf(db, name, since, world);
  for (const row of found) listed.set(alikeText(row), (listed.get(alikeText(row)) ?? 0) + row.rows);
  return found.map((row) => {
    // Alike rows that differ in their count are two listings: the first has the checks
    const key = alikeText(row), its = checks.get(key) ?? [], times = listed.get(key);
    checks.delete(key);
    listed.delete(key);
    if (times === undefined) return { ...row, checks: its, alike: row.rows };
    // A row that sold while the shop was open is listed for sale too
    const others = times - row.rows, gone = row.sold ? 0 : places.of({ ...row, sold: true });
    return { ...row, checks: its, alike: Math.max(times - gone, places.of(row), its.length + others) - others };
  });
}

/**
 * The rows of an item in the newest record of the player's own shop that lists it, and when that record was last seen. null when none does. Rows for the shop's place (spot-price.ts) are passed over, and so is a record that has no other.
 *
 * The newest may be summed up already. Then its rows are kept beside the visits.
 */
export function ownListings(db: Asked, name: string, world: string | null): { readonly seen: number; readonly rows: readonly OwnRow[] } | null {
  interface Own { id: unknown; category: unknown; price: number; per_bundle: number; sold: unknown; visit: number; seen: number; n: number; spot: unknown }
  const shape = { id: anything, category: anything, price: isNumber, per_bundle: isNumber, sold: anything, visit: isWhole, seen: isNumber, n: isWhole, spot: anything }, number = numberOf(db, world);
  const ask = (sql: string): readonly Own[] => readable<Own>(db, shape, `select i.number as id, i.category, l.price, l.per_bundle, l.sold, l.visit, l.n, ${sql}`, [name, number]).rows;
  const rows = [
    ...ask(`v.seen, i.spot from item i cross join offer l on l.item = i.id cross join visit v on v.id = l.visit where i.name = ?1 and v.own = 1 and ${within("?2")}`),
    ...ask("l.seen, null as spot from item i cross join own_price l on l.item = i.id where i.name = ?1 and l.spot = 0 and (?2 is null or l.world in (0, ?2))"),
  ].filter(({ id, price, per_bundle: bundle, spot }) => { const each = price / pricedAs(wholeOr(id), bundle); return Number.isFinite(each) && !(isNumber(spot) && each >= spot); })
    .sort((one, other) => other.seen - one.seen || other.visit - one.visit || one.n - other.n || compareTexts(String(one.category), String(other.category)));
  const [newest] = rows;
  return newest ? {
    seen: newest.seen,
    rows: rows.filter(({ visit }) => visit === newest.visit).map(({ id, category, price, per_bundle: perBundle, sold }) => ({ price, perBundle, sold: sold !== null && sold !== 0, category: textOr(category) ?? "", id: wholeOr(id) })),
  } : null;
}

/** Whether the player's own shop had the item at all, for whatever price. */
export const ownHad = (db: Asked, name: string, world: string | null): boolean =>
  db.ask<{ had: number }>(`select exists (select 1 from item i cross join offer l on l.item = i.id cross join visit v on v.id = l.visit where i.name = ?1 and v.own = 1 and ${within("?2")})
    or exists (select 1 from item i cross join own_price l on l.item = i.id where i.name = ?1 and (?2 is null or l.world in (0, ?2))) as had`, [name, numberOf(db, world)])[0]!.had === 1;
