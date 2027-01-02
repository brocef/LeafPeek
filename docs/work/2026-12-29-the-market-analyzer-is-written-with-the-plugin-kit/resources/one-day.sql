-- One day of visits becomes sums and goes, as tried on 1 January 2027. ?1: the day (UTC). One transaction; no statement needs the answer of another.
-- Not in this trial: prices for a spot, shops whose seller did not read, and bringing own_price, item and the worlds up to date.
-- 1 offers: one price for each shop, its lowest
insert into day_offer
with o as (select l.item, v.seller, s.world, l.rows, l.rows*l.count*l.per_bundle as pieces, case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end as each
  from visit v join offer l on l.visit=v.id join item i on i.id=l.item join seller s on s.id=v.seller where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and l.sold=0 and l.rows>0),
 p as (select item, world, seller, min(each) as each, sum(rows) as rows, sum(pieces) as pieces from o group by 1,2,3),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world) as n from p window w as (partition by item, world order by each))
select item, coalesce(world,0), ?1, n, sum(rows), sum(pieces), min(each), max(case when at=(n-1)/4+1 then each end), avg(case when at in ((n+1)/2, n/2+1) then each end), max(case when at=(3*(n-1)+2)/4+1 then each end) from r group by item, world;
-- 2 what sold. Of each shop, item and price: the most sold rows that one visit of the day showed, less the most that one of its visits in the 7 days after shows.
--   So a row that stands there for days counts once, on the last of them: 2 rows and then 1 are 1 and 1, and 1 and then 2 are 0 and 2. `pieces` are of noticed sales alone.
--   A noticed sale counts only as far as no sold row of that shop and price shows it, on that day or in the 7 days after: that row counts on its own last day
insert into day_sale
with each_visit as (select l.item, v.seller, l.price, l.per_bundle, case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end as each, v.id, v.seen, sum(l.rows) as rows
   from visit v join offer l on l.visit=v.id join item i on i.id=l.item where v.seen>=?1*86400.0 and v.seen<(?1+9)*86400.0 and l.sold=1 and l.rows>0 group by 1,2,3,4,5,6),
 seen as (select item, seller, price, per_bundle, max(rows) as rows, max(seen) as last from each_visit where seen<(?1+1)*86400.0 group by 1,2,3,4),
 left_over as (select a.*, a.rows-coalesce((select max(b.rows) from each_visit b where b.item=a.item and b.seller=a.seller and b.price=a.price and b.per_bundle=a.per_bundle and b.seen>=(?1+1)*86400.0 and b.seen<=a.last+7*86400.0),0) as more from seen a),
 e as (select a.item, a.seller, case when i.number between 2070000 and 2079999 then a.price*1.0 else a.price*1.0/a.per_bundle end as each, a.more as rows, 0 as sales, 0 as pieces from left_over a join item i on i.id=a.item where a.more>0
   union all select n.item, n.seller, n.each, 0, max(n.sales-coalesce((select max(b.rows) from each_visit b where b.item=n.item and b.seller=n.seller and b.each=n.each and b.seen<=n.last+7*86400.0),0),0), n.pieces
     from (select t.item, v.seller, t.each, count(*) as sales, sum(t.pieces) as pieces, max(v.seen) as last from sale t join visit v on v.id=t.visit where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 group by 1,2,3) n),
 d as (select e.item, s.world, e.seller, e.each, sum(e.rows)+sum(e.sales) as rows, sum(e.pieces) as pieces from e join seller s on s.id=e.seller group by 1,2,3,4),
 q as (select *, row_number() over (partition by item, world, seller order by each) as at, count(*) over (partition by item, world, seller) as n from d),
 p as (select item, world, seller, avg(case when at in ((n+1)/2, n/2+1) then each end) as each, sum(rows) as rows, sum(pieces) as pieces from q group by 1,2,3),
 r as (select *, row_number() over (partition by item, world order by each) as at, count(*) over (partition by item, world) as n from p)
select item, coalesce(world,0), ?1, n, sum(rows), sum(pieces), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world;
-- 3 equipment by all its numbers; of sold pieces the same count as above
insert into day_piece
with each_visit as (select k.item, v.seller, t.totals as stats, k.left, k.sold, k.price, k.per_bundle, v.id, v.seen, count(*) as rows from visit v join looked k on k.visit=v.id join stats t on t.id=k.stats
   where v.seen>=?1*86400.0 and v.seen<(?1+9)*86400.0 and k.ended is null group by 1,2,3,4,5,6,7,8),
 seen as (select item, seller, stats, left, sold, price, per_bundle, max(rows) as rows, max(seen) as last from each_visit where seen<(?1+1)*86400.0 group by 1,2,3,4,5,6,7),
 o as (select a.*, a.rows-case when a.sold=0 then 0 else coalesce((select max(b.rows) from each_visit b where b.sold=1 and b.item=a.item and b.seller=a.seller and b.stats=a.stats and b.left=a.left and b.price=a.price and b.per_bundle=a.per_bundle and b.seen>=(?1+1)*86400.0 and b.seen<=a.last+7*86400.0),0) end as more from seen a),
 p as (select o.item, s.world, o.stats, o.left, o.sold, o.seller, min(o.price*1.0/o.per_bundle) as each, sum(o.more) as rows from o join seller s on s.id=o.seller where o.more>0 group by 1,2,3,4,5,6),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world, stats, left, sold) as n from p window w as (partition by item, world, stats, left, sold order by each))
select item, coalesce(world,0), stats, left, ?1, sold, n, sum(rows), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world, stats, left, sold;
-- 4 the totals that the panel tells. Both rows are made with the tables
update total set many=many+(select count(*) from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0) where what='visits';
update total set many=many+(select coalesce(sum(l.rows),0) from visit v join offer l on l.visit=v.id where l.rows>0 and v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0) where what='rows';
-- 5 the visits go
delete from offer where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from sale where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from looked where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from slot where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from place where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from counted where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0;
delete from seller where not exists (select 1 from visit where visit.seller=seller.id);
