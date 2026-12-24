// The migration step: brings the database to this version's number before the programs start (the spec's section 8).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import pg from "pg";
import { numberOf, optionsFor, wrongNumber } from "../shared/database.ts";
import { startSettings } from "../shared/development.ts";
import { log } from "../shared/log.ts";
import { orStop, StartProblem } from "../shared/start.ts";

const FOLDER = fileURLToPath(new URL("migrations/", import.meta.url));
const LOCK = 5_323_275; // any number, the same in every version: it keeps two steps from working at once

/** Applies every file the database does not hold yet, all in one transaction, so a failure leaves the database as it was. */
export async function migrate(address: string, folder = FOLDER): Promise<void> {
  const files = readdirSync(folder).filter((name) => /^\d{4}-.+\.sql$/.test(name)).sort()
    .map((name) => ({ number: Number(name.slice(0, 4)), sql: readFileSync(join(folder, name), "utf8") }));
  const last = files.at(-1)!.number;
  const client = new pg.Client(optionsFor(address)); // with no limit on time: a migration may be slow
  client.on("error", () => undefined); // the question under way fails with the same error
  await client.connect();
  try {
    await client.query("set statement_timeout = 0"); // at Supabase the database's user has a limit, and the lock may take longer
    await client.query("select pg_advisory_lock($1)", [LOCK]); // freed when the connection ends, however it ends
    const at = await numberOf(client);
    if (at > last) throw wrongNumber(at, last);
    const pending = files.filter((file) => file.number > at);
    await client.query("begin");
    for (const { number, sql } of pending) {
      try {
        await client.query(sql);
        await client.query("insert into public.migrations (number) values ($1)", [number]);
      } catch (error) {
        log("a migration failed, and the database is as it was", { migration: number, error });
        // Of our own, from a file that looks for the table that only the operator can make at Supabase (0004-feedback.sql). Its message is a text of ours.
        const { code, message } = error as pg.DatabaseError;
        if (code === "LP001" || code === "LP002") {
          throw new StartProblem(`The table "players" cannot be used: ${message}. ${code === "LP002" ? "If nothing needs what is in it, first run there: drop table public.players; " : ""}Run \`npm run site -- players\`, and the text that it prints in Supabase > SQL Editor. Then try again.`);
        }
        throw error;
      }
    }
    await client.query("commit");
    for (const { number } of pending) log("migration applied", { migration: number });
    const { rows: [{ loose }] } = await client.query("select to_regclass('public.players') is not null and not exists (select from pg_constraint where conname = 'players_id_fkey') as loose");
    // As in a test's database, or where the sign-in program had not made its tables yet.
    if (loose) log("this database has no accounts to which the table players could point, so what a player sends stays when their account is deleted");
  } finally {
    await client.end(); // without a commit, Postgres undoes everything
  }
}

if (import.meta.main) await orStop(async () => migrate((await startSettings(process.env)).database));
