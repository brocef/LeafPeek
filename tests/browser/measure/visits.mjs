// What store.mjs and database.mjs write into a large database: as much as a plugin keeps of one visit to a shop. All names are made up. A plugin, a page and Node run the same lines, so each function gets along without anything from outside.

/** The tables for it, beside those of tests/made-database.mjs. */
export const TABLES = `create table visits (id integer primary key, seller text, seen real); create index by_seller on visits(seller);
  create table listings (visit integer, at integer, item text, price integer); create index listed on listings(item);
  create table slots (visit integer, at integer, item text, seen real); create index stocked on slots(item);`;

/** A row, and 12 rows in each of two tables with an index. */
export function visit(change, id) {
  change("insert into visits values (?, ?, ?)", [id, `Made-up seller ${id % 3000}`, 1_798_700_000 + id]);
  for (let n = 1; n <= 12; n += 1) {
    const item = `Made-up item ${(id * 7919 + n * 104_729) % 1200}`;
    change("insert into listings values (?, ?, ?, ?)", [id, n, item, n * 999]);
    change("insert into slots values (?, ?, ?, ?)", [id, n, item, 1_798_700_000 + id]);
  }
}
