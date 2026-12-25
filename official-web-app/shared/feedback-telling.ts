// Tells whoever runs the app, in a Discord channel of their own, that something new was reported (docs/design.md, "Feedback"). Nothing that a player wrote, and nothing about who it was, is asked of the
// database here, so none of it can get into the message or the log.
import type pg from "pg";
import type { Kind } from "./feedback.ts";
import { log } from "./log.ts";

type Pool = Pick<pg.Pool, "query">;

/** What is told of. Without "idea" here nobody is told of ideas. */
const TOLD: readonly Kind[] = ["problem", "idea"];

/** How many of each kind came since the last message. A kind with none is not there. */
export type News = Partial<Record<Kind, number>>;

/** Told is what is new, came after the last message, and is a minute old: one that is just being saved gets its time before others can see it, and would else be passed over. */
const NEW = "from feedback where state = 'new' and kind = any ($1) and created_at > up_to and created_at <= now() - interval '1 minute'";
const FAILED = "up_to < tried_at - interval '1 minute'";

/** Notes that a message is begun, and gives what it has to tell; nothing when there is no news, or when the last try is too short ago: 40 minutes, or 6 hours when it failed, since Discord asks not to go on calling
 * a webhook that is gone. One statement: of several at once the first changes the row, and the others wait for that and then find it changed.
 * @returns `at` names this try, for toldNews */
export async function takeNews(database: Pool): Promise<{ news: News; at: string } | undefined> {
  const { rows: [taken] } = await database.query(
    `update feedback_telling set tried_at = now()
     where (tried_at is null or tried_at <= now() - case when ${FAILED} then interval '6 hours' else interval '40 minutes' end) and exists (select ${NEW})
     returning tried_at::text as at, (select jsonb_object_agg(kind, many) from (select kind, count(*) as many ${NEW} group by kind) as counted) as news`, [TOLD]);
  return taken;
}

/** Notes that the message of this try has arrived. When another try has begun meanwhile, nothing is noted, and the same is told again. */
export const toldNews = async (database: Pool, at: string): Promise<void> =>
  void await database.query("update feedback_telling set up_to = tried_at - interval '1 minute' where tried_at = $1::timestamptz", [at]);

/** When the last message did not go out, while that is less than a day ago. While news waits, the next try comes earlier than that, so an older one says nothing any more. */
export const failedAt = async (database: Pool): Promise<Date | undefined> =>
  (await database.query(`select tried_at from feedback_telling where ${FAILED} and tried_at > now() - interval '1 day'`)).rows[0]?.tried_at;

/** The message, made of numbers and fixed words alone.
 * @param official whether this is the official site, which alone has the command */
export function newsWords(news: News, official: boolean): string {
  const numbers = TOLD.filter((kind) => news[kind]).map((kind) => `${news[kind]} ${kind}${news[kind] === 1 ? "" : "s"}`);
  return `LeafPeek: something new has come in: ${numbers.join(", ")}.${official ? " To read it: `npm run site -- feedback`" : ""}`;
}

/** Sends the message to Discord.
 * @throws when Discord does not confirm it. The error can hold the webhook's address, and only its name and code are written down */
async function send(webhook: string, content: string, limit: number): Promise<void> {
  // Without `wait` Discord says that all is well also when it has not kept the message.
  const answer = await fetch(`${webhook}?wait=true`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content, allowed_mentions: { parse: [] } }), cache: "no-store", redirect: "error", signal: AbortSignal.timeout(limit),
  });
  await answer.body?.cancel().catch(() => undefined); // nobody reads it
  if (!answer.ok) throw Object.assign(new Error(), { code: `HTTP_${answer.status}` });
}

/** Tells of what is new, if there is any and it is time. Never throws.
 * @param limit milliseconds that Discord has */
export async function tellNow(database: Pool, webhook: string, official: boolean, limit = 5000): Promise<void> {
  try {
    const taken = await takeNews(database);
    if (!taken) return;
    await send(webhook, newsWords(taken.news, official), limit);
    await toldNews(database, taken.at);
  } catch (error) {
    // `fetch` hides why a connection failed in the cause of its own error.
    log("it is not confirmed that anybody was told of what is new", { error: (error as Error).cause ?? error });
  }
}

let next = 0; // when this process may ask the database again

/** The same, but at most once a minute in a process, which is often enough: /health is asked more often than that. */
export async function tellOfNews(database: Pool, webhook: string, official: boolean): Promise<void> {
  if (Date.now() < next) return;
  next = Date.now() + 60_000;
  await tellNow(database, webhook, official);
}
