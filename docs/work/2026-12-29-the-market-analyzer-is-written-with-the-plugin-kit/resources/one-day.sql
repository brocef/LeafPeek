-- One day of visits becomes sums and goes (spec, sections 3 and 5). ?1: the day (UTC). All in one transaction; no statement needs the answer of another.
-- Visits without a world whose seller was seen in several count in no sum, as they count for no price today.
-- 1 what was for sale: one price for each shop, its lowest. A shop without a seller is its title, and gives way to a seller who had the item under that title on that day
insert into day_offer
with o as (select l.item, v.world, v.seller as shop, l.rows, l.rows*l.count*l.per_bundle as pieces, case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end as each, i.spot
    from counts v cross join offer l on l.visit=v.id join item i on i.id=l.item where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.world>=0 and l.sold=0 and l.rows>0
  union all select l.item, coalesce(u.world,0), 'title '||u.title, l.rows, l.rows*l.count*l.per_bundle, case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end, i.spot
    from unnamed u cross join unnamed_offer l on l.unnamed=u.id join item i on i.id=l.item where u.seen>=?1*86400.0 and u.seen<(?1+1)*86400.0 and l.sold=0 and l.rows>0
      and not exists (select 1 from visit v cross join offer b on b.item=l.item and b.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.title=u.title and v.own is not 1 and b.rows>0)),
 p as (select item, world, shop, min(each) as each, sum(rows) as rows, sum(pieces) as pieces from o where spot is null or each<spot group by 1,2,3),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world) as n from p window w as (partition by item, world order by each))
select item, world, ?1, n, sum(rows), sum(pieces), min(each), max(case when at=(n-1)/4+1 then each end), avg(case when at in ((n+1)/2, n/2+1) then each end), max(case when at=(3*(n-1)+2)/4+1 then each end) from r group by item, world;
-- 2 what sold. Of each shop, item and price: the most sold rows that one visit of the day showed, less the most that any later visit of the shop shows. So a row counts on the last day that saw it,
--   and the sum is never higher than the most that stood there at once. "Of the shop" is the same seller in the same world, or the same title where one of the two has no seller.
--   A noticed sale counts as far as no sold row of that shop and price shows it, on that day or later. `pieces` are of noticed sales alone
insert into day_sale
with rows_of as (select l.item, v.seller, v.world, l.price, l.per_bundle, sum(l.rows) as rows
    from counts v cross join offer l on l.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.world>=0 and l.sold=1 and l.rows>0 group by v.id, l.item, l.price, l.per_bundle),
 seen as (select item, seller, world, price, per_bundle, max(rows) as rows from rows_of group by item, seller, world, price, per_bundle),
 looks as (select item, title, world, price, per_bundle, max(rows) as rows from (select l.item, u.title, coalesce(u.world,0) as world, l.price, l.per_bundle, sum(l.rows) as rows
    from unnamed u cross join unnamed_offer l on l.unnamed=u.id where u.seen>=?1*86400.0 and u.seen<(?1+1)*86400.0 and l.sold=1 and l.rows>0
      and not exists (select 1 from visit v cross join offer b on b.item=l.item and b.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.title=u.title and v.own is not 1 and b.sold=1 and b.rows>0)
      and not exists (select 1 from visit v cross join sale t on t.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.title=u.title and v.own is not 1 and t.item=l.item)
    group by u.id, l.item, l.price, l.per_bundle) group by 1,2,3,4,5),
 later_looks as materialized (select l.item, b.title, l.price, l.per_bundle, sum(l.rows) as rows from unnamed b cross join unnamed_offer l on l.unnamed=b.id where b.seen>=(?1+1)*86400.0 and l.sold=1 and l.rows>0 group by b.id, l.item, l.price, l.per_bundle),
 titles as materialized (select distinct v.seller, v.title from visit v where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.own is not 1 and v.title is not null),
 without as materialized (select t.seller, k.item, k.price, k.per_bundle, max(k.rows) as rows from later_looks k join titles t on t.title=k.title group by 1,2,3,4),
 left_over as materialized (
   select a.item, a.seller as shop, a.world, a.price, a.per_bundle, a.rows-max(
      coalesce((select max(r) from (select sum(l.rows) as r from counts b cross join offer l on l.item=a.item and l.visit=b.id where b.seller=a.seller and b.seen>=(?1+1)*86400.0 and b.world=a.world and l.sold=1 and l.price=a.price and l.per_bundle=a.per_bundle group by b.id)),0),
      coalesce((select rows from without w where w.seller=a.seller and w.item=a.item and w.price=a.price and w.per_bundle=a.per_bundle),0)) as more from seen a
   union all select a.item, 'title '||a.title, a.world, a.price, a.per_bundle, a.rows-max(
      coalesce((select max(r) from (select sum(l.rows) as r from visit b cross join offer l on l.item=a.item and l.visit=b.id where b.title=a.title and b.own is not 1 and b.seen>=(?1+1)*86400.0 and l.sold=1 and l.price=a.price and l.per_bundle=a.per_bundle group by b.id)),0),
      coalesce((select max(k.rows) from later_looks k where k.title=a.title and k.item=a.item and k.price=a.price and k.per_bundle=a.per_bundle),0)) from looks a),
 noticed as (select t.item, v.seller, v.world, t.each, count(*) as sales, sum(t.pieces) as pieces from counts v cross join sale t on t.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.world>=0 group by t.item, v.seller, v.world, t.each),
 e as (select a.item, a.shop, a.world, case when i.number between 2070000 and 2079999 then a.price*1.0 else a.price*1.0/a.per_bundle end as each, a.more as rows, 0 as pieces from left_over a join item i on i.id=a.item where a.more>0
   union all select n.item, n.seller, n.world, n.each, max(0, n.sales-max(coalesce((select max(r) from (select sum(l.rows) as r from counts b cross join offer l on l.item=n.item and l.visit=b.id join item i on i.id=l.item
      where b.seller=n.seller and b.seen>=?1*86400.0 and b.world=n.world and l.sold=1 and case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end=n.each group by b.id)),0),
      coalesce((select max(w.rows) from without w join item i on i.id=w.item where w.seller=n.seller and w.item=n.item and case when i.number between 2070000 and 2079999 then w.price*1.0 else w.price*1.0/w.per_bundle end=n.each),0))), n.pieces from noticed n),
 d as (select e.item, e.world, e.shop, e.each, sum(e.rows) as rows, sum(e.pieces) as pieces from e join item i on i.id=e.item where i.spot is null or e.each<i.spot group by 1,2,3,4),
 q as (select *, row_number() over (partition by item, world, shop order by each) as at, count(*) over (partition by item, world, shop) as n from d),
 p as (select item, world, shop, avg(case when at in ((n+1)/2, n/2+1) then each end) as each, sum(rows) as rows, sum(pieces) as pieces from q group by 1,2,3),
 r as (select *, row_number() over (partition by item, world order by each) as at, count(*) over (partition by item, world) as n from p)
