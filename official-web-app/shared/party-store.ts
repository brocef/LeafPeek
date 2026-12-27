// The parties in the database: who is in which one, and what the members' pages said last. What has ended is gone for everybody at once: each question here looks at the times itself, and `dropEnded` only
// deletes what nobody can see any more.
import { randomBytes } from "node:crypto";
import type pg from "pg";
import { inTime } from "./in-time.ts";
import { codeFrom, ITEMS, noCount, PARTY, type Count, type Party, type PartyAnswer } from "./party.ts";

type Pool = Pick<pg.Pool, "connect">;
type Client = Pick<pg.PoolClient, "query">;

/** "account" and "site": over the limit, of the day or of the 30 days. "gone": the account was deleted meanwhile. */
export type Refused = "account" | "site" | "gone";

const LIVES = `parties.made_at > now() - interval '${PARTY.minutes} minutes'`;
const HEARD = `party_members.asked_at > now() - interval '${PARTY.silent} minutes'`;
const TODAY = "(now() at time zone 'utc')::date";

/** The pointers by which a player's rows hang on the account at Supabase. Postgres refuses a row with this code when the account is gone. */
const POINTERS = ["players_id_fkey", "party_members_account_fkey", "party_requests_of_accounts_account_fkey"];

/** Counts one request, for the account and for the site, unless one of the two has none left. All in one statement, which locks both rows: of many at the same moment it lets no more through than are left.
 * It is committed before what follows, so it stays counted when that is refused. The limit of the site counts the last 30 days, with today. */
const COUNT = `
  with player as (insert into players (id) values ($1) on conflict do nothing),
  mine as (
    insert into party_requests_of_accounts as r (account, day, requests) values ($1, ${TODAY}, 1)
    on conflict (account, day) do update set requests = r.requests + 1 where r.requests < ${PARTY.accountADay}
    returning requests
  ),
  before as (select coalesce(sum(requests), 0)::int as requests from party_requests where day > ${TODAY} - ${PARTY.days} and day < ${TODAY}),
  site as (
    insert into party_requests as r (day, requests) select ${TODAY}, 1 from mine, before where before.requests < ${PARTY.site}
    on conflict (day) do update set requests = r.requests + 1 where r.requests + (select requests from before) < ${PARTY.site}
    returning requests
  )
  select exists (select from mine) as mine, (select site.requests + before.requests from site, before) as site`;

/** Begins a transaction whose questions Postgres itself ends after the time that is left. Without that one could go on for longer than anybody waits for it, and hold the process's only connection meanwhile. */
function begin(until: number): string {
  const left = Math.max(1, until - Date.now());
  return `begin isolation level read committed; set local lock_timeout = '${left}ms'; set local statement_timeout = '${left}ms'; set local idle_in_transaction_session_timeout = '${left}ms'`;
}

/** Does this for an account over one connection, once its request is counted, and gives up at `until` (milliseconds since 1970): it then asks the database nothing more, and whoever waits hears of it at once.
 * @param how `counts` "all": without room for the request nothing is done. "leaving": it is done all the same. "nothing": it is done and not counted, and leaves no row.
 * `cleans`: what has ended is deleted before, in a transaction of its own. In one with the work, the parties cleaned would stay locked, and two who each cleaned the party that the other joins would wait for
 * each other
 * @throws when the database is away or too slow. Then nobody can say whether it was done */
async function forAccount<T>(database: Pool, account: string, until: number, { counts, cleans = false }: { counts: "all" | "leaving" | "nothing"; cleans?: boolean }, work: (client: Client, site: number) => Promise<T>): Promise<T | Refused> {
  const doing = async (): Promise<T | Refused> => {
    const client = await database.connect();
    const lost = () => undefined; // a connection that ends between two questions; the next one then fails
    client.on("error", lost);
    let broken: Error | undefined;
    const ask = ((question: string, values?: unknown[]) => {
      const left = until - Date.now();
      if (left <= 0) throw new Error("a party's request took too long");
      return client.query({ text: question, values, query_timeout: left } as pg.QueryConfig); // for a database that is silent: then the connection is thrown away
    }) as Client["query"];
    try {
      await ask(begin(until));
      let used = 0;
      if (counts !== "nothing") {
        const { rows: [{ mine, site }] } = await ask(COUNT, [account]);
        const refused = counts === "leaving" ? undefined : !mine ? "account" : site === null ? "site" : undefined;
        await ask(refused ? "commit" : `commit; ${cleans ? `${begin(until)}; ${DROP_PARTIES}; ${DROP_SILENT}; commit; ` : ""}${begin(until)}`);
        if (refused) return refused;
        used = site ?? 0;
      }
      const result = await work({ query: ask }, used);
      await ask("commit");
      return result;
    } catch (error) {
      broken = error as Error;
      const { code, constraint } = error as pg.DatabaseError;
      if (code === "23503" && POINTERS.includes(constraint ?? "")) return "gone";
      throw error;
    } finally {
      client.off("error", lost);
      client.release(broken); // after a failure it is thrown away, and Postgres undoes what was not finished
    }
  };
  return inTime(until, doing());
}

