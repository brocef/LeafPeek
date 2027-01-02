-- The old names over the new tables, so that today's Rust code can read the new form. What is kept of old visits stands there as made-up visits. For the comparison alone.
create table old_visit(id integer primary key, seller text, server text, seen real, own integer);
create table old_row(visit integer, item integer, price integer, per_bundle integer, sold integer, place integer);
insert into old_visit select -id, char(1)||'item', null, seen, null from item where seen is not null;
insert into old_row select -id, id, 1, 1, 0, first from item where seen is not null;
insert into old_visit select distinct -1000000-p.visit*4-(p.world+1), char(1)||'own'||p.world, w.name, p.seen, 1 from own_price p left join world w on w.id=p.world;
insert into old_row select -1000000-visit*4-(world+1), item, price, per_bundle, sold, null from own_price order by visit, n;
insert into old_visit select last, char(1)||'world', name, 0, null from world where last is not null and last not in (select id from visit);
insert into old_visit select -2000000000-id, char(1)||'own-1', name, 0, null from world where (select count(*) from own_price where world=-1)>0;
insert into old_visit select -3000000000-w.seller*100-w.world, s.name, n.name, 0, null from seller_world w join seller s on s.id=w.seller join world n on n.id=w.world;
create view visits as select v.id, s.name as seller, w.name as server, v.channel, v.map, v.title, v.started, v.seen, v.finished, v.own, v.pages from visit v join seller s on s.id=v.seller left join world w on w.id=v.world
 union all select id, seller, server, null, null, null, seen, seen, 1, own, null from old_visit;
create view listings as select l.visit, i.name, i.number as item_id, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, l.visit*1000+l.n as rowid from offer l join item i on i.id=l.item
 union all select r.visit, i.name, i.number, i.category, r.price, r.per_bundle, 1, r.sold, 1, null, coalesce(r.place, 9e15+r.rowid) from old_row r join item i on i.id=r.item;
create view sales as select l.visit, i.name, i.number as item_id, i.category, l.each, l.pieces as items, l.time from sale l join item i on i.id=l.item;
create view checks as select c.visit, i.name, i.number as item_id, c.price, c.per_bundle, t.text as stats, c.left as slots, c.improved, c.gender, c.type, c.read, c.ended, c.sold, c.slot from looked c join item i on i.id=c.item join stats t on t.id=c.stats;
create view slots as select s.visit, s.slot, s.certain, i.name, i.number as item_id, s.price, s.per_bundle, s.count, s.sold, s.seen, s.read from slot s left join item i on i.id=s.item;
create view places as select * from place;
alter table unnamed rename to look;
create view unnamed as select u.id, w.name as server, u.channel, u.map, u.title, u.started, u.seen from look u left join world w on w.id=u.world;
create view unnamed_rows as select l.unnamed, i.name, i.number as item_id, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.unnamed*1000+l.n as rowid from unnamed_offer l join item i on i.id=l.item;
analyze;
