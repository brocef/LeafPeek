// The change-over as a plugin does it: one database is open at a time. A turn reads visits of the old store as texts, closes it, and writes them into the new one a hundred at a time.
// `open(name)` gives the kit's database, or one with the same ask, change, run, whole, close.
export const OLD = {
  visits: "select id,seller,server,channel,map,title,started,seen,own,pages from visits where id>? order by id limit 100",
  sights: "select visit,max(slot) as last,count(name) as reads,min(certain) as certain from slots where visit between ? and ? group by visit",
  listings: "select visit,name,item_id,category,price,per_bundle,count,sold,rows,was from listings where visit between ? and ? order by rowid",
  sales: "select visit,name,item_id,category,each,items,time from sales where visit between ? and ? order by rowid",
  checks: "select visit,name,item_id,price,per_bundle,stats,slots,improved,gender,type,read,ended,sold,slot from checks where visit between ? and ? order by rowid",
  slots: "select visit,slot,certain,name,item_id,price,per_bundle,count,sold,seen,read from slots where visit between ? and ? and visit in (select id from visits where seen>=?)",
  places: "select visit,pages,shown from places where visit between ? and ? and visit in (select id from visits where seen>=?)",
  counted: "select visit,opened,sold from counted where visit between ? and ?",
  looks: "select id,server,channel,map,title,started,seen from unnamed where id>? order by id limit 100",
  lookRows: "select unnamed,name,item_id,category,price,per_bundle,count,sold,rows from unnamed_rows where unnamed between ? and ? order by rowid",
};
const v = (n) => Array.from({ length: n }, (_, at) => `value->>${at}`).join(",");
const NAMED = (name, number, category) => `(select id from item where name=value->>${name} and ifnull(number,-1)=ifnull(value->>${number},-1) ${category === undefined ? "order by id" : `and ifnull(category,'-')=ifnull(value->>${category},'-')`} limit 1)`;
const NEW_ITEMS = (name, number, category) => `insert or ignore into item(name,number,category) select value->>${name},value->>${number},value->>${category} from json_each(?) group by 1,2,3 order by min(key)`;
const NEW_PAIRS = (name, number) => `insert or ignore into item(name,number) select value->>${name},value->>${number} from json_each(?) where value->>${name} is not null and not exists (select 1 from item where name=value->>${name} and ifnull(number,-1)=ifnull(value->>${number},-1)) group by 1,2 order by min(key)`;
const texts = (rows) => JSON.stringify(rows.map((row) => Object.values(row)));

/** Reads so many hundreds of visits, and at the end the shops without a seller. */
function read(db, last, hundreds, cut) {
  const turn = [];
  for (let n = 0; n < hundreds; n += 1) {
    const visits = db.ask(OLD.visits, [last]);
    if (visits.length === 0) return { turn, last, isOver: true };
    const [a, b] = [visits[0].id, visits.at(-1).id], of = (name, ...more) => texts(db.ask(OLD[name], [a, b, ...more]));
    turn.push({ last: b, visits: texts(visits), sights: of("sights"), listings: of("listings"), sales: of("sales"), checks: of("checks"), slots: of("slots", cut), places: of("places", cut), counted: of("counted") });
    last = b;
  }
  return { turn, last, isOver: false };
}
function totalsOf(checks) { const all = {}; for (const row of JSON.parse(checks)) all[row[5]] ??= JSON.stringify(JSON.parse(row[5]).map(([name, total]) => [name, total]).sort()); return JSON.stringify(Object.entries(all)); }

/** A statement over rows that stand in a text. They go in as values, since the kit's SQLite gives a plugin no json_each. `n` counts the rows of one visit, `key` all of them. */
function over(db, sql, given) {
  const rows = JSON.parse(given), counts = new Map(), AT_ONCE = 250;
  for (let from = 0; from < rows.length; from += AT_ONCE) {
    const some = rows.slice(from, from + AT_ONCE), width = some[0].length, values = [];
    some.forEach((row, at) => { const n = (counts.get(row[0]) ?? 0) + 1; counts.set(row[0], n); values.push(from + at, n, ...row); });
    const one = `(${Array(width + 2).fill("?").join(",")})`;
    db.change(`with d(key,n${Array.from({ length: width }, (_, at) => `,c${at}`).join("")}) as (values ${Array(some.length).fill(one).join(",")}) ${sql.replace(/row_number\(\) over \(partition by value->>0 order by key\)/g, "n").replace(/(d\.)?value->>(\d+)/g, "d.c$2").replace("json_each(?) d", "d").replace("json_each(?)", "d")}`, values);
  }
}

