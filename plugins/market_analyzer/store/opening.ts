// Opens the store, and makes a new one where there is none. After rust/market/src/store/opening.rs.
import type { Database, LeafPeek } from "@leafpeek/plugin-kit";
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

/** A row whose number is damaged would stop every later one of its table. Nothing can be read of it, so it goes. */
function removeBeyond(db: Database, log: (line: string) => void): void {
  let gone = 0;
  for (const table of ["item", "world", "seller", "visit", "unnamed"]) gone += db.change(`delete from ${table} where id > ?1 or id < -?1`, [HIGHEST]).changed;
  for (const table of ["visit", "unnamed"]) gone += db.change(`update sqlite_sequence set seq = (select ifnull(max(id), 0) from ${table}) where name = ?1 and not (typeof(seq) = 'integer' and seq between 0 and ?2)`, [table, HIGHEST]).changed;
  if (gone > 0) log(`${FILE} had ${gone} row${gone === 1 ? "" : "s"} with a damaged number, which would have stopped all later records. What had it was taken out`);
}

/** Has the tables in it, and no visit that is still open. */
function upToDate(db: Database, log: (line: string) => void): void {
  const [{ version } = { version: null }] = db.ask<{ version: number }>("select user_version as version from pragma_user_version"), [{ tables } = { tables: null }] = db.ask<{ tables: number }>("select count(*) as tables from sqlite_schema");
  if (tables === 0) makeTables(db);
  else if (version !== VERSION) throw new Error(`${FILE} has the form ${version}, and this Market Analyzer knows ${VERSION} alone. It stays as it is`);
  removeBeyond(db, log);
  endVisits(db);
}

/** The store once it is open. */
export interface OpenStore {
  readonly db: Database;
  /** The own shops that it has as being stocked. */
  readonly stocked: readonly Shop[];
}

/** Gives a damaged file another name, and begins a new one. */
async function setAside({ database, files }: Pick<LeafPeek, "database" | "files">, log: (line: string) => void): Promise<Database> {
  const aside = nameBeside(new Set((await files.list()).map(({ name }) => name)));
  await files.move(FILE, aside);
  log(`${FILE} could not be read, so a new one was begun. The old one is kept as ${aside}`);
  return database.open(FILE);
}

/**
 * The store, ready to be written. One that is damaged gets another name, and a new one begins. Whatever else is wrong with the file, it stays as it is, and the error says why.
 *
 * @param log one line for each thing that the player's log should have
 */
export async function openStore(of: Pick<LeafPeek, "database" | "files">, log: (line: string) => void): Promise<OpenStore> {
  let db: Database;
  try {
    db = await of.database.open(FILE);
  } catch (error) {
    if (problemOf(error) !== "damaged") throw error;
    try {
      db = await setAside(of, log);
    } catch (why) {
      throw new Error(`${String(error)}. No new file was begun: ${String(why)}`, { cause: why }); // why it began is not hidden by what came of it
    }
  }
  try {
    upToDate(db, log);
    return { db, stocked: stockedShops(db) }; // asked here, since whatever fails has to close it: the kit opens nothing while one is open
  } catch (error) {
    await db.close().catch(() => undefined); // what was wrong before counts
    throw error;
  }
}
