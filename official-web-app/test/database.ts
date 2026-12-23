// A database of a test's own, in the run's one Postgres or in another.
import { randomBytes } from "node:crypto";
import pg from "pg";
import { inject } from "vitest";
import { migrate } from "../database/migrate.ts";

export type Database = {
  address: string;
  ask: (question: string, values?: unknown[]) => Promise<any[]>;
  [Symbol.asyncDispose]: () => Promise<void>;
};

export async function emptyDatabase(postgres = inject("postgres")): Promise<Database> {
  const name = `test_${randomBytes(6).toString("hex")}`;
  const maker = new pg.Client({ connectionString: postgres });
  await maker.connect();
  await maker.query(`create database ${name}`).finally(() => maker.end());
  return connect(Object.assign(new URL(postgres), { pathname: `/${name}` }).href);
}

/** That of the run's sign-in program (supabase.ts), which all test files share. */
export const signInDatabase = (): Database => connect(inject("postgres"));

function connect(address: string): Database {
  const pool = new pg.Pool({ connectionString: address });
  pool.on("error", () => undefined); // some tests stop the Postgres under it
  return {
    address,
    ask: async (question, values) => (await pool.query(question, values)).rows,
    [Symbol.asyncDispose]: () => pool.end(),
  };
}

/** A database with every migration of the server applied. */
export async function serverDatabase(postgres?: string): Promise<Database> {
  const database = await emptyDatabase(postgres);
  await migrate(database.address);
  return database;
}

/** How many questions of this database wait for a lock. */
export const waiting = async (database: Database) =>
  (await database.ask("select from pg_stat_activity where datname = current_database() and wait_event_type = 'Lock'")).length;
