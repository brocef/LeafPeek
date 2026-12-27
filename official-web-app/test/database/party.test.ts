// The addresses of a party: what they take, what they refuse, how long they take, and that signing out, a deleted account and `/health` end what has to end. The database is one that writes as much into its
// log as Supabase's does.
import { randomUUID } from "node:crypto";
import pg from "pg";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { ITEMS, noCount, PARTY, type Count, type Party } from "../../shared/party.ts";
import { SITE } from "../../shared/settings.ts";
import { Between } from "../between.ts";
import { newPlayer } from "../discord.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { startPostgres, type Postgres } from "../postgres.ts";
import { Server } from "../server.ts";
import { Silent } from "../silent.ts";
import { accountOn, type Answer, type Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
const between = new Between();
let postgres: Postgres;
let database: Database;
let silent: Silent;
let server: Server;
/** The official site, which asks every account of today to agree to its terms. */
let site: Server;
let [ann, ben]: Player[] = [];
type Player = { who: Visitor; account: string };

beforeAll(async () => {
  await between.open();
  postgres = await startPostgres("talkative");
  database = await emptyDatabase(postgres.address("postgres"));
  await database.ask("create schema auth; create table auth.users (id uuid primary key)");
  await migrate(database.address);
  silent = await Silent.before(database.address);
  [server, site] = await Promise.all([Server.start(silent.address, { SUPABASE_URL: between.address }), Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_AGREEMENT_SINCE: "2020-01-01T00:00:00Z" })]);
}, 60_000);
afterAll(async () => {
  for (const one of [server, site]) await one?.[Symbol.asyncDispose]();
  await silent?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await postgres?.stop();
  await between.close();
});

/** Signs in somebody new. */
async function signedIn(at = server): Promise<Player> {
  at.discord.player = newPlayer();
  const who = at.visitor();
  await who.signIn(at.discord);
  const account = who.session!.user.id;
  await database.ask("insert into auth.users (id) values ($1)", [account]);
  return { who, account };
}
beforeEach(async () => {
  await database.ask("truncate players, parties, party_requests cascade");
  [ann, ben] = [await signedIn(), await signedIn()];
});
afterEach(() => { between.instead = () => undefined; });

const dust = (count: number): Count[] => [{ item: ITEMS[0], count, age: 2, how: "read", at_least: false }, noCount(ITEMS[1]), noCount(ITEMS[2])];
const sent = (counts: unknown = dust(5)) => JSON.stringify(counts);
type Fields = Record<string, string>;
const send = ({ who, account }: Player, path: string, fields: Fields = {}, more: object = {}): Promise<Answer> =>
  who.go(`/party${path}`, { method: "POST", headers: FORM, body: String(new URLSearchParams({ account, ...fields })), ...more });
const read = (answer: Answer) => {
  expect(answer).toMatchObject({ status: 200, cookies: [] });
  return JSON.parse(answer.html) as { party: Party | null; code?: string; refused?: string };
};
const make = async (player: Player, name = "Ann") => read(await send(player, "/make", { name, counts: sent() })).code!;
const join = (player: Player, code: string, name = "Ben") => send(player, "/join", { code, name, counts: sent(dust(7)) });
const names = async (player: Player) => read(await send(player, "")).party?.members.map(({ name }) => name) ?? null;
const requests = async ({ account }: Player) => (await database.ask("select requests from party_requests_of_accounts where account = $1", [account]))[0]?.requests ?? 0;
const members = async () => (await database.ask("select account from party_members order by joined_at")).map(({ account }) => account);

it("two players make, join, ask, close and leave, and each sees the other's name and numbers but no account", async () => {
  const code = await make(ann!);
  const joined = await join(ben!, `${code.slice(0, 4).toLowerCase()}-${code.slice(4)}`, " B\u202Een ");
  expect(read(joined).party!.members.map(({ name, you, counts }) => [name, you, counts[0]!.count])).toEqual([["Ann", false, 5], ["Ben", true, 7]]);
  const asked = await send(ann!, "", { counts: sent(dust(12)) });
  expect(read(asked)).toEqual({ party: { members: [expect.objectContaining({ name: "Ann", you: true }), expect.objectContaining({ name: "Ben", you: false })], open: true, maker: true, ends_in: expect.any(Number) } });
  for (const { html } of [joined, asked]) {
    expect(html).not.toMatch(/[0-9a-f]{8}-/); // an id of an account or a party
    expect(html).not.toContain(code);
  }
  expect(read(await send(ben!, "")).party!.members[0]!.counts[0]).toMatchObject({ count: 12, how: "read", at_least: false });
  expect(read(await send(ann!, "/close")).party!.open).toBe(false);
  expect(read(await join(await signedIn(), code))).toEqual({ party: null, refused: "unknown" });
  expect(await send(ben!, "/leave")).toMatchObject({ status: 204, html: "" });
  expect([await names(ann!), await names(ben!)]).toEqual([["Ann"], null]);
  for (const output of [server.next.output, postgres.program.output]) expect(output).not.toContain(code);
});