/** Counts a request that is refused for what stands in it. */
export const countRequest = (database: Pool, account: string, until: number): Promise<"counted" | Refused> => forAccount<"counted">(database, account, until, { counts: "all" }, async () => "counted");

/** A number in the table: `at` in seconds since 1970. */
type Kept = Record<string, { count: number; at: number; how: "read" | "typed"; at_least: boolean }>;

/** The numbers of a page as the table keeps them. The database's own clock says when each was read, whatever that of our program says. */
const KEPT = (place: string) => `(select coalesce(jsonb_object_agg(one ->> 'item', jsonb_build_object('count', one -> 'count', 'at', floor(extract(epoch from now())) - (one ->> 'age')::int, 'how', one -> 'how', 'at_least', one -> 'at_least')), '{}')
  from jsonb_array_elements(${place}::jsonb) as one where jsonb_typeof(one -> 'count') = 'number')`;

const told = (kept: Kept, now: number): Count[] => ITEMS.map((item) => {
  const one = kept[item];
  return one ? { item, count: one.count, age: Math.min(PARTY.oldest, Math.max(0, Math.floor(now - one.at))), how: one.how, at_least: one.at_least } : noCount(item);
});

/** The party of this account as its members see it; null for none, or one that is over. */
async function partyOf(client: Client, account: string): Promise<Party | null> {
  const { rows } = await client.query(
    `select party_members.name, party_members.counts, party_members.maker, party_members.account = $1 as you, parties.open, extract(epoch from now())::float8 as now,
      floor(extract(epoch from parties.made_at + interval '${PARTY.minutes} minutes' - now()))::int as ends_in
     from party_members join parties on parties.id = party_members.party
     where parties.id = (select party from party_members where account = $1) and ${LIVES} and ${HEARD} order by party_members.joined_at, party_members.account`, [account]);
  const mine = rows.find(({ you }) => you);
  if (!mine) return null;
  return { members: rows.map(({ name, you, counts, now }) => ({ name, you, counts: told(counts, now) })), open: mine.open, maker: mine.maker, ends_in: mine.ends_in };
}

/** What a page says when it makes or joins a party. */
export type Entry = { name: string; counts: Count[] };

/** Lets nobody else act for this account until the end of the transaction: two tabs of a player can press at the same moment. A lock by a number made of the id, since at Supabase the app's user may not lock
 * rows of "players". Two accounts with one number would only wait for each other. */
const holdPlayer = (client: Client, account: string) => client.query("select pg_advisory_xact_lock($1, hashtext($2))", [LOCK, account]);
const LOCK = 8; // any number but that of another lock of two numbers; the migration's has one

const enter = (client: Client, account: string, party: string, maker: boolean, { name, counts }: Entry) => client.query(
  `insert into party_members (account, party, name, maker, counts) values ($1, $2, $3, $4, ${KEPT("$5")})
   on conflict (account) do update set party = excluded.party, name = excluded.name, counts = excluded.counts, asked_at = now(),
     maker = excluded.maker or (party_members.maker and party_members.party = excluded.party), joined_at = case when party_members.party = excluded.party then party_members.joined_at else now() end`,
  [account, party, name, maker, JSON.stringify(counts)]);

/** Makes a party, and leaves the one before. None is made once the budget is nearly used up. */
export async function makeParty(database: Pool, account: string, entry: Entry, until: number, code = () => codeFrom(randomBytes(8))): Promise<PartyAnswer | Refused> {
  return forAccount<PartyAnswer | Refused>(database, account, until, { counts: "all", cleans: true }, async (client, site) => {
    if (site > PARTY.noNew) return "site";
    await holdPlayer(client, account);
    // Two parties with one code are as good as impossible. The second would then get another.
    for (;;) {
      const its = code();
      const { rows: [made] } = await client.query("insert into parties (code) values ($1) on conflict do nothing returning id", [its]);
      if (!made) continue;
      await enter(client, account, made.id, true, entry);
      return { party: (await partyOf(client, account))!, code: its };
    }
  });
}

