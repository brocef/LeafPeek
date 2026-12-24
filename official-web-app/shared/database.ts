// Asking Postgres.
import pg from "pg";
import { log } from "./log.ts";
import { readSettings } from "./settings.ts";
import { StartProblem } from "./start.ts";
import { SUPABASE_ROOT } from "./supabase-root.ts";

/** The last migration this version of the server knows. The database must be at exactly this one. */
export const NUMBER = 4;

/** Supabase's pooler, a program that lends out its connections to Postgres, is known by its name. */
const isPooler = (address: string) => /\.pooler\.supabase\.com\.?$/i.test(URL.parse(address)?.hostname ?? "");

/** How to reach a database, for a pool or for one connection.
 *
 * Every question has the limit, in milliseconds, here and in Postgres: with only ours, Postgres would go on with a question that nobody
 * waits for. A pooler keeps no setting of a connection, so there Postgres's limit belongs to the database's user (scripts/site/user.ts).
 *
 * Supabase's pooler must show a certificate that Supabase signed. A process has one connection to it and closes it after each use: Vercel
 * can freeze a process, and it would later ask over a connection that has died.
 * @param limit without one, a question may take any time */
export function optionsFor(address: string, limit?: number): pg.PoolConfig {
  const options: pg.PoolConfig = { connectionString: address, connectionTimeoutMillis: limit, query_timeout: limit };
  if (!isPooler(address)) return { ...options, statement_timeout: limit };
  // pg lets what follows a "?" win over the certificate. readSettings refuses it too, but not every caller comes from there.
  if (address.includes("?")) throw new StartProblem('The address of Supabase\'s pooler must end with the database\'s name, with no "?" after it.');
  return { ...options, ssl: { ca: SUPABASE_ROOT, rejectUnauthorized: true }, max: 1, maxUses: 1 };
}

// A connection that breaks while nobody uses it. Without a handler it would end the program.
const lost = (error: Error) => log("a connection to the database was lost", { error });

export const openPool = (address: string, limit: number): pg.Pool => new pg.Pool(optionsFor(address, limit)).on("error", lost);

let pool: pg.Pool | undefined;

/** The server's connections, made on first use: `next build` loads every route and has no settings. */
export const ourDatabase = () => pool ??= openPool(readSettings(process.env).database, 5000);

/** The last migration the database holds; 0 for an empty one. */
export async function numberOf(database: pg.Pool | pg.Client): Promise<number> {
  const { rows: [{ exists }] } = await database.query("select to_regclass('public.migrations') is not null as exists");
  if (!exists) return 0;
  return (await database.query("select coalesce(max(number), 0) as number from public.migrations")).rows[0].number;
}

export const wrongNumber = (number: number, expected = NUMBER) =>
  new StartProblem(`The database is at ${number}, this program expects ${expected}.`);

/** Fails with a StartProblem when the database is behind this program. One that is ahead is used: at the official site the database changes before the program does, and the version before must go on
 * working meanwhile, and again after a way back (docs/design.md, "The database"). */
export async function checkNumber(database: pg.Pool): Promise<void> {
  const number = await numberOf(database);
  if (number < NUMBER) throw wrongNumber(number);
}
