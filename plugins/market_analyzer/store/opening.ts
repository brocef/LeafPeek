// Opens the store, and makes a new one where there is none. After rust/market/src/store/opening.rs.
import type { Database, DatabaseProblem, LeafPeek } from "@leafpeek/plugin-kit";
import type { Shop } from "../visits.js";
import { stockedShops } from "./before.js";
import { problemOf } from "./problem.js";
import { VERSION, makeTables } from "./tables.js";

export const FILE = "market.sqlite3";

/** An end in the middle leaves a visit open that nobody goes on with. Its sales are counted, and the shop's next visit is compared with it. */
export const endVisits = (db: Pick<Database, "change">): void => { db.change("update visit set finished = 1 where finished = 0"); };

/** The first name that no file has: "market-damaged.sqlite3", and then with a number. */
function nameBeside(taken: ReadonlySet<string>): string {
  for (let number = 1; ; number += 1) {
    const name = `${FILE.replace(/\.sqlite3$/, "")}-damaged${number === 1 ? "" : `-${number}`}.sqlite3`;
    if (!taken.has(name)) return name;
  }
}

/** No store comes near this number of a row. SQLite gives the next row the highest number plus one, and the kit gives none beyond 2 to the power of 53. */
const HIGHEST = 2 ** 52;
/** The same for the count that SQLite goes on from. Between the two there is more room than all visits need, so the plugin's own numbers never make a file count as damaged. */
const HIGHEST_COUNT = 2 ** 51;
/** The tables whose rows get their numbers from SQLite. With a damaged one nothing more could be written into its table. */
const NUMBERED = ["item", "world", "seller", "visit", "unnamed", "stats", "totals"];
/** By table, where else its highest number can stand: those of rows that were summed up, and those that came from an old store. */
const IN_USE = {
  visit: ["select last as id from world", "select visit from own_price", "select first / 1000 from item", "select visit from came"],
  unnamed: ["select unnamed as id from came"],
};

/** Sets right what SQLite keeps as the highest number that it ever gave, where that is damaged or lower than one in use. No row of the player's changes. */
function countOn(db: Database): void {
  for (const [table, others] of Object.entries(IN_USE)) {
    const [{ most } = { most: 0 }] = db.ask<{ most: number }>(`select ifnull(max(id), 0) as most from (select id from ${table} union all select * from (${others.join(" union all ")}) where typeof(id) = 'integer' and id between 0 and ?)`, [HIGHEST_COUNT]);
    const [{ all, sound } = { all: 0, sound: 0 }] = db.ask<{ all: number; sound: number }>("select count(*) as 'all', ifnull(sum(typeof(seq) = 'integer' and seq between ?1 and max(?1, ?2)), 0) as sound from sqlite_sequence where name = ?3", [most, HIGHEST_COUNT, table]);
    if (all === sound && (all === 1 || most === 0)) continue;
    db.change("delete from sqlite_sequence where name = ?", [table]);
    db.change("insert into sqlite_sequence(name, seq) values (?, ?)", [table, most]);
  }
}

/** Has the tables in it, and no visit that is still open. An error with the kit's word "damaged" comes before anything is changed. */
function upToDate(db: Database): void {
  const [{ version } = { version: null }] = db.ask<{ version: number }>("select user_version as version from pragma_user_version"), [{ tables } = { tables: null }] = db.ask<{ tables: number }>("select count(*) as tables from sqlite_schema");
  if (tables === 0) makeTables(db);
  else if (version !== VERSION) throw new Error(`${FILE} has the form ${version}, and this Market Analyzer knows ${VERSION} alone. It stays as it is`);
  const wrong = NUMBERED.filter((table) => db.ask(`select 1 as one from ${table} where id not between -?1 and ?1 limit 1`, [HIGHEST]).length > 0);
  if (wrong.length > 0) throw Object.assign(new Error(`a row in ${wrong.join(" and ")} has a number that no record can have`), { kind: "damaged" satisfies DatabaseProblem });
  countOn(db);
  endVisits(db);
}

/** The store once it is open. */
export interface OpenStore {
  readonly db: Database;
  /** The own shops that it has as being stocked. */
  readonly stocked: readonly Shop[];
}

async function opens({ database }: Pick<LeafPeek, "database">): Promise<OpenStore> {
  const db = await database.open(FILE);
  try {
    upToDate(db);
    return { db, stocked: stockedShops(db) }; // asked here, since whatever fails has to close it: the kit opens nothing while one is open
  } catch (error) {
    await db.close().catch(() => undefined); // what was wrong before counts
    throw error;
  }
}

/**
 * The store, ready to be written. One that is damaged gets another name, and a new one begins. Nothing is taken out of it. Whatever else is wrong with the file, it stays as it is, and the error says why.
 *
 * @param log one line for each thing that the player's log should have
 */
export async function openStore(of: Pick<LeafPeek, "database" | "files">, log: (line: string) => void): Promise<OpenStore> {
  try {
    return await opens(of);
  } catch (error) {
    if (problemOf(error) !== "damaged") throw error;
    let aside: string;
    try {
      aside = nameBeside(new Set((await of.files.list()).map(({ name }) => name)));
      await of.files.move(FILE, aside);
    } catch (why) {
      throw new Error(`${String(error)}. No new file was begun: ${String(why)}`, { cause: why }); // why it began is not hidden by what came of it
    }
    log(`${FILE} is damaged. It is kept as ${aside}, and a new one is begun. What was wrong: ${String(error)}`);
    return opens(of); // should that fail, the file is set aside all the same, and the next try begins a new one
  }
}
