// Shop visits that are over for long are summed up, one day at a time: what is left of a day is a row for each item and world, without the sellers. Sections 3 and 5 of the spec of the work item "The Market Analyzer is written with
// the plugin kit". Market values are never made from these sums: they look back 30 days at most, and visits are whole for 40.
//
// A mistake here shows as a wrong price months later. `node tools/market-year.mjs` compares all prices of a made-up year before and after (CONTRIBUTING.md, "A year of the Market Analyzer's records").
import type { Database } from "@leafpeek/plugin-kit";

const DAY = 86_400;
/** So many dates with visits have to be there before anything is summed up, and the age of a visit counts from that one at the latest: a clock that is a year ahead on one date or two sums up nothing before its time. */
const DATES = 3;
/** For so many days visits are always kept whole: the least that the setting allows. */
const LEAST = 40;
/** So many seconds the opening of one shop can differ between two visits that tell of it. */
const SAME_OPENING = 5;

/** In which day (UTC, counted from 1970) a moment lies. */
export const dayOf = (seconds: number): number => Math.floor(seconds / DAY);
/** The same of `seen`: `cast` alone cuts towards 0, so a visit from before 1970 would be due on a day that does not have it, at every start for good. */
const ITS_DAY = "cast(seen / 86400 as integer) - (seen < cast(seen / 86400 as integer) * 86400.0)";

/** What is seen on the day ?1, and what is seen after it. Written so that SQLite finds it by the index on `seen`. */
const onDay = (table: string): string => `${table}.seen >= ?1 * 86400.0 and ${table}.seen < (?1 + 1) * 86400.0`;
const later = (table: string): string => `${table}.seen >= (?1 + 1) * 86400.0`;
/** The price for one: of throwing stars that of the stack, whatever its bundle says (stacks.ts). */
const each = (row: string): string => `case when i.number between 2070000 and 2079999 then ${row}.price * 1.0 else ${row}.price * 1.0 / ${row}.per_bundle end`;
/** Whether two worlds can be the same. 0 is one that is not known, and fits every one. A visit whose world can be one of several (-1) has to be left out before: it counts for no world. */
const fits = (one: string, other: string): string => `(${one} = ${other} or ${one} = 0 or ${other} = 0)`;
/** The middle one of `n` prices that are numbered by `at`, or the mean of the two in the middle. */
const MIDDLE = "avg(case when at in ((n + 1) / 2, n / 2 + 1) then each end)";

/** A visit of the day that is of the shop without a seller `u`. */
const ITS_SHOP = `${onDay("v")} and v.world >= 0 and ${fits("v.world", "coalesce(u.world, 0)")} and v.title = u.title and v.own is not 1`;
/** Another look of the day at the same shop without a seller, whose world was read, with the item of the row `l` in its row `b`. A look `u` whose world was not read gives way to it, or one shop would count twice: in that world, and in none. Where the title stood in two worlds it gives way too, as today it is no third shop beside them. */
const WITH_WORLD = `select 1 from unnamed k cross join unnamed_offer b on b.item = l.item and b.unnamed = k.id where u.world is null and ${onDay("k")} and k.title = u.title and k.world is not null and b.rows > 0`;

/**
 * Visits without a world whose seller was seen in several count in no sum (`world` is -1), as they count for no price of a world.
 *
 * What was for sale: one price for each shop, its lowest. A shop without a seller is its title, and gives way to a seller who had the item under that title in that world on that day. A row without a price for one, in bundles of 0, counts for nothing. Only the player's own shop takes no such look away, here and in
 * the other sums: others' shops can have its title, and a look is never of the own shop, since its rows come only from pictures with "BUY ITEM", the button that only another player's shop has.
 */
