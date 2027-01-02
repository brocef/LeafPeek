-- The rows of a store with the new tables (plugins/market_analyzer/store/tables.ts), which is attached as `new`, go into the tables of today's form, so that the code in Rust can read them. For the comparison alone (`same`).
-- These are the visits that are whole. What is kept of the others comes with `outlives.sql`.
insert into visits (id, seller, server, channel, map, title, started, seen, finished, own, pages)
  select v.id, s.name, w.name, v.channel, v.map, v.title, v.started, v.seen, v.finished, v.own, v.pages from new.visit v join new.seller s on s.id = v.seller left join new.world w on w.id = v.world;
insert into listings (rowid, visit, name, item_id, category, price, per_bundle, count, sold, rows, was)
  select l.visit * 1000 + l.n, l.visit, i.name, i.number, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was from new.offer l join new.item i on i.id = l.item;
insert into sales (visit, name, item_id, category, each, items, time) select l.visit, i.name, i.number, i.category, l.each, l.pieces, l.time from new.sale l join new.item i on i.id = l.item order by l.visit, l.n;
insert into checks (visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot)
  select c.visit, i.name, i.number, c.price, c.per_bundle, t.text, c.left, c.improved, c.gender, c.type, c.read, c.ended, c.sold, c.slot from new.looked c join new.item i on i.id = c.item join new.stats t on t.id = c.stats order by c.visit, c.n;
insert into slots (visit, slot, certain, name, item_id, price, per_bundle, count, sold, seen, read)
  select s.visit, s.slot, s.certain, i.name, i.number, s.price, s.per_bundle, s.count, s.sold, s.seen, s.read from new.slot s left join new.item i on i.id = s.item;
insert into counted (visit, opened, sold) select visit, opened, sold from new.counted;
insert into stocked (seller, server) select seller, world from new.stocked order by rowid;
insert into places (visit, pages, shown) select visit, pages, shown from new.place;
insert into unnamed (id, server, channel, map, title, started, seen) select u.id, w.name, u.channel, u.map, u.title, u.started, u.seen from new.unnamed u left join new.world w on w.id = u.world;
insert into unnamed_rows (rowid, unnamed, name, item_id, category, price, per_bundle, count, sold, rows)
  select l.unnamed * 1000 + l.n, l.unnamed, i.name, i.number, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows from new.unnamed_offer l join new.item i on i.id = l.item;