describe("what a page may not send is refused, counted, and written nowhere", () => {
  const good = { name: "Ann", counts: sent(), code: "AAAAAAAA" };
  it.each<[string, string, Fields]>([
    ["a name of nothing", "/make", { ...good, name: "\u200B " }], ["a name of 21 letters", "/make", { ...good, name: "MARKER".padEnd(21, "x") }], ["no name", "/join", { counts: good.counts, code: good.code }],
    ["a code that is none", "/join", { ...good, code: "MARKER" }], ["no numbers", "/make", { name: "Ann" }], ["numbers that are no JSON", "", { counts: "{MARKER" }], ["10,000", "", { counts: sent(dust(10_000)) }],
    ["below none", "", { counts: sent(dust(-1)) }], ["a fraction", "", { counts: sent(dust(0.5)) }], ["an item twice", "", { counts: sent([dust(1)[0], dust(1)[0], noCount(ITEMS[2])]) }], ["an unknown item", "", { counts: sent([{ ...dust(1)[0], item: 1 }, ...dust(1).slice(1)]) }],
    ["an unknown field", "", { counts: sent([{ ...dust(1)[0], map: "MARKER" }, ...dust(1).slice(1)]) }], ["empty numbers", "", { counts: "" }],
  ])("%s, to /party%s", async (_, path, fields) => {
    expect(await send(ann!, path, fields)).toMatchObject({ status: 422, html: "", cookies: [] });
    expect([await members(), await requests(ann!)]).toEqual([[], 1]);
    for (const output of [server.next.output, postgres.program.output]) expect(output).not.toContain("MARKER");
  });

  it("the longest name and numbers fit into the form", async () => {
    const counts = ITEMS.map((item) => ({ item, count: 9999, age: 86_400, how: "typed", at_least: false }));
    expect(read(await send(ann!, "/join", { name: "\u{1F341}".repeat(20), counts: sent(counts), code: "AAAA-AAAA" }))).toEqual({ party: null, refused: "unknown" });
    expect((await send(ann!, "/make", { ...good, more: "x".repeat(2000) })).status).toBe(413);
  });
});

describe("nobody but the player's own page", () => {
  it("another site's, another account's, one without a sign-in, another way of asking", async () => {
    const code = await make(ann!);
    for (const path of ["", "/make", "/join", "/leave", "/close"]) {
      const fields = { name: "x", counts: sent(), code };
      for (const origin of ["https://evil.example", "null", null]) expect((await send(ann!, path, fields, { origin })).status, path).toBe(403);
      expect((await send({ ...ben!, account: ann!.account }, path, fields)).status, path).toBe(409);
      expect((await send({ who: server.visitor(), account: ann!.account }, path, fields)).status, path).toBe(401);
      expect((await send(ann!, path, fields, { headers: { "content-type": "application/json" } })).status, path).toBe(415);
      expect((await ann!.who.go(`/party${path}`)).status, path).toBe(405);
    }
    expect([await members(), await requests(ann!), await requests(ben!)]).toEqual([[ann!.account], 1, 0]);
  });

  it("nobody who has still to agree to the site's terms, who can only leave, and of whom nothing is kept", async () => {
    const player = await signedIn(site);
    for (const path of ["", "/make", "/join", "/close"]) expect((await send(player, path, { name: "x", counts: sent(), code: "AAAAAAAA" })).status, path).toBe(403);
    expect(await database.ask("select from players where id = $1", [player.account])).toEqual([]);
    const kept = () => database.ask("select from players where id = $1 union all select from party_requests_of_accounts union all select from party_requests union all select from party_members", [player.account]);
    expect((await send(player, "/leave")).status).toBe(204);
    expect(await kept()).toEqual([]);
    // One who is in a party from before they were asked gets out of it, and that is not counted either.
    await database.ask("with p as (insert into players values ($1)), made as (insert into parties (code) values ('AAAAAAAA') returning id) select from made", [player.account]);
    await database.ask("insert into party_members (account, party, name, maker, counts) select $1, id, 'x', true, '{}' from parties", [player.account]);
    expect((await send(player, "/leave")).status).toBe(204);
    expect((await kept()).length).toBe(1); // the row in players, from before
  });
});