select item, world, ?1, n, sum(rows), sum(pieces), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world;
-- 3 equipment by all its numbers, of which no price is one for a spot (rust/market/src/spot_price.rs); of sold pieces the same count as above
insert into day_piece
with rows_of as (select k.item, v.seller, v.world, t.totals as stats, k.left, k.sold, k.price, k.per_bundle, count(*) as rows from counts v cross join looked k on k.visit=v.id join stats t on t.id=k.stats
    where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.world>=0 and k.ended is null group by v.id, k.item, t.totals, k.left, k.sold, k.price, k.per_bundle),
 seen as (select item, seller, world, stats, left, sold, price, per_bundle, max(rows) as rows from rows_of group by 1,2,3,4,5,6,7,8),
 o as materialized (select a.*, a.rows-case when a.sold=0 then 0 else coalesce((select max(r) from (select count(*) as r from counts b cross join looked k on k.item=a.item and k.visit=b.id join stats t on t.id=k.stats
      where b.seller=a.seller and b.seen>=(?1+1)*86400.0 and b.world=a.world and k.sold=1 and k.ended is null and t.totals=a.stats and k.left=a.left and k.price=a.price and k.per_bundle=a.per_bundle group by b.id)),0) end as more from seen a),
 p as (select item, world, stats, left, sold, seller, min(price*1.0/per_bundle) as each, sum(more) as rows from o where more>0 group by 1,2,3,4,5,6),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world, stats, left, sold) as n from p window w as (partition by item, world, stats, left, sold order by each))
select item, world, stats, left, ?1, sold, n, sum(rows), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world, stats, left, sold;
-- 4 what outlives the visits: the player's own prices, each item's first and last sight, the worlds, and how much there was
insert or replace into own_price
select item, world, spot, id, n, seen, price, per_bundle, sold from (select *, rank() over (partition by item, world, spot order by seen desc, id desc) as at from
 (select l.item, v.world, v.id, v.seen, l.n, l.price, l.per_bundle, l.sold, i.spot is not null and l.price*1.0/l.per_bundle>=i.spot as spot
  from counts v cross join offer l on l.visit=v.id join item i on i.id=l.item where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and v.own=1)) where at=1;
delete from own_price where exists (select 1 from own_price b where b.item=own_price.item and b.world=own_price.world and b.spot=own_price.spot and (b.seen, b.visit)>(own_price.seen, own_price.visit));
update item set first=min(ifnull(item.first, d.first), d.first), seen=case when d.seen is null then item.seen else max(ifnull(item.seen, d.seen), d.seen) end from
 (select l.item, min(v.id*1000+l.n) as first, max(case when l.rows>0 then v.seen end) as seen from visit v cross join offer l on l.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 group by l.item) d where d.item=item.id;
update item set seen=max(ifnull(item.seen, d.seen), d.seen) from
 (select l.item, max(u.seen) as seen from unnamed u cross join unnamed_offer l on l.unnamed=u.id where u.seen>=?1*86400.0 and u.seen<(?1+1)*86400.0 and l.rows>0 group by l.item) d where d.item=item.id;
update world set last=max(ifnull(last, d.visit), d.visit) from (select world, max(id) as visit from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0 and world is not null group by world) d where d.world=world.id;
update total set many=many+(select count(*) from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0) where what='visits';
update total set many=many+(select count(*) from visit v cross join offer l on l.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0) where what='offers';
update total set many=many+(select coalesce(sum(l.rows),0) from visit v cross join offer l on l.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0) where what='rows';
update total set many=many+(select count(*) from visit v cross join sale t on t.visit=v.id where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0) where what='sales';
-- 5 the visits go, with all that belongs to them. An opening of the own shop that lies so far back is forgotten too: else its sales would be stored a second time
delete from counted where opened<(?1+1)*86400.0;
delete from offer where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from sale where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from looked where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from slot where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from place where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0;
delete from unnamed_offer where unnamed in (select id from unnamed where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from unnamed where seen>=?1*86400.0 and seen<(?1+1)*86400.0;
delete from seller where not exists (select 1 from visit where visit.seller=seller.id);
-- the rest is written anew: SQLite leaves copies of moved rows in its pages, also where it overwrites what is deleted
create temp table kept as select id, name from seller;
delete from seller;
insert into seller select id, name from kept;
drop table kept;
delete from seller_world where not exists (select 1 from seller where seller.id=seller_world.seller);
delete from stats where id not in (select stats from looked);
-- a visit dated into a day that is done already goes by parts 4 and 5 alone
insert or ignore into day_done values (?1);
