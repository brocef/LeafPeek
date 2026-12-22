// The migration step: brings the database to this version's number before the programs start (the spec's section 8).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import pg from "pg";
import { numberOf, wrongNumber } from "../shared/database.ts";
import { startSettings } from "../shared/development.ts";
import { log } from "../shared/log.ts";
import { orStop } from "../shared/start.ts";

const FOLDER = fileURLToPath(new URL("migrations/", import.meta.url));
const LOCK = 5_323_275; // any number, the same in every version: it keeps two steps from working at once

/** Applies every file the database does not hold yet, all in one transaction, so a failure leaves the database as it was. */
export async function migrate(address: string, folder = FOLDER): Promise<void> {
  const files = readdirSync(folder).filter((name) => /^\d{4}-.+\.sql$/.test(name)).sort()
    .map((name) => ({ number: Number(name.slice(0, 4)), sql: readFileSync(join(folder, name), "utf8") }));
  const last = files.at(-1)!.number;
  const client = new pg.Client({ connectionString: address }); // with no limit on time: a migration may be slow
  client.on("error", () => undefined); // the question under way fails with the same error
  await client.connect();
  try {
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
        throw error;
      }
    }
    for (const table of ["sign_in_attempts", "sign_in_sessions"]) {
      await client.query(`delete from public.${table} where expires_at < now() - interval '1 day'`);
    }
    await client.query("commit");
    for (const { number } of pending) log("migration applied", { migration: number });
  } finally {
    await client.end(); // without a commit, Postgres undoes everything
  }
}

if (import.meta.main) await orStop(async () => migrate((await startSettings(process.env)).database));
