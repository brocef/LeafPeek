// The rows of the Market Analyzer's old tables out of the new ones: for each old table a question that gives its columns in their order. By these an answer book, whose rows are those of the version in Rust, is compared with what the
// plugin wrote (`asks` of `playBookInTurn`).
//
// Where the rows of a table have their visit's number, the question begins with it as the row's number. The others leave the number out: the new tables do not keep in which order the rows of several visits were written, only that of the
// rows within one.

/** The name of what a row tells of by its number. Where nothing has that number the row is still there and says so: left out, a comparison would not notice that the plugin wrote it. */
const named = (name: string, number: string, what: string): string => `coalesce(${name}, '${what} ' || ${number} || ' is missing')`;
const its = (row: string): string => `${named("i.name", `${row}.item`, "item")} as name, i.number as item_id`;
const worldOf = (row: string): string => `${named("w.name", `${row}.world`, "world")} as server`;

export const OLD_ROWS: Readonly<Record<string, string>> = {
  visits: `select v.id as row, v.id, ${named("s.name", "v.seller", "seller")} as seller, ${worldOf("v")}, v.channel, v.map, v.title, v.started, v.seen, v.finished, v.own, v.pages
    from visit v left join seller s on s.id = v.seller left join world w on w.id = v.world order by v.id`,
  listings: `select l.visit, ${its("l")}, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was from offer l left join item i on i.id = l.item order by l.visit, l.n`,
  sales: `select l.visit, ${its("l")}, i.category, l.each, l.pieces as items, l.time from sale l left join item i on i.id = l.item order by l.visit, l.n`,
  checks: `select c.visit, ${its("c")}, c.price, c.per_bundle, ${named("t.text", "c.stats", "stats")} as stats, c.left as slots, c.improved, c.gender, c.type, c.read, c.ended, c.sold, c.slot
    from looked c left join item i on i.id = c.item left join stats t on t.id = c.stats order by c.visit, c.n`,
  slots: `select s.visit, s.slot, s.certain, ${its("s")}, s.price, s.per_bundle, s.count, s.sold, s.seen, s.read from slot s left join item i on i.id = s.item order by s.visit, s.slot`,
  stocked: "select seller, world as server from stocked order by seller, rowid",
  counted: "select visit as row, visit, opened, sold from counted order by visit",
  places: "select visit as row, visit, pages, shown from place order by visit",
  unnamed: `select u.id as row, u.id, ${worldOf("u")}, u.channel, u.map, u.title, u.started, u.seen from unnamed u left join world w on w.id = u.world order by u.id`,
  unnamed_rows: `select l.unnamed, ${its("l")}, i.category, l.price, l.per_bundle, l.count, l.sold, l.rows from unnamed_offer l left join item i on i.id = l.item order by l.unnamed, l.n`,
};

const WIDE: Readonly<Record<string, number>> = { visits: 11, listings: 10, sales: 7, checks: 14, slots: 11, stocked: 2, counted: 3, places: 3, unnamed: 7, unnamed_rows: 9 };

/** The rows of an old table, each with its own number first, as the question for it gives them: by what stands first after that number, and else in their order. The columns that an older file lacks are null. */
export function asAsked(table: string, rows: readonly (readonly unknown[])[]): unknown[][] {
  const isNumbered = / as row, /.test(OLD_ROWS[table]!), its = [...rows].sort(([one], [other]) => Number(one) - Number(other));
  const all = its.map((row) => [...row, ...Array<null>(WIDE[table]! + 1 - row.length).fill(null)]).map((row) => (isNumbered ? row : row.slice(1)));
  return isNumbered ? all : all.sort(([one], [other]) => (one === other ? 0 : (one as number) < (other as number) ? -1 : 1));
}
