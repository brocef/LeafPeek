// Opens the store, and makes a new one where there is none. After rust/market/src/store/opening.rs.
import type { Database, DatabaseError, LeafPeek } from "@leafpeek/plugin-kit";
import { VERSION, makeTables } from "./tables.js";

export const FILE = "market.sqlite3";

/** What went wrong with the database, in the kit's words; null for any other error. */
export function problemOf(error: unknown): DatabaseError["kind"] | null {
  const kind = (error as { kind?: unknown } | null | undefined)?.kind;
  return error instanceof Error && typeof kind === "string" ? (kind as DatabaseError["kind"]) : null;
}

/** An end in the middle leaves a visit open that nobody goes on with. Its sales are counted, and the shop's next visit is compared with it. */
export const endVisits = (db: Pick<Database, "change">): void => { db.change("update visit set finished = 1 where finished = 0"); };

/** The first name that no file has: "market-damaged.sqlite3", and then with a number. */
function nameBeside(taken: ReadonlySet<string>): string {
  for (let number = 1; ; number += 1) {
    const name = `${FILE.replace(/\.sqlite3$/, "")}-damaged${number === 1 ? "" : `-${number}`}.sqlite3`;
    if (!taken.has(name)) return name;
  }
}

/** Has the tables in it, and no visit that is still open. */
function upToDate(db: Database): void {
  const [{ version } = { version: null }] = db.ask<{ version: number }>("select user_version as version from pragma_user_version"), [{ tables } = { tables: null }] = db.ask<{ tables: number }>("select count(*) as tables from sqlite_schema");
  if (tables === 0) makeTables(db);
  else if (version !== VERSION) throw new Error(`${FILE} has the form ${version}, and this Market Analyzer knows ${VERSION} alone. It stays as it is`);
  endVisits(db);
}

/**
 * The store, ready to be written. One that is damaged gets another name, and a new one begins. Whatever else is wrong with the file, it stays as it is, and the error says why.
 *
 * @param log one line for each thing that the player's log should have
 */
export async function openStore({ database, files }: Pick<LeafPeek, "database" | "files">, log: (line: string) => void): Promise<Database> {
  let db: Database;
  try {
    db = await database.open(FILE);
  } catch (error) {
    if (problemOf(error) !== "damaged") throw error;
    const aside = nameBeside(new Set((await files.list()).map(({ name }) => name)));
    await files.move(FILE, aside);
    log(`${FILE} could not be read, so a new one was begun. The old one is kept as ${aside}`);
    db = await database.open(FILE);
  }
  try {
    upToDate(db);
    return db;
  } catch (error) {
    await db.close().catch(() => undefined); // what was wrong before counts
    throw error;
  }
}