/** Joins the party with this code, and then leaves the one before. A code that is wrong, of a party that is over or of a closed one, is "unknown" alike. */
export async function joinParty(database: Pool, account: string, code: string, entry: Entry, until: number): Promise<PartyAnswer | Refused> {
  return forAccount<PartyAnswer | Refused>(database, account, until, { counts: "all", cleans: true }, async (client) => {
    await holdPlayer(client, account);
    // Both parties are locked, always in the same order, so that no two who change places wait for each other. Only then the members are counted: else two who join together could both be the fourth.
    await client.query("select from parties where code = $2 or id = (select party from party_members where account = $1) order by id for update", [account, code]);
    const { rows: [found] } = await client.query(
      `select parties.id, count(party_members.account) filter (where party_members.account <> $1)::int as others
       from parties join party_members on party_members.party = parties.id and ${HEARD} where parties.code = $2 and parties.open and ${LIVES} group by parties.id`, [account, code]);
    if (!found) return { party: null, refused: "unknown" };
    if (found.others >= PARTY.members) return { party: null, refused: "full" };
    await enter(client, account, found.id, false, entry);
    return { party: await partyOf(client, account) } as PartyAnswer;
  });
}

/** One request does both: it brings this account's numbers, which take the place of those before, and gets the party's.
 * @param counts undefined asks alone, as a page does that was just loaded */
export async function askParty(database: Pool, account: string, counts: Count[] | undefined, until: number): Promise<PartyAnswer | Refused> {
  return forAccount<PartyAnswer>(database, account, until, { counts: "all" }, async (client) => {
    await client.query(`update party_members set asked_at = now()${counts ? `, counts = ${KEPT("$2")}` : ""} from parties where account = $1 and parties.id = party and ${LIVES} and ${HEARD}`,
      counts ? [account, JSON.stringify(counts)] : [account]);
    return { party: await partyOf(client, account) } as PartyAnswer;
  });
}

/** Whoever made the party closes joining. From anybody else it changes nothing. */
export async function closeParty(database: Pool, account: string, until: number): Promise<PartyAnswer | Refused> {
  return forAccount<PartyAnswer>(database, account, until, { counts: "all" }, async (client) => {
    await client.query(`update parties set open = false from party_members where party_members.party = parties.id and party_members.account = $1 and party_members.maker and ${LIVES} and ${HEARD}`, [account]);
    return { party: await partyOf(client, account) } as PartyAnswer;
  });
}

/** Takes the account out of its party, whatever is left of the budget.
 * @param counted not for an account that has still to agree to the terms, of which no row may stay */
export async function leaveParty(database: Pool, account: string, until: number, counted = true): Promise<"left" | "gone"> {
  const done = await forAccount<"left">(database, account, until, { counts: counted ? "leaving" : "nothing" }, async (client) => {
    await holdPlayer(client, account);
    await client.query("delete from party_members where account = $1", [account]);
    return "left";
  });
  return done === "left" ? "left" : "gone";
}

/** The same for whoever signs out, which is no request of a party and is not counted. */
export const dropMember = async (database: Pick<pg.Pool, "query">, account: string): Promise<void> => void await database.query("delete from party_members where account = $1", [account]);

/** In how many seconds this account's party is over, or null when it is in none: for a page that is being drawn. It is no request of a party, so it is not counted.
 * @throws as `forAccount` */
export async function endOfParty(database: Pool, account: string, until: number): Promise<number | null> {
  const found = await forAccount<{ ends_in?: number }>(database, account, until, { counts: "nothing" }, async (client) => (await client.query(
    `select ceil(extract(epoch from parties.made_at + interval '${PARTY.minutes} minutes' - now()))::int as ends_in from party_members join parties on parties.id = party_members.party
     where account = $1 and ${LIVES} and ${HEARD}`, [account])).rows[0] ?? {});
  return typeof found === "string" ? null : found.ends_in ?? null;
}

/** Deletes the parties that are over. What somebody else holds at this moment is left to the next time, here and in the next, so that nobody waits. */
const DROP_PARTIES = `delete from parties where id in (select id from parties where not (${LIVES}) order by id for update skip locked)`;
/** Deletes the members of whom nothing was heard. Their party is locked first, as by everybody who joins: the trigger needs it, and would else wait for somebody who waits for the member. */
const DROP_SILENT = `
  with free as materialized (select id from parties where exists (select from party_members where party = parties.id and not (${HEARD})) order by id for update skip locked)
  delete from party_members where account in (select account from party_members where party in (select id from free) and not (${HEARD}) for update skip locked)`;

/** Deletes all that has ended, for `/health`: the parties, the accounts' numbers of requests of days that are over, and the site's of more than 30 days ago. */
export async function dropEnded(database: Pick<pg.Pool, "query">): Promise<void> {
  await database.query(DROP_PARTIES);
  await database.query(DROP_SILENT);
  await database.query(`delete from party_requests_of_accounts where day < ${TODAY}`);
  await database.query(`delete from party_requests where day <= ${TODAY} - ${PARTY.days}`);
}
