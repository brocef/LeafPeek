// The rows of the Market Analyzer's old tables out of the new ones: for each old table a question that gives its columns in their order. By these an answer book, whose rows are those of the version in Rust, is compared with what the
// plugin wrote (`asks` of `playBookInTurn`).
//
// Where the rows of a table have their visit's number, the question begins with it as the row's number. The others leave the number out: the new tables do not keep in which order the rows of several visits were written, only that of the
// rows within one.

const ITS = "i.name, i.number as item_id";

export const OLD_ROWS: Readonly<Record<string, string>> = {
  visits: `select v.id as row, v.id, s.name as seller, w.name as server, v.channel, v.map, v.title, v.started, v.seen, v.finished, v.own, v.pages
    from visit v join seller s on s.id = v.seller left join world w on w.id = v.world order by v.id`,
  listings: `select l.visit, ${ITS}, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was from offer l join item i on i.id = l.item order by l.visit, l.n`,
  sales: `select l.visit, ${ITS}, i.category, l.each, l.pieces as items, l.time from sale l join item i on i.id = l.item order by l.visit, l.n`,
  checks: `select c.visit, ${ITS}, c.price, c.per_bundle, t.text as stats, c.left as slots, c.improved, c.gender, c.type, c.read, c.ended, c.sold, c.slot
    from looked c join item i on i.id = c.item join stats t on t.id = c.stats order by c.visit, c.n`,
  slots: `select s.visit, s.slot, s.certain, ${ITS}, s.price, s.per_bundle, s.count, s.sold, s.seen, s.read from slot s left join item i on i.id = s.item order by s.visit, s.slot`,
  stocked: "select seller, world as server from stocked order by seller, rowid",
  counted: "select visit as row, visit, opened, sold from counted order by visit",
  places: "select visit as row, visit, pages, shown from place order by visit",
  unnamed: "select u.id as row, u.id, w.name as server, u.channel, u.map, u.title, u.started, u.seen from unnamed u left join world w on w.id = u.world order by u.id",
  unnamed_rows: `select l.unnamed, ${ITS}, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows from unnamed_offer l join item i on i.id = l.item order by l.unnamed, l.n`,
};
