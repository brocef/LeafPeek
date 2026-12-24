// The official site's database, as the commands of the site reach it.
import { StartProblem } from "../../shared/start.ts";
import type { Environment } from "./tools.ts";

const DATABASE = /^postgres:\/\/leafpeek_app\.[a-z0-9]+:[0-9a-f]{64}@[a-z0-9-]+\.pooler\.supabase\.com:6543\/postgres$/;

/** Its address, out of the settings file. */
export function databaseIn({ LEAFPEEK_DATABASE = "" }: Environment): string {
  if (!DATABASE.test(LEAFPEEK_DATABASE)) throw new StartProblem("LEAFPEEK_DATABASE is missing or wrong in official-web-app/.env.site.local. `npm run site -- prepare` writes it.");
  return LEAFPEEK_DATABASE;
}

/** Does this with the database. A failure says why in words of ours: the error's own text can quote an address or a row, so only its code is shown. */
export async function withDatabase<T>(work: () => Promise<T>): Promise<T> {
  try {
    return await work();
  } catch (error) {
    if (error instanceof StartProblem) throw error;
    const code = String((error as { code?: unknown } | null)?.code ?? "none");
    throw new StartProblem(`The database refused, with the code ${/^\w+$/.test(code) ? code : "unknown"}.${code === "28P01"
      ? " That is a wrong password. Do not simply try again: after two wrong ones Supabase shuts this computer out for 30 minutes. Was the text of `prepare` run in the SQL Editor?" : ""}`);
  }
}