function write(db, one) {
  db.whole(() => {
    const go = (sql, ...given) => (sql.includes("json_each") ? over(db, sql, given[0]) : db.change(sql, given));
    go("insert or ignore into world(name) select distinct value->>2 from json_each(?) where value->>2 is not null", one.visits);
    go("insert or ignore into seller(name) select value->>1 from json_each(?) group by 1 order by min(key)", one.visits);
    go("insert into visit select value->>0,(select id from seller where name=value->>1),(select id from world where name=value->>2),value->>3,value->>4,value->>5,value->>6,value->>7,1,value->>8,value->>9,0,0,1 from json_each(?)", one.visits);
    go("insert or ignore into seller_world select seller,world from visit where world is not null and id in (select value->>0 from json_each(?))", one.visits);
    go("update visit set last=d.value->>1,reads=d.value->>2,certain=d.value->>3 from json_each(?) d where visit.id=d.value->>0", one.sights);
    go(NEW_ITEMS(1, 2, 3), one.listings);
    go(NEW_ITEMS(1, 2, 3), one.sales);
    go(`insert into offer select ${NAMED(1, 2, 3)},value->>0,row_number() over (partition by value->>0 order by key),value->>4,value->>5,value->>6,value->>7,value->>8,value->>9 from json_each(?)`, one.listings);
    go(`insert into sale select ${NAMED(1, 2, 3)},value->>6,value->>0,row_number() over (partition by value->>0 order by key),value->>4,value->>5 from json_each(?)`, one.sales);
    const totals = totalsOf(one.checks);
    go("insert or ignore into totals(text) select distinct value->>1 from json_each(?)", totals);
    go("insert or ignore into stats(text,totals) select value->>0,(select id from totals where text=value->>1) from json_each(?)", totals);
    go(NEW_PAIRS(1, 2), one.checks);
    go(`insert into looked select ${NAMED(1, 2)},value->>0,row_number() over (partition by value->>0 order by key),value->>3,value->>4,(select id from stats where text=value->>5),${[6, 7, 8, 9, 10, 11, 12, 13].map((at) => `value->>${at}`).join(",")} from json_each(?)`, one.checks);
    go(NEW_PAIRS(3, 4), one.slots);
    go(`insert into slot select value->>0,value->>1,case when value->>3 is not null then ${NAMED(3, 4)} end,value->>2,value->>5,value->>6,value->>7,value->>8,value->>9,value->>10 from json_each(?)`, one.slots);
    go(`insert into place select ${v(3)} from json_each(?)`, one.places);
    go(`insert into counted select ${v(3)} from json_each(?)`, one.counted);
    go("update came set visit=?", one.last);
  });
}

/** @returns what was done, with its times. `turns`: how many visits are read before the databases change places. */
export async function changeOver({ open, tables, oldName, newName, hundreds = 20, keep = 40, now = () => performance.now(), tell = () => undefined }) {
  const began = now(), times = { read: 0, write: 0, open: 0, close: 0, turns: 0, letters: 0 };
  const took = async (what, does) => { const from = now(); const gave = await does(); times[what] += now() - from; return gave; };
  let last = 0, isMade = false, isOver = false, cut, had;
  while (!isOver) {
    const old = await took("open", () => open(oldName));
    if (!had) {
      had = old.ask("select (select count(*) from visits) as visits,(select count(*) from listings) as offers,(select count(*) from sales) as sales,(select max(seen) from visits) as newest")[0];
      cut = Math.floor((had.newest - keep * 86400) / 86400) * 86400;
    }
    const got = await took("read", () => read(old, last, hundreds, cut));
    let looks = [], stocked = "[]";
    if (got.isOver) {
      stocked = texts(old.ask("select seller,server from stocked"));
      for (let from = 0; ;) {
        const some = old.ask(OLD.looks, [from]);
        if (some.length === 0) break;
        looks.push([texts(some), texts(old.ask(OLD.lookRows, [some[0].id, some.at(-1).id])), (from = some.at(-1).id)]);
      }
    }
    times.letters = Math.max(times.letters, got.turn.reduce((sum, one) => sum + Object.values(one).reduce((all, text) => all + (text.length ?? 0), 0), 0));
    await took("close", () => old.close());
    const db = await took("open", () => open(newName));
    if (!isMade) { db.run(tables); db.change("insert into came values (?,?,?,?,?,0,0,0)", [oldName, had.visits, had.offers, had.sales, cut]); isMade = true; }
    await took("write", async () => {
      for (let one; (one = got.turn.shift());) { write(db, one); tell(one.last); await new Promise((settle) => setTimeout(settle, 0)); }
      if (!got.isOver) return;
      over(db, "insert into stocked select value->>0,value->>1 from json_each(?)", stocked);
      for (const [some, rows, id] of looks) db.whole(() => {
        over(db, "insert or ignore into world(name) select distinct value->>1 from json_each(?) where value->>1 is not null", some);
        over(db, "insert into unnamed select value->>0,(select id from world where name=value->>1),value->>2,value->>3,value->>4,value->>5,value->>6 from json_each(?)", some);
        over(db, NEW_ITEMS(1, 2, 3), rows);
        over(db, `insert into unnamed_offer select ${NAMED(1, 2, 3)},value->>0,row_number() over (partition by value->>0 order by key),value->>4,value->>5,value->>6,value->>7,value->>8 from json_each(?)`, rows);
        db.change("update came set unnamed=?", [id]);
      });
      db.change("update came set done=1", []);
    });
    last = got.last; isOver = got.isOver; times.turns += 1;
    await took("close", () => db.close());
  }
  return { ...times, all: now() - began };
}

/** The days that are due, one after the other. */
export function sumUp(db, statements, keep = 40, now = () => performance.now()) {
  const newest = db.ask("select max(seen) as seen from visit")[0].seen, cut = Math.floor((newest - keep * 86400) / 86400), took = [];
  const days = db.ask("select distinct cast(seen/86400 as integer) as day from visit where seen<? union select distinct cast(seen/86400 as integer) from unnamed where seen<? order by 1", [cut * 86400, cut * 86400]);
  for (const { day } of days) {
    const from = now();
    db.whole(() => { for (const one of statements) db.change(one, one.includes("?1") ? [day] : []); });
    took.push(now() - from);
  }
  return took;
}