const OFFERS = `insert into day_offer
with o as (
    select l.item, v.world, v.seller as shop, l.rows, l.rows * l.count * l.per_bundle as pieces, ${each("l")} as each, i.spot
    from counts v cross join offer l on l.visit = v.id join item i on i.id = l.item
    where ${onDay("v")} and v.world >= 0 and l.sold = 0 and l.rows > 0
  union all
    select l.item, coalesce(u.world, 0), 'title ' || u.title, l.rows, l.rows * l.count * l.per_bundle, ${each("l")}, i.spot
    from unnamed u cross join unnamed_offer l on l.unnamed = u.id join item i on i.id = l.item
    where ${onDay("u")} and l.sold = 0 and l.rows > 0 and not exists (
      select 1 from counts v cross join offer b on b.item = l.item and b.visit = v.id
      where ${ITS_SHOP} and b.rows > 0) and not exists (${WITH_WORLD})),
  p as (select item, world, shop, min(each) as each, sum(rows) as rows, sum(pieces) as pieces from o where each is not null and (spot is null or each < spot) group by item, world, shop),
  r as (select *, row_number() over (partition by item, world order by each) as at, count(*) over (partition by item, world) as n from p)
select item, world, ?1, n, sum(rows), sum(pieces), min(each), max(case when at = (n - 1) / 4 + 1 then each end), ${MIDDLE}, max(case when at = (3 * (n - 1) + 2) / 4 + 1 then each end)
from r group by item, world`;

/** The most sold rows of a shop's item and price that one later visit shows, where `a` says which. */
const LATER_ROWS = (shop: string): string => `coalesce((select max(r) from (select sum(l.rows) as r from ${shop} and ${later("b")} and l.sold = 1 and l.price = a.price and l.per_bundle = a.per_bundle group by b.id)), 0)`;

/**
 * What sold. Of each shop, item and price: the most sold rows that one visit of the day showed, less the most that any later visit of the shop shows. So a row counts on the last day that saw it, and the sum is never higher than the most
 * that stood there at once.
 *
 * "Of the shop" is the same seller in the same world, or the same title in the same world where one of the two visits has no seller. A noticed sale counts as far as no sold row of that shop and price shows it, on that day or later. `pieces` are those of
 * noticed sales alone.
 */
