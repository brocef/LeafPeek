// Asking Postgres, from both programs.
import pg from "pg";
import { log } from "./log.ts";
import { readSettings } from "./settings.ts";
import { StartProblem } from "./start.ts";

/** The last migration this version of the server knows. The database must be at exactly this one. */
export const NUMBER = 1;

/** Connections to the database. Every question has the limit, in milliseconds, here and in Postgres: with only ours, Postgres
 * would go on with a question that nobody waits for. */
export function openPool(address: string, limit: number): pg.Pool {
  const pool = new pg.Pool({ connectionString: address, connectionTimeoutMillis: limit, query_timeout: limit, statement_timeout: limit });
  // A connection that breaks while nobody uses it. Without a handler it would end the program.
  pool.on("error", (error) => log("a connection to the database was lost", { error }));
  return pool;
}

let pool: pg.Pool | undefined;

/** The connections of Next.js, made on first use: `next build` loads every route and has no settings. */
export const nextDatabase = () => pool ??= openPool(readSettings(process.env).database, 5000);

/** The last migration the database holds; 0 for an empty one. */
export async function numberOf(database: pg.Pool | pg.Client): Promise<number> {
  const { rows: [{ exists }] } = await database.query("select to_regclass('public.migrations') is not null as exists");
  if (!exists) return 0;
  return (await database.query("select coalesce(max(number), 0) as number from public.migrations")).rows[0].number;
}

export const wrongNumber = (number: number, expected = NUMBER) =>
  new StartProblem(`The database is at ${number}, this program expects ${expected}.`);

/** Fails with a StartProblem unless the database is at this program's number. */
export async function checkNumber(database: pg.Pool): Promise<void> {
  const number = await numberOf(database);
  if (number !== NUMBER) throw wrongNumber(number);
}
