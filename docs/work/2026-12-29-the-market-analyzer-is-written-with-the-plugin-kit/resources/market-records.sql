-- The tables of the new form, as tried on the made-up year on 1 January 2027: 14.9 MB with visits whole for 30 days, 16.7 with 40.
-- Not in this trial: the price from which an item's offers are for a spot, and the worlds of a seller in one row (the spec, section 2).
-- user_version is 2. `day` is a whole day (UTC), `world` 0 where nobody knows it. `sold` in day_piece: 1 for what sold.
-- own_price.spot: 1 for the newest visit that had the item only for the shop's spot, 0 for the newest with a real price.
create table item(id integer primary key, name text not null, number integer, category text, seen real not null default 0, unique(name, number, category));
create table world(id integer primary key, name text not null unique);
create table seller(id integer primary key, name text not null, world integer, unique(name, world));
create table visit(id integer primary key, seller integer not null, channel integer, map text, title text, started real not null, seen real not null, finished integer not null, own integer, pages integer, last integer, reads integer, certain integer);
create table offer(item integer, visit integer, n integer, price integer, per_bundle integer, count integer, sold integer, rows integer, was real, primary key(item, visit, n)) without rowid;
create table sale(item integer, time real, n integer, visit integer, each real, pieces integer, primary key(item, time, n)) without rowid;
create table stats(id integer primary key, text text not null unique, totals integer);
create table totals(id integer primary key, text text not null unique);
create table looked(item integer, visit integer, n integer, price integer, per_bundle integer, stats integer, left integer, improved integer, gender text, type text, read real, ended real, sold integer, slot integer, primary key(item, visit, n)) without rowid;
create table slot(visit integer, slot integer, item integer, certain integer, price integer, per_bundle integer, count integer, sold integer, seen real, read real, primary key(visit, slot)) without rowid;
create table place(visit integer primary key, pages integer, shown text not null);
create table counted(visit integer primary key, opened real not null, sold text not null);
create table unnamed(id integer primary key, server text, channel integer, map text, title text not null, started real not null, seen real not null);
create table unnamed_rows(unnamed integer not null, name text not null, item_id integer, category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null, rows integer not null);
create table own_price(item integer, world text not null, spot integer, n integer, seen real, price integer, per_bundle integer, sold integer, primary key(item, world, spot, n)) without rowid;
create table day_offer(item integer, world integer, day integer, shops integer, rows integer, pieces integer, lowest real, quarter real, middle real, upper real, primary key(item, world, day)) without rowid;
create table day_sale(item integer, world integer, day integer, shops integer, rows integer, pieces integer, lowest real, middle real, highest real, primary key(item, world, day)) without rowid;
create table day_piece(item integer, world integer, stats integer, left integer, day integer, sold integer, shops integer, rows integer, lowest real, middle real, highest real, primary key(item, world, stats, left, day, sold)) without rowid;
create table day_done(day integer primary key);
create table total(what text primary key, many integer);
insert into total values ('visits', 0), ('rows', 0);
create index offer_by_visit on offer(visit); create index sale_by_visit on sale(visit); create index looked_by_visit on looked(visit);
create index slot_by_item on slot(item, visit); create index visit_by_seller on visit(seller, finished); create index visit_by_seen on visit(seen); create index visit_by_start on visit(started);
create index unnamed_rows_by_item on unnamed_rows(name, unnamed); create index unnamed_rows_by_look on unnamed_rows(unnamed); create index unnamed_by_seen on unnamed(seen);
