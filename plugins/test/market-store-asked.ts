// Turns the questions of the book `market-store` into calls of the Market Analyzer's store, and its answers into the book's form. It is the counterpart of rust/market/src/proof/store.rs.
import type { Database } from "@leafpeek/plugin-kit";
import type { VisitRecord } from "../market_analyzer/visits.js";
import { comparedWith, knownWorlds, recordOf, shopOf } from "../market_analyzer/store/before.js";
import { type CheckedListing, type Listing, checkedListings, listingsOf, newestListings, ownHad, ownListings, unnamedOf } from "../market_analyzer/store/listings.js";
import { type Item, counts, identity, items, lastSeen, listingCount, newestWorld, worlds } from "../market_analyzer/store/names.js";
import { earlierOf, had } from "../market_analyzer/store/earlier.js";
import { type SoldPiece, noticedSales, soldPieces } from "../market_analyzer/store/sold-pieces.js";
import type { Fields, Playing } from "./market-book.js";
import { toldCheck, toldEarlier } from "./market-checks-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import type { Json } from "./market-listed-asked.js";
import { type Laid, comeOver, isOdd, oldStore } from "./market-new-form.js";
import { toldRecord } from "./market-visits-asked.js";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;

const toldItem = ({ name, id, category, seen, listings }: Item): Json => ({ name, id, category, seen, listings });

const toldListing = ({ name, id, category, price, perBundle, count, sold, rows, was, visit, seller, title, server, channel, map, time, own, each }: Listing): Record<string, Json> =>
  ({ name, id, category, price, per_bundle: perBundle, count, sold, rows, was, visit, seller: seller ?? "", title, server, channel, map, time, own, each });
const toldChecked = ({ checks, alike, ...row }: CheckedListing): Json => ({ ...toldListing(row), checks: checks.map(({ check, slot }) => [toldCheck(check), slot]), alike });

const toldSold = ({ visit, time, seller, server, title, channel, map, own, price, perBundle, each, rows, check }: SoldPiece): Json =>
  ({ visit, time, seller, server, title, channel, map, own, price, per_bundle: perBundle, each, rows, check: toldCheck(check) });

/** The record that a visit is compared with, asked for a visit that the book describes. */
function previous(db: Database, { seller, server, number }: { seller: string; server: string | null; number: number | null }): VisitRecord | null {
  const shop = shopOf(db, { seller, server }), found = shop && comparedWith(db, shop, number);
  return found === null ? null : recordOf(db, found);
}

/** What answers each question, by its name in the book. */
export const ASKED: Readonly<Record<string, (db: Database, given: Given, now: number) => Json>> = {
  worlds_of: (db, { seller }) => knownWorlds(db, seller),
  worlds: (db) => worlds(db),
  newest_world: (db) => newestWorld(db),
  counts: (db) => { const { visits, rows } = counts(db); return [visits, rows]; },
  listing_count: (db) => listingCount(db),
  last_seen: (db) => lastSeen(db),
  items: (db, { since }) => items(db, since).map(toldItem),
  identity: (db, { name }) => { const { id, category } = identity(db, name); return [id, category]; },
  // Nobody but the book asks for all listings since then
  listings: (db, { name, since, newest, offset, world }) => (name !== null ? listingsOf(db, name, since, world) : newest !== null ? newestListings(db, newest, offset) : newestListings(db, listingCount(db), 0).filter(({ time }) => time >= since)).map(toldListing),
  checked_listings: (db, { name, since, world }) => checkedListings(db, name, since, world).map(toldChecked),
  unnamed_of: (db, { name, since, world }) => unnamedOf(db, name, since, world).map(toldListing),
  own_listings: (db, { name, world }) => { const its = ownListings(db, name, world); return its && [its.seen, its.rows.map(({ price, perBundle, sold, category, id }) => [price, perBundle, sold, category, id])]; },
  own_had: (db, { name, world }) => ownHad(db, name, world),
  sold: (db, { name, since, world }, now) => soldPieces(db, name, since, world, now).map(toldSold),
  sales: (db, { name, since, world }) => noticedSales(db, name, since, world).map(({ each, items: many, time, seller }) => ({ each, items: many, time, seller })),
  earlier: (db, { visit }) => earlierOf(db, { ...visit, server: visit.server ?? null }, visit.number ?? Infinity).map(toldEarlier),
  _had: (db, { seller, name }) => had(db, seller, name),
  previous: (db, { visit }) => toldRecord(previous(db, visit)),
};

/** Empties a store that has the new tables. */
export function emptied(db: Database): void {
  const names = db.ask<{ name: string }>("select name from sqlite_schema where type = 'table' and name <> 'total'").map(({ name }) => name);
  db.whole(() => { for (const name of names) db.change(`delete from ${name}`); });
}

/** The same rows without those that hold a number which the kit refuses. Their visits stay, or a number would be missing, and that says that a visit was summed up. */
const withoutOdd = (rows: Laid["rows"]): Laid["rows"] => Object.fromEntries(Object.entries(rows).map(([table, its]) => {
  const sound = its.filter((row) => !row.some(isOdd));
  if (table === "visits" && sound.length < its.length) throw new Error("a visit's own row has a number that the kit refuses");
  return [table, sound];
}));

/**
 * A run of `market-store`. `rows` names old rows by numbers that the new tables do not have: so the old store is changed, and comes over anew before the next question. `wrote` says which records are this run's own, and here nothing
 * asks that.
 *
 * @param db has the tables. What is in them goes
 * @param came is told each time that a store comes over
 */
export function storeRun(db: Database, head: Fields, came: () => void = () => undefined): Playing {
  const { schema, rows } = head.database as Laid, laid = { ...rows };
  let isNew = true;
  const comes = (): void => {
    emptied(db);
    const old = oldStore({ schema, rows: withoutOdd(laid) });
    try { comeOver(old, db, { items: LEAFPEEK.items }); } finally { old.close(); }
    isNew = false;
    came();
  };
  return {
    step(line) {
      if (line.rows) {
        for (const [table, { gone = [], new: fresh = [] }] of Object.entries(line.rows as Record<string, { gone?: unknown[][]; new?: unknown[][] }>)) {
          const went = new Set(gone.map(([number]) => number));
          laid[table] = [...(laid[table] ?? []).filter(([number]) => !went.has(number)), ...fresh];
        }
        isNew = true;
        return null;
      }
      if (line.wrote) return null;
      const answer = ASKED[String(line.ask)];
      if (!answer) throw new Error(`nobody knows how to answer ${String(line.ask)}`);
      if (isNew) comes();
      return answer(db, line.given, Number(line.at));
    },
  };
}