const SALES = `insert into day_sale
with rows_of as (
    select l.item, v.seller, v.world, l.price, l.per_bundle, sum(l.rows) as rows from counts v cross join offer l on l.visit = v.id
    where ${onDay("v")} and v.world >= 0 and l.sold = 1 and l.rows > 0 group by v.id, l.item, l.price, l.per_bundle),
  seen as (select item, seller, world, price, per_bundle, max(rows) as rows from rows_of group by item, seller, world, price, per_bundle),
  looks as (select item, title, world, price, per_bundle, max(rows) as rows from (
      select l.item, u.title, coalesce(u.world, 0) as world, l.price, l.per_bundle, sum(l.rows) as rows from unnamed u cross join unnamed_offer l on l.unnamed = u.id
      where ${onDay("u")} and l.sold = 1 and l.rows > 0
        and not exists (select 1 from counts v cross join offer b on b.item = l.item and b.visit = v.id where ${ITS_SHOP} and b.sold = 1 and b.rows > 0)
        and not exists (select 1 from counts v cross join sale t on t.visit = v.id where ${ITS_SHOP} and t.item = l.item)
        and not exists (${WITH_WORLD} and b.sold = 1 and b.price = l.price and b.per_bundle = l.per_bundle)
      group by u.id, l.item, l.price, l.per_bundle) group by item, title, world, price, per_bundle),
  later_looks as materialized (
    select l.item, b.title, coalesce(b.world, 0) as world, l.price, l.per_bundle, sum(l.rows) as rows from unnamed b cross join unnamed_offer l on l.unnamed = b.id
    where ${later("b")} and l.sold = 1 and l.rows > 0 group by b.id, l.item, l.price, l.per_bundle),
  titles as materialized (select distinct v.seller, v.world, v.title from counts v where ${onDay("v")} and v.world >= 0 and v.own is not 1 and v.title is not null),
  without as materialized (
    select t.seller, t.world, k.item, k.price, k.per_bundle, max(k.rows) as rows from later_looks k join titles t on t.title = k.title and ${fits("k.world", "t.world")}
    group by t.seller, t.world, k.item, k.price, k.per_bundle),
  left_over as materialized (
      select a.item, a.seller as shop, a.world, a.price, a.per_bundle, a.rows - max(
        ${LATER_ROWS("counts b cross join offer l on l.item = a.item and l.visit = b.id where b.seller = a.seller and b.world = a.world")},
        coalesce((select rows from without w where w.seller = a.seller and w.world = a.world and w.item = a.item and w.price = a.price and w.per_bundle = a.per_bundle), 0)) as more from seen a
    union all
      select a.item, 'title ' || a.title, a.world, a.price, a.per_bundle, a.rows - max(
        ${LATER_ROWS(`counts b cross join offer l on l.item = a.item and l.visit = b.id where b.title = a.title and b.world >= 0 and ${fits("b.world", "a.world")} and b.own is not 1`)},
        coalesce((select max(k.rows) from later_looks k where k.title = a.title and ${fits("k.world", "a.world")} and k.item = a.item and k.price = a.price and k.per_bundle = a.per_bundle), 0)) from looks a),
  noticed as (
    select t.item, v.seller, v.world, t.each, count(*) as sales, sum(t.pieces) as pieces from counts v cross join sale t on t.visit = v.id
    where ${onDay("v")} and v.world >= 0 group by t.item, v.seller, v.world, t.each),
  e as (
      select a.item, a.shop, a.world, ${each("a")} as each, a.more as rows, 0 as pieces from left_over a join item i on i.id = a.item where a.more > 0
    union all
      select n.item, n.seller, n.world, n.each, max(0, n.sales - max(
        coalesce((select max(r) from (
          select sum(l.rows) as r from counts b cross join offer l on l.item = n.item and l.visit = b.id join item i on i.id = l.item
          where b.seller = n.seller and b.seen >= ?1 * 86400.0 and b.world = n.world and l.sold = 1 and ${each("l")} = n.each group by b.id)), 0),
        coalesce((select max(w.rows) from without w join item i on i.id = w.item where w.seller = n.seller and w.world = n.world and w.item = n.item and ${each("w")} = n.each), 0))), n.pieces from noticed n),
  d as (select e.item, e.world, e.shop, e.each, sum(e.rows) as rows, sum(e.pieces) as pieces from e join item i on i.id = e.item where e.each is not null and (i.spot is null or e.each < i.spot) group by e.item, e.world, e.shop, e.each),
  q as (select *, row_number() over (partition by item, world, shop order by each) as at, count(*) over (partition by item, world, shop) as n from d),
  p as (select item, world, shop, ${MIDDLE} as each, sum(rows) as rows, sum(pieces) as pieces from q group by item, world, shop),
  r as (select *, row_number() over (partition by item, world order by each) as at, count(*) over (partition by item, world) as n from p)
select item, world, ?1, n, sum(rows), sum(pieces), min(each), ${MIDDLE}, max(each) from r group by item, world`;

