-- One day of visits becomes sums and goes, as tried on 1 January 2027. ?1: the day (UTC). One transaction; no statement needs the answer of another.
-- Not in this trial: prices for a spot, shops whose seller did not read, and bringing own_price, item and the worlds up to date.
-- 1 offers: one price for each shop, its lowest
insert or ignore into day_offer
with o as (select l.item, v.seller, s.world, l.rows, l.rows*l.count*l.per_bundle as pieces, case when i.number between 2070000 and 2079999 then l.price*1.0 else l.price*1.0/l.per_bundle end as each
  from visit v join offer l on l.visit=v.id join item i on i.id=l.item join seller s on s.id=v.seller where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and l.sold=0 and l.rows>0),
 p as (select item, world, seller, min(each) as each, sum(rows) as rows, sum(pieces) as pieces from o group by 1,2,3),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world) as n from p window w as (partition by item, world order by each))
select item, coalesce(world,0), ?1, n, sum(rows), sum(pieces), min(each), max(case when at=(n-1)/4+1 then each end), avg(case when at in ((n+1)/2, n/2+1) then each end), max(case when at=(3*(n-1)+2)/4+1 then each end) from r group by item, world;
-- 2 what sold: a sold row on the last day on which its shop showed it, and the sales noticed
insert or ignore into day_sale
with seen as (select l.item, v.seller, s.world, l.price, l.per_bundle, max(l.rows) as rows, max(v.seen) as last from visit v join offer l on l.visit=v.id join seller s on s.id=v.seller
   where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and l.sold=1 and l.rows>0 group by 1,2,3,4,5),
 once as (select a.item, a.seller, a.world, case when i.number between 2070000 and 2079999 then a.price*1.0 else a.price*1.0/a.per_bundle end as each, a.rows, 0 as pieces from seen a join item i on i.id=a.item
   where not exists (select 1 from visit v join offer l on l.visit=v.id where v.seller=a.seller and v.seen>a.last and v.seen<=a.last+7*86400.0 and l.item=a.item and l.sold=1 and l.price=a.price and l.per_bundle=a.per_bundle)),
 e as (select * from once union all select t.item, v.seller, s.world, t.each, 0, t.pieces from sale t join visit v on v.id=t.visit join seller s on s.id=v.seller where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0),
 d as (select item, world, seller, each, max(max(rows),1) as rows, sum(pieces) as pieces from e group by 1,2,3,4),
 q as (select *, row_number() over (partition by item, world, seller order by each) as at, count(*) over (partition by item, world, seller) as n from d),
 p as (select item, world, seller, avg(case when at in ((n+1)/2, n/2+1) then each end) as each, sum(rows) as rows, sum(pieces) as pieces from q group by 1,2,3),
 r as (select *, row_number() over (partition by item, world order by each) as at, count(*) over (partition by item, world) as n from p)
select item, coalesce(world,0), ?1, n, sum(rows), sum(pieces), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world;
-- 3 equipment by all its numbers
insert or ignore into day_piece
with c as (select k.item, v.seller, s.world, t.totals as stats, k.stats as raw, k.left, k.sold, k.price*1.0/k.per_bundle as each, k.price, v.seen from visit v join looked k on k.visit=v.id join stats t on t.id=k.stats join seller s on s.id=v.seller
   where v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0 and k.ended is null),
 o as (select * from c a where a.sold=0 or not exists (select 1 from visit v join looked k on k.visit=v.id where v.seller=a.seller and v.seen>a.seen and v.seen<=a.seen+7*86400.0 and k.item=a.item and k.sold=1 and k.price=a.price and k.stats=a.raw and k.left=a.left)),
 p as (select item, world, stats, left, sold, seller, min(each) as each, count(*) as rows from o group by 1,2,3,4,5,6),
 r as (select *, row_number() over w as at, count(*) over (partition by item, world, stats, left, sold) as n from p window w as (partition by item, world, stats, left, sold order by each))
select item, coalesce(world,0), stats, left, ?1, sold, n, sum(rows), min(each), avg(case when at in ((n+1)/2, n/2+1) then each end), max(each) from r group by item, world, stats, left, sold;
-- 4 the totals that the panel tells
update total set many=many+(select count(*) from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0) where what='visits';
update total set many=many+(select count(*) from visit v join offer l on l.visit=v.id where l.rows>0 and v.seen>=?1*86400.0 and v.seen<(?1+1)*86400.0) where what='records';
-- 5 the visits go
delete from offer where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from sale where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from looked where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from slot where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from place where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from counted where visit in (select id from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0);
delete from visit where seen>=?1*86400.0 and seen<(?1+1)*86400.0;
delete from seller where not exists (select 1 from visit where visit.seller=seller.id);
