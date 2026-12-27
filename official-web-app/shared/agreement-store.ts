// Who has agreed to the terms, in the database, and who is asked to.
import type pg from "pg";
import { ourDatabase } from "./database.ts";
import { inTransaction } from "./feedback-store.ts";
import { readSettings, SITE } from "./settings.ts";
import type { Player } from "./sign-in.ts";

/** Whether this account is one of those that are asked, answered or not. It asks no database: whoever is not asked must not wait for one. */
export function isAsked({ made }: Pick<Player, "made">): boolean {
  const { address, agreementSince } = readSettings(process.env);
  if (address !== SITE || agreementSince === undefined) return false;
  return !(Date.parse(made) < Date.parse(agreementSince)); // a time that cannot be read counts as new
}

/** `agreed`: any version that they agreed to counts. `sent`: whether they sent us something that their account's deletion would take along. */
export type Standing = { agreed: boolean; sent: boolean };

export async function standingOf(database: Pick<pg.Pool, "query">, account: string): Promise<Standing> {
  const { rows: [row] } = await database.query("select exists (select from agreements where account = $1) as agreed, exists (select from feedback where account = $1) as sent", [account]);
  return row;
}

/** Whether this player still has to agree before the site gives them anything or takes anything from them.
 * @throws when our database is away, and the player is one who is asked */
export const mustAgree = async (player: Player): Promise<boolean> => isAsked(player) && !(await standingOf(ourDatabase(), player.account)).agreed;

/** The two pointers by which the row hangs on the account at Supabase. */
const POINTERS = ["players_id_fkey", "agreements_account_fkey"];

/** Notes that the player agreed now. The first answer of an account stays as it is.
 * @returns "gone" when the account was deleted meanwhile
 * @throws when the database is away. Then nobody can say whether it was saved */
export const saveAgreement = (database: Pick<pg.Pool, "connect">, account: string, numbers: { terms: number; privacy: number }): Promise<"saved" | "gone"> => inTransaction(database, async (client) => {
  await client.query("insert into players (id) values ($1) on conflict do nothing", [account]);
  await client.query("insert into agreements (account, terms, privacy) select $1, $2, $3 where not exists (select from agreements where account = $1) on conflict do nothing", [account, numbers.terms, numbers.privacy]);
  return "saved" as const;
}).catch((error) => {
  const { code, constraint } = error as pg.DatabaseError;
  if (code === "23503" && POINTERS.includes(constraint ?? "")) return "gone" as const;
  throw error;
});
