// Asking Postgres, from both programs.
import pg from "pg";
import { log } from "./log.ts";
import { readSettings } from "./settings.ts";
import { StartProblem } from "./start.ts";

/** The last migration this version of the server knows. The database must be at exactly this one. */
export const NUMBER = 1;

/** A connection that is given up when a question on it gets no answer in time. Else every later question would wait behind that
 * one, for as long as the connection stays silent. The pool does this for questions of our own; the sign-in library takes a
 * connection out and gives it back as if it was well. */
class Connection extends pg.Client {
  override query = ((...question: unknown[]) => {
    const answer = (super.query as (...question: unknown[]) => unknown)(...question);
    if (answer instanceof Promise) {
      answer.catch((error) => {
        if (!(error instanceof pg.DatabaseError)) void this.end(); // not an answer of Postgres
      });
    }
    return answer;
  }) as pg.Client["query"];
}

/** Every question has the limit, in milliseconds, here and in Postgres: with only ours, Postgres would go on with a question that
 * nobody waits for. */
const options = (address: string, limit: number) =>
  ({ connectionString: address, connectionTimeoutMillis: limit, query_timeout: limit, statement_timeout: limit });

// A connection that breaks while nobody uses it. Without a handler it would end the program.
const lost = (error: Error) => log("a connection to the database was lost", { error });

export const openPool = (address: string, limit: number): pg.Pool =>
  new pg.Pool({ Client: Connection, ...options(address, limit) }).on("error", lost);

/** One connection, not connected yet. */
export const openConnection = (address: string, limit: number): pg.Client => new Connection(options(address, limit)).on("error", lost);

let pool: pg.Pool | undefined;

/** The connections of this program, made on first use: `next build` loads every route and has no settings. The first use sets the
 * limit; the session program asks for a shorter one than Next.js. */
export const ourDatabase = (limit = 5000) => pool ??= openPool(readSettings(process.env).database, limit);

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