it("says which limit is reached, and leaving goes on", async () => {
  await make(ann!);
  await database.ask("update party_requests_of_accounts set requests = $1", [PARTY.accountADay]);
  const told = ({ status, html }: Answer) => [status, JSON.parse(html)];
  expect(told(await send(ann!, ""))).toEqual([429, { limit: "account" }]);
  expect(told(await send(ann!, "", { counts: "MARKER" }))).toEqual([429, { limit: "account" }]); // no way round it
  await database.ask("update party_requests set requests = $1", [PARTY.site]);
  expect(told(await send(ben!, "/make", { name: "Ben", counts: sent() }))).toEqual([429, { limit: "site" }]);
  expect((await send(ann!, "/leave")).status).toBe(204);
  expect(await members()).toEqual([]);
});

describe("it answers within 1.5 seconds, and says that it cannot", () => {
  /** @param most milliseconds, with a little for the way there and back */
  async function slow(path: string, most = PARTY.time + 500): Promise<void> {
    const from = performance.now();
    expect(await send(ann!, path, { name: "x", counts: sent(), code: "AAAAAAAA" })).toMatchObject({ status: 503, html: "", cookies: [] });
    const took = performance.now() - from;
    expect(took).toBeGreaterThan(PARTY.time - 200);
    expect(took).toBeLessThan(most);
  }

  it("when the database is silent", async () => {
    await make(ann!);
    silent.silence();
    try {
      await Promise.all(["", "/make", "/leave"].map((path) => slow(path)));
    } finally {
      silent.speak();
    }
    await expect.poll(() => send(ann!, "").then(({ status }) => status), { timeout: 10_000 }).toBe(200);
  });

  it("when somebody else holds the row that it needs, and nothing is done afterwards", async () => {
    await make(ann!);
    const held = new pg.Client(database.address);
    await held.connect();
    try {
      await held.query("begin");
      await held.query("select from party_members for update");
      await slow("");
      await held.query("rollback");
    } finally {
      await held.end();
    }
    expect(read(await send(ann!, "")).party!.members[0]!.counts[0]!.count).toBe(5);
  });

  it("when the request cannot be counted, and Postgres goes on with nothing afterwards that would hold the connection", async () => {
    await make(ann!);
    const held = new pg.Client(database.address);
    await held.connect();
    try {
      await held.query("begin");
      await held.query("select from party_requests for update");
      await slow("");
      const goesOn = () => database.ask("select from pg_stat_activity where datname = current_database() and state <> 'idle' and wait_event_type = 'Lock'");
      await expect.poll(async () => (await goesOn()).length, { timeout: 1000 }).toBe(0);
    } finally {
      await held.query("rollback");
      await held.end();
    }
    expect([(await send(ann!, "")).status, await requests(ann!)]).toEqual([200, 2]);
  });

  it("when the sign-in must be renewed and does not answer: the player stays signed in", async () => {
    ann!.who.expire();
    const before = new Map(ann!.who.cookies);
    between.instead = () => "nothing";
    await slow("");
    expect(ann!.who.cookies).toEqual(before);
  });
});

describe("the player is out of the party", () => {
  it.each(["/sign-out", "/sign-out/everywhere"] as const)("after %s, which is no request of a party", async (path) => {
    await join(ben!, await make(ann!));
    expect((await ann!.who.signOut(path, ann!.account)).status).toBe(303);
    expect([await names(ben!), await requests(ann!)]).toEqual([["Ben"], 1]);
  });

  it("not after a sign-out of a page of another account, nor of another site", async () => {
    await make(ann!);
    await ann!.who.signOut("/sign-out", ben!.account);
    await ann!.who.go("/sign-out", { method: "POST", origin: "https://evil.example", headers: FORM, body: `account=${ann!.account}` });
    expect(await members()).toEqual([ann!.account]);
  });

  it("and is signed out also when the database does not answer", async () => {
    silent.silence();
    try {
      expect(await ann!.who.signOut("/sign-out", ann!.account)).toMatchObject({ status: 303 });
    } finally {
      silent.speak();
    }
    expect(accountOn(await ann!.who.go("/"))).toBeUndefined();
  });

  it("15 minutes after a sign-out that the database did not take in, of which the log says no more than that", async () => {
    await join(ben!, await make(ann!, "MARKER"));
    await database.ask("alter table party_members rename to elsewhere");
    try {
      expect((await ann!.who.signOut("/sign-out", ann!.account)).status).toBe(303);
    } finally {
      await database.ask("alter table elsewhere rename to party_members");
    }
    expect(accountOn(await ann!.who.go("/"))).toBeUndefined();
    expect(server.next.output).toMatch(/whoever signed out could not be taken out of their party error=\w+ code=42P01$/m);
    expect(await names(ben!)).toEqual(["MARKER", "Ben"]);
    await database.ask("update party_members set asked_at = asked_at - interval '15 minutes' where account = $1", [ann!.account]);
    expect(await names(ben!)).toEqual(["Ben"]);
  });

  it("when the account is deleted, and a request that comes then hears that nobody is signed in", async () => {
    await join(ben!, await make(ann!));
    await database.ask("delete from auth.users where id = $1", [ann!.account]);
    expect(await names(ben!)).toEqual(["Ben"]);
    expect((await send(ann!, "/make", { name: "Ann", counts: sent() })).status).toBe(401);
    expect(await database.ask("select from players where id = $1", [ann!.account])).toEqual([]);
  });
});

