// The tables in which the Market Analyzer keeps its records, each statement by itself. What each table holds and why: section 2 of the spec of the work item "The Market Analyzer is written with the plugin kit".
//
// - A `day` is a whole day in UTC, counted from 1970.
// - A `world` is its number in the table of that name. In what was summed up 0 stands for "its seller was seen in none", and -1 for "in several".
// - What outlives the visits (`item.first`, `item.seen`, `world.last`, `own_price`, `total`) is written only when a day is summed up. Until then the visits say it, and an answer takes both.
import type { Database } from "@leafpeek/plugin-kit";

/** The number of this form, which the file has as its `user_version`. */
export const VERSION = 2;

export const TABLES: readonly string[] = [
  // Each item once. `first`: the visit and the place of its first record, visit * 1000 + n, by which one of several items with a name is shown; null for one that only shops without a seller had, where the lowest id is the first.
  // `spot`: from this price for one on, an offer is for the shop's place (spot-price.ts)
  "create table item(id integer primary key, name text not null, number integer, category text, first integer, seen real, spot real)",
  "create unique index item_by_name on item(name, ifnull(number, -1), ifnull(category, '-'))",
  // `last`: the highest number of a visit that had it; null for a world that only shops without a seller had
  "create table world(id integer primary key, name text not null unique, last integer)",
  "create table seller(id integer primary key, name text not null unique)",
  // Every world in which the seller was seen, written with each visit that has one
  "create table seller_world(seller integer, world integer, primary key(seller, world)) without rowid",
  // `autoincrement`: no number is given a second time, also when the visit with the highest one was summed up. By the numbers it is known which of two visits was written later, and that one between them is gone (before.ts)
  // `last`, `reads`, `certain`: the last place in sight, how many were read, and whether each one's number is certain
  `create table visit(id integer primary key autoincrement, seller integer not null, world integer, channel integer, map text, title text, started real not null, seen real not null, finished integer not null, own integer, pages integer, last integer,
    reads integer, certain integer)`,
  // Ordered by item, since a shop that opens asks for everything about some 20 items. `n`: the row's place among those of its visit
  "create table offer(item integer, visit integer, n integer, price integer, per_bundle integer, count integer, sold integer, rows integer, was real, primary key(item, visit, n)) without rowid",
  "create table sale(item integer, time real, visit integer, n integer, each real, pieces integer, primary key(item, time, visit, n)) without rowid",
  // What was read of equipment. `stats`: with what scrolls added; `totals`: the numbers alone, by which day_piece goes
  "create table stats(id integer primary key, text text not null unique, totals integer)",
  "create table totals(id integer primary key, text text not null unique)",
  `create table looked(item integer, visit integer, n integer, price integer, per_bundle integer, stats integer, left integer, improved integer, gender text, type text, read real, ended real, sold integer, slot integer,
    primary key(item, visit, n)) without rowid`,
  // The places in a shop's list
  "create table slot(visit integer, slot integer, item integer, certain integer, price integer, per_bundle integer, count integer, sold integer, seen real, read real, primary key(visit, slot)) without rowid",
  "create table place(visit integer primary key, pages integer, shown text not null)",
  // What an own shop sold since it opened, and the own shops that are being stocked
  "create table counted(visit integer primary key, opened real not null, sold text not null)",
  "create table stocked(seller text not null, world text)",
  // Shops whose seller did not read
  "create table unnamed(id integer primary key autoincrement, world integer, channel integer, map text, title text not null, started real not null, seen real not null)",
  "create table unnamed_offer(item integer, unnamed integer, n integer, price integer, per_bundle integer, count integer, sold integer, rows integer, primary key(item, unnamed, n)) without rowid",
  // The player's own last prices. `spot`: 0 for the rows of the newest visit with a real price, 1 for those of the newest with a price for the spot
  `create table own_price(item integer, world integer, spot integer, visit integer, n integer, seen real, price integer, per_bundle integer, sold integer,
    primary key(item, world, spot, visit, n)) without rowid`,
  // The sums of a day. In day_piece `sold` is 1 for what sold
  `create table day_offer(item integer, world integer, day integer, shops integer, rows integer, pieces integer, lowest real, quarter real, middle real, upper real,
    primary key(item, world, day)) without rowid`,
  "create table day_sale(item integer, world integer, day integer, shops integer, rows integer, pieces integer, lowest real, middle real, highest real, primary key(item, world, day)) without rowid",
  `create table day_piece(item integer, world integer, stats integer, left integer, day integer, sold integer, shops integer, rows integer, lowest real, middle real, highest real,
    primary key(item, world, stats, left, day, sold)) without rowid`,
  "create table day_done(day integer primary key)",
  // How many visits, offers (records), rows and sales were summed up
  "create table total(what text primary key, many integer not null)",
  "insert into total values ('visits', 0), ('offers', 0), ('rows', 0), ('sales', 0)",
  // How far an old store has come over. `visits`, `offers`, `sales`: how many it has; `cut`: the moment before which visits come without their places, and are summed up next whatever the setting says;
  // `visit`, `unnamed`: the last ones that came; `done`: 1 once all of it is there
  "create table came(file text primary key, visits integer, offers integer, sales integer, cut real, visit integer, unnamed integer, done integer not null)",
  "create index offer_by_visit on offer(visit)",
  "create index sale_by_visit on sale(visit)",
  "create index looked_by_visit on looked(visit)",
  "create index slot_by_item on slot(item, visit)",
  "create index visit_by_seller on visit(seller, finished)",
  "create index visit_by_seen on visit(seen)",
  "create index visit_by_start on visit(started)",
  "create index unnamed_offer_by_look on unnamed_offer(unnamed)",
  "create index unnamed_by_seen on unnamed(seen)",
  // Each visit with the world that it counts for. One without a world counts for the only one in which its seller was seen. Nothing of that is written into the visit, so a second world counts at once
  `create view counts as select v.id, v.seller, v.seen, v.own, v.title,
    coalesce(v.world, (select case count(*) when 0 then 0 when 1 then min(s.world) else -1 end from seller_world s where s.seller = v.seller)) as world from visit v`,
  `pragma user_version = ${VERSION}`,
];

/** Makes all tables in an empty database, or none. */
export function makeTables(db: Pick<Database, "run" | "whole">): void {
  db.whole(() => { for (const one of TABLES) db.run(one); });
}
