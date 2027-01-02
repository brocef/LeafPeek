-- What a store with the new tables, attached as `new`, keeps of visits that were summed up, goes into the tables of today's form (`old-names.sql`) as made-up visits. Their numbers are below 0, and their sellers' names begin with a letter
-- that no name has.
create temp table old_visit(id integer primary key, seller text, server text, seen real, own integer);
create temp table old_row(visit integer, item integer, price integer, per_bundle integer, sold integer, rows integer, place integer);
-- Each item's last sight, and where it was first recorded. One without a last sight was only among the rows with which the own shop opened
insert into old_visit select -id, char(1) || 'item', null, coalesce(seen, 0), null from new.item where seen is not null or first is not null;
insert into old_row select -id, id, 1, 1, 0, seen is not null, first from new.item where seen is not null or first is not null;
-- The player's own last prices, in a shop for each world
insert into old_visit select distinct -1000000 - p.visit * 4 - (p.world + 1), char(1) || 'own' || p.world, w.name, p.seen, 1 from new.own_price p left join new.world w on w.id = p.world;
insert into old_row select -1000000 - visit * 4 - (world + 1), item, price, per_bundle, sold, 1, null from new.own_price order by visit, n;
-- The worlds, each with the last visit that had it
insert into old_visit select last, char(1) || 'world', name, 0, null from new.world where last is not null and last not in (select id from new.visit);
-- The own shop of a visit that counts for none of several worlds: its seller has to be one who was seen in several
insert into old_visit select -2000000000 - id, char(1) || 'own-1', name, 0, null from new.world where (select count(*) from new.own_price where world = -1) > 0;
-- In which worlds each seller was seen
insert into old_visit select -3000000000 - w.seller * 100 - w.world, s.name, n.name, 0, null from new.seller_world w join new.seller s on s.id = w.seller join new.world n on n.id = w.world;


insert into visits (id, seller, server, channel, map, title, started, seen, finished, own, pages) select id, seller, server, null, null, null, seen, seen, 1, own, null from old_visit;
insert into listings (rowid, visit, name, item_id, category, price, per_bundle, count, sold, rows, was)
  select coalesce(r.place, 9000000000000000 + r.rowid), r.visit, i.name, i.number, i.category, r.price, r.per_bundle, 1, r.sold, r.rows, null from old_row r join new.item i on i.id = r.item;