/** Equipment by all its numbers. None of its prices is one for a spot (spot-price.ts). Of sold pieces the same count as above. */
const PIECES = `insert into day_piece
with rows_of as (
    select k.item, v.seller, v.world, t.totals as stats, k.left, k.sold, k.price, k.per_bundle, count(*) as rows from counts v cross join looked k on k.visit = v.id join stats t on t.id = k.stats
    where ${onDay("v")} and v.world >= 0 and k.ended is null group by v.id, k.item, t.totals, k.left, k.sold, k.price, k.per_bundle),
  seen as (select item, seller, world, stats, left, sold, price, per_bundle, max(rows) as rows from rows_of group by item, seller, world, stats, left, sold, price, per_bundle),
  o as materialized (select a.*, a.rows - case when a.sold = 0 then 0 else coalesce((select max(r) from (
      select count(*) as r from counts b cross join looked k on k.item = a.item and k.visit = b.id join stats t on t.id = k.stats
      where b.seller = a.seller and ${later("b")} and b.world = a.world and k.sold = 1 and k.ended is null and t.totals = a.stats and k.left = a.left and k.price = a.price and k.per_bundle = a.per_bundle
      group by b.id)), 0) end as more from seen a),
  p as (select item, world, stats, left, sold, seller, min(price * 1.0 / per_bundle) as each, sum(more) as rows from o where more > 0 and price * 1.0 / per_bundle is not null group by item, world, stats, left, sold, seller),
  r as (select *, row_number() over (partition by item, world, stats, left, sold order by each) as at, count(*) over (partition by item, world, stats, left, sold) as n from p)
select item, world, stats, left, ?1, sold, n, sum(rows), min(each), ${MIDDLE}, max(each) from r group by item, world, stats, left, sold`;

/** The statements that make the day's sums. */
const SUMS: readonly string[] = [OFFERS, SALES, PIECES];

/** The visits of the day, and those of shops without a seller. */
const ITS_VISITS = `(select id from visit where ${onDay("visit")})`, ITS_LOOKS = `(select id from unnamed where ${onDay("unnamed")})`;
const counts = (what: string, many: string): string => `update total set many = many + (select ${many} from visit v${what === "visits" ? "" : ` cross join ${what === "sales" ? "sale" : "offer"} l on l.visit = v.id`} where ${onDay("v")}) where what = '${what}'`;

/** What outlives the visits: the player's own last prices, each item's first and last sight, the worlds, and how much there was. */
const OUTLIVES: readonly string[] = [
  `insert or replace into own_price
    select item, world, spot, id, n, seen, price, per_bundle, sold from (select *, rank() over (partition by item, world, spot order by seen desc, id desc) as at from (
      select l.item, v.world, v.id, v.seen, l.n, l.price, l.per_bundle, l.sold, coalesce(l.price * 1.0 / l.per_bundle >= i.spot, 0) as spot
      from counts v cross join offer l on l.visit = v.id join item i on i.id = l.item where ${onDay("v")} and v.own = 1)) where at = 1`,
  "delete from own_price where exists (select 1 from own_price b where b.item = own_price.item and b.world = own_price.world and b.spot = own_price.spot and (b.seen, b.visit) > (own_price.seen, own_price.visit))",
  `update item set first = min(ifnull(item.first, d.first), d.first), seen = case when d.seen is null then item.seen else max(ifnull(item.seen, d.seen), d.seen) end from (
    select l.item, min(v.id * 1000 + l.n) as first, max(case when l.rows > 0 then v.seen end) as seen from visit v cross join offer l on l.visit = v.id where ${onDay("v")} group by l.item) d where d.item = item.id`,
  `update item set seen = max(ifnull(item.seen, d.seen), d.seen) from (
    select l.item, max(u.seen) as seen from unnamed u cross join unnamed_offer l on l.unnamed = u.id where ${onDay("u")} and l.rows > 0 group by l.item) d where d.item = item.id`,
  `update world set last = max(ifnull(last, d.visit), d.visit) from (select world, max(id) as visit from visit where ${onDay("visit")} and world is not null group by world) d where d.world = world.id`,
  counts("visits", "count(*)"),
  counts("offers", "count(*)"),
  counts("rows", "coalesce(sum(l.rows), 0)"),
  counts("sales", "count(*)"),
];

/** The places of the day's visits, which no sum reads, go before all else: the sums need room, and a store that is full has no other. Half of the file are such places. */
const ROOM: readonly string[] = ["slot", "place"].map((table) => `delete from ${table} where visit in ${ITS_VISITS}`);

