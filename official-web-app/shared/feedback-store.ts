// What players report and suggest, in the database. Apart from feedback.ts, since the page must not take in Postgres's library.
import type pg from "pg";
import { LIMITS, type Details, type Kind, type State } from "./feedback.ts";

export type Feedback = { id: string; account: string; kind: Kind; words: string; details: Details };

/** "saved": it is there, now or from an earlier try. "another's": another account has used this id. "account" and "site": over the limit of a day. "gone": the account was deleted meanwhile. */
export type Outcome = "saved" | "another's" | "account" | "site" | "gone";

const LOCK = 5_323_276; // any number but that of migrate.ts, the same in every version

/** For this transaction alone. Nobody waits long for the lock, and whoever has it cannot keep it long: not with a slow question, and not by asking nothing more. */
const BEGIN = `begin isolation level read committed;
  set local lock_timeout = '1s'; set local statement_timeout = '2s'; set local idle_in_transaction_session_timeout = '2s'`;

/** The two pointers by which a player's row hangs on the account at Supabase. Postgres refuses a row with this code when the account is gone. */
const POINTERS = ["players_id_fkey", "feedback_account_fkey"];

/** Saves it, unless it is one too many. Every question is a statement of its own: at "read committed" those behind the lock then see all that was saved before it was given.
 * @throws when the database is away, or somebody else has the lock for too long. Then nobody can say whether it was saved, and the same may be sent again */
export async function saveFeedback(database: Pick<pg.Pool, "connect">, { id, account, kind, words, details }: Feedback): Promise<Outcome> {
  const client = await database.connect();
  const lost = () => undefined; // a connection that ends between two questions; the next one then fails
  client.on("error", lost);
  let broken: Error | undefined;

  const before = async (): Promise<Outcome | undefined> => {
    const { rows: [row] } = await client.query("select account from feedback where id = $1", [id]);
    return row && (row.account === account ? "saved" : "another's");
  };
  const today = async (where: string, ...values: string[]) =>
    Number((await client.query(`select count(*) from feedback where ${where} created_at > now() - interval '24 hours'`, values)).rows[0].count);
  const tooMany = async () => (await today("account = $1 and", account)) >= LIMITS.accountADay;

  const save = async (): Promise<Outcome> => {
    const there = await before();
    if (there) return there;
    // The same one may have been saved between the two questions, as the last that the account could send.
    if (await tooMany()) return await before() ?? "account";
    await client.query("select pg_advisory_xact_lock($1)", [LOCK]);
    const meanwhile = await before();
    if (meanwhile) return meanwhile;
    if (await tooMany()) return "account";
    if ((await today("")) >= LIMITS.siteADay) return "site";
    await client.query("insert into players (id) values ($1) on conflict do nothing", [account]);
    await client.query("insert into feedback (id, account, kind, words, details) values ($1, $2, $3, $4, $5)", [id, account, kind, words, JSON.stringify(details)]);
    return "saved";
  };

  try {
    await client.query(BEGIN);
    const outcome = await save();
    await client.query("commit");
    return outcome;
  } catch (error) {
    broken = error as Error;
    const { code, constraint } = error as pg.DatabaseError;
    if (code === "23503" && POINTERS.includes(constraint ?? "")) return "gone";
    throw error;
  } finally {
    client.off("error", lost);
    client.release(broken); // after a failure the connection is thrown away, and Postgres undoes the rest
  }
}

/** What a player sees of what they sent. */
export type Sent = { day: string; kind: Kind; words: string; state: State };

/** What this account sent, newest first. */
export async function feedbackOf(database: pg.Pool, account: string): Promise<Sent[]> {
  const { rows } = await database.query("select created_at, kind, words, state from feedback where account = $1 order by created_at desc, id limit 100", [account]);
  return rows.map(({ created_at, ...sent }) => ({ day: created_at.toISOString(), ...sent }));
}

/** For the operator's command. */
export type Listed = { id: string; kind: Kind; words: string; state: State; state_since: Date; led_to: string | null; created_at: Date; ai_may_read: boolean };

/** Only a problem whose form said so (`Details.ai_may_read`). */
const AI_MAY_READ = `(kind = 'problem' and details @> '{"ai_may_read": true}')`;
const LISTED = `id, kind, words, state, state_since, led_to, created_at, ${AI_MAY_READ} as ai_may_read`;

export type Which = "new" | "all" | "new for an assistant";
const WHERE: Record<Which, string> = { new: "where state = 'new' ", all: "", "new for an assistant": `where state = 'new' and ${AI_MAY_READ} ` };

/** Oldest first. */
export const listFeedback = async (database: pg.Pool, which: Which): Promise<Listed[]> =>
  (await database.query(`select ${LISTED} from feedback ${WHERE[which]}order by created_at, id`)).rows;

export const countFeedback = async (database: pg.Pool): Promise<number> => Number((await database.query("select count(*) from feedback")).rows[0].count);

export const oneFeedback = async (database: pg.Pool, id: string): Promise<(Listed & { details: unknown }) | undefined> =>
  (await database.query(`select ${LISTED}, details from feedback where id = $1`, [id])).rows[0];

/** Sets the state, and what it led to when that is given. A state that it has already stays as old as it is.
 * @returns whether there is such a one */
export async function setState(database: pg.Pool, id: string, state: State, ledTo?: string): Promise<boolean> {
  const { rowCount } = await database.query(
    "update feedback set state_since = case when state = $2 then state_since else now() end, state = $2, led_to = coalesce($3, led_to) where id = $1", [id, state, ledTo ?? null]);
  return rowCount === 1;
}
