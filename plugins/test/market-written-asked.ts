// Turns the runs that write into calls of the Market Analyzer, and tells all tables of its store in the old form. It is the counterpart of rust/market/src/proof/written.rs. The questions are those by chance of
// `cargo dev market-questions written`: no answer book says from which visit rows come.
import type { Database } from "@leafpeek/plugin-kit";
import { Looks } from "../market_analyzer/looks.js";
import { knownWorlds, stockedShops } from "../market_analyzer/store/before.js";
import { endVisits } from "../market_analyzer/store/opening.js";
import { writeChannel, writeLook, writeStocked, writeVisit } from "../market_analyzer/store/writing.js";
import type { Visit } from "../market_analyzer/visit.js";
import { type ToWrite, Visits } from "../market_analyzer/visits.js";
import type { Book, Playing } from "./market-book.js";
import { checksStep } from "./market-checks-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { OLD_ROWS, asAsked } from "./market-old-rows.js";
import { Numbered, contextFrom, momentFrom, shopFrom } from "./market-visits-asked.js";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;
type Rows = unknown[][];

/** What is in `counted.sold` is read and never compared as a text: Rust writes 1000.0 in it where the plugin writes 1000. */
const read = (table: string, rows: Rows): Rows => (table === "counted" ? rows.map((row) => [...row.slice(0, -1), JSON.parse(String(row.at(-1)))]) : rows);

/** All tables of a store, in the old form. */
export const tablesOf = (db: Pick<Database, "ask">): Record<string, Rows> => Object.fromEntries(Object.entries(OLD_ROWS).map(([table, question]) => [table, read(table, db.ask(question).map((row) => Object.values(row)))]));

const ROWS = ["offer", "sale", "looked"] as const;
/** What the old form does not have, and no answer of Rust's shows: visits whose columns do not say what their rows do, and rows whose numbers do not run from 1 on. Empty when all is right. */
export const disagreeing = (db: Pick<Database, "ask">): unknown[] => [
  ...db.ask(`select v.id, v.last, v.reads, v.certain from visit v left join slot s on s.visit = v.id group by v.id
    having v.last is not ifnull(max(s.slot), 0) or v.reads is not count(s.item) or v.certain is not ifnull(min(s.certain), 1)`),
  ...ROWS.flatMap((table) => db.ask(`select '${table}' as rows, visit from ${table} group by visit having min(n) <> 1 or max(n) <> count(*)`)),
  ...db.ask("select unnamed from unnamed_offer group by unnamed having min(n) <> 1 or max(n) <> count(*)"),
];

/** The questions with Rust's rows as `OLD_ROWS` gives them. */
export const inTheirForm = ({ name, lines }: Book): Book => ({
  name,
  lines: lines.map(({ number, line }) => {
    const then = line.then as { tables?: Record<string, Rows> } | undefined;
    return { number, line: then?.tables ? { ...line, then: { ...then, tables: Object.fromEntries(Object.entries(then.tables).map(([table, rows]) => [table, read(table, asAsked(table, rows))])) } } : line };
  }),
});

/** A run `written`. @param db has the tables. What is in them goes */
export function writtenRun(db: Database): Playing {
  const names = db.ask<{ name: string }>("select name from sqlite_schema where type = 'table' and name <> 'total'").map(({ name }) => name), { items } = LEAFPEEK;
  db.whole(() => { for (const name of names) db.change(`delete from ${name}`); });
  const all = new Numbered<Visit>();
  let visits = new Visits(LEAFPEEK), looks = new Looks(), before = tablesOf(db);
  const write = (some: readonly ToWrite[]): void => {
    for (const [visit, ended] of some) {
      if (visit.stocking) writeStocked(db, visit);
      else if (visit.recorded) writeVisit(db, items, visit, ended);
    }
  };
  /** The tables that Rust tells of, and whichever else changed here. */
  const changed = (asked: Record<string, unknown>): Record<string, Rows> => {
    const wrong = disagreeing(db);
    if (wrong.length > 0) throw new Error(`the rows do not agree: ${JSON.stringify(wrong)}`);
    const now = tablesOf(db), its = Object.entries(now).filter(([table, rows]) => table in asked || JSON.stringify(rows) !== JSON.stringify(before[table]));
    before = now;
    return Object.fromEntries(its);
  };
  const does: Readonly<Record<string, (line: Given) => object>> = {
    begin({ goodbye }) {
      if (goodbye) {
        const look = looks.end();
        if (visits.open) write([[visits.open, true]]);
        if (look) writeLook(db, items, look);
      }
      [visits, looks] = [new Visits(LEAFPEEK), new Looks()];
      endVisits(db);
      visits.told(stockedShops(db));
      return {};
    },
    see(line) {
      const look = shopFrom(line.value), context = contextFrom(line.context), moment = momentFrom(line), unnamed = looks.see(look, context, moment);
      visits.parted = line.parted;
      const out = visits.see(look, context, moment, (seller) => knownWorlds(db, seller));
      write(out);
      if (unnamed) writeLook(db, items, unnamed);
      return { out: out.map(([visit, ended]) => [all.numberOf(visit), ended]), open: visits.open && all.numberOf(visits.open) };
    },
    place({ server, channel, since }) {
      for (const visit of visits.place(server, channel, since)) writeChannel(db, visit);
      return {};
    },
  };
  return {
    step(line) {
      const { do: what, visit, then } = line as Given, step = does[what];
      if (step) return { ...step(line), tables: changed(then.tables) };
      if (what === "still") {
        visits.still(momentFrom(line));
        return line.then;
      }
      const gave = checksStep(all.get(visit).checks, line);
      if (!gave) throw new Error(`a run that writes has no step ${String(what)}`);
      return gave;
    },
  };
}