/** The visits go, with all that belongs to them. */
const GOES: readonly string[] = [
  // An opening of the own shop that lies so far back is forgotten too, whatever visit tells of it: else its sales would be stored a second time. But not while a visit that waits tells of it: then all its visits are there still
  `delete from counted where opened < (?1 + 1) * 86400.0
    and not exists (select 1 from visit v join counted c on c.visit = v.id where v.seen < ?1 * 86400.0 and abs(c.opened - counted.opened) <= ${SAME_OPENING})`,
  ...["offer", "sale", "looked"].map((table) => `delete from ${table} where visit in ${ITS_VISITS}`),
  `delete from visit where ${onDay("visit")}`,
  `delete from unnamed_offer where unnamed in ${ITS_LOOKS}`,
  `delete from unnamed where ${onDay("unnamed")}`,
  "delete from seller where not exists (select 1 from visit where visit.seller = seller.id)",
  // The other sellers are written anew: SQLite leaves copies of moved rows in its pages, also where it overwrites what is deleted
  "create temp table kept as select id, name from seller",
  "delete from seller",
  "insert into seller select id, name from kept",
  "drop table kept",
  "delete from seller_world where not exists (select 1 from seller where seller.id = seller_world.seller)",
  "delete from stats where id not in (select stats from looked)",
];

/**
 * All days before `limit` that can go, the oldest first.
 *
 * A clock that was behind dates a visit too early, and it would go while a price still needs it. By the visits' numbers, the order in which they were written, this shows: a visit goes only when every visit written before it that is dated
 * from the limit on is old too. Until then its day waits, and does not hold up the days after it. So a visit can stay longer than it has to, and after one such evening none goes too early, unless the player was away before it: then nothing shows that the date is wrong. Looks without a seller have numbers of their own.
 *
 * @param now seconds since 1970. What is dated later says nothing
 */
export const daysBefore = (db: Pick<Database, "ask">, limit: number, now: number): number[] => {
  const its = (table: string): string => `select ${ITS_DAY} as day, max(id) > (select min(id) from ${table} where seen >= ?1 * 86400.0 and seen <= ?2) as waits from ${table} where seen < ?1 * 86400.0 group by 1`;
  return db.ask<{ day: number }>(`select day from (${its("visit")} union all ${its("unnamed")}) group by day having max(ifnull(waits, 0)) = 0 order by day`, [limit, now]).map((one) => one.day);
};

/**
 * The days that are to be summed up, the oldest first: those of which every moment is so many days old, but for those that wait (`daysBefore`). One has to be done before the next, or a sold row could count twice.
 *
 * @param now seconds since 1970, by the computer's clock
 * @param keep for how many days each visit is kept whole
 */
export function due(db: Pick<Database, "ask">, now: number, keep: number): number[] {
  const dates = db.ask<{ day: number }>(`select distinct ${ITS_DAY} as day from visit order by day desc limit ${DATES}`);
  return dates.length < DATES ? [] : daysBefore(db, Math.min(dayOf(now), dates.at(-1)!.day) - keep, now);
}

/**
 * Sums up a day, all of it or nothing.
 *
 * A wrong clock can date a visit into a day that is summed up already, or into one before such a day. Then the visits only go, and no sum is made: a sum does not know its shops any more, so nothing can be added to one, and sold rows that
 * a later day has counted would count twice. A later day stands in the way only if it was old enough to be summed up by today's clock: one that a clock ahead of its time summed up says nothing of the days before it.
 *
 * @param now seconds since 1970, by the computer's clock
 */
export function sumUp(db: Pick<Database, "ask" | "change" | "whole">, day: number, now: number): void {
  db.whole(() => {
    const hasSums = db.ask("select day from day_done where day = ?1 or (day > ?1 and day < ?2) limit 1", [day, dayOf(now) - LEAST]).length === 0;
    for (const one of [...ROOM, ...(hasSums ? SUMS : []), ...OUTLIVES, ...GOES]) db.change(one, one.includes("?1") ? [day] : []);
    if (hasSums) db.change("insert into day_done values (?)", [day]);
  });
}