describe("/health", () => {
  const health = async () => (await server.visitor().go("/health")).status;
  /** A party that is over and a picture that is too old, both still in the tables. */
  async function old(): Promise<void> {
    await make(ann!);
    await database.ask("update parties set made_at = now() - interval '2 hours'");
    const id = randomUUID();
    await database.ask("insert into feedback (id, account, kind, words, details) values ($1, $2, 'problem', 'x', '{}')", [id, ann!.account]);
    await database.ask("insert into feedback_pictures (feedback, png, width, height, bytes, created_at) values ($1, 'x', 1, 1, 1, now() - interval '400 days')", [id]);
  }
  const left = async () => [(await database.ask("select from parties")).length, (await database.ask("select from feedback_pictures")).length];

  it("deletes the parties that are over and the pictures that are too old", async () => {
    await old();
    expect([await left(), await health(), await left()]).toEqual([[1, 1], 200, [0, 0]]);
  });

  it.each([["parties", "party_requests_of_accounts", [0, 0]], ["pictures", "feedback_pictures", [0, 1]]])("when that of the %s fails, the other is done, and it says that something is wrong", async (_, table, after) => {
    await old();
    await database.ask(`alter table ${table} rename to elsewhere`);
    try {
      expect(await health()).toBe(503);
    } finally {
      await database.ask(`alter table elsewhere rename to ${table}`);
    }
    expect(await left()).toEqual(after);
  });
});

it("the player's page says when it is drawn whether they are in a party, and opens also when that cannot be said", async () => {
  const says = async ({ who }: Player) => { const { status, html } = await who.go("/"); return [status, /\\"partyEndsIn\\":(null|\d+)/.exec(html)?.[1]]; };
  await make(ann!);
  expect([await says(ann!), await says(ben!)]).toEqual([[200, expect.stringMatching(/^5[34]\d\d$/)], [200, "null"]]);
  expect(await requests(ben!)).toBe(0);
  await database.ask("alter table party_members rename to elsewhere");
  try {
    expect(await says(ann!)).toEqual([200, "null"]);
  } finally {
    await database.ask("alter table elsewhere rename to party_members");
  }
});

it("neither the app nor Postgres writes anything of a player, also when the database fails", async () => {
  const code = await make(ann!, "MARKER Ann");
  await join(ben!, code, "MARKER Ben");
  await send(ann!, "", { counts: sent(dust(1)) });
  const all = () => Promise.all([make(ann!, "MARKER Ann").then(() => 200, () => 503), join(ben!, code, "MARKER Ben").then(({ status }) => status), send(ann!, "", { counts: sent(dust(4321)) }).then(({ status }) => status)]);
  // The questions with the name, the code and the numbers in them are refused by Postgres, and then get no answer at all.
  await database.ask("alter table party_members rename to elsewhere");
  try {
    expect(await all()).toEqual([503, 503, 503]);
  } finally {
    await database.ask("alter table elsewhere rename to party_members");
  }
  silent.silence();
  try {
    expect(await all()).toEqual([503, 503, 503]);
  } finally {
    silent.speak();
  }
  for (const output of [server.next.output, postgres.program.output]) for (const what of [code, "4321"]) expect(output).not.toContain(what);
  expect(server.leaks()).toEqual([]);
  expect(postgres.program.output).not.toContain("MARKER");
  for (const { account } of [ann!, ben!]) expect(postgres.program.output).not.toContain(account);
});
