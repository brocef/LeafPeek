// The app on Supabase's own Postgres: as the user that the owner makes in the SQL Editor, who can do no more than the app needs, and with
// tables that Supabase's web access cannot reach.
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { randomUUID } from "node:crypto";
import pg from "pg";
import { afterAll, beforeAll, describe, expect, it, onTestFinished } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { checkNumber, NUMBER, openPool } from "../../shared/database.ts";
import { StartProblem } from "../../shared/start.ts";
import { stepping } from "../stepping.ts";
import { whatIsOpen } from "../../scripts/site/closed.ts";
import { saveAgreement, standingOf } from "../../shared/agreement-store.ts";
import { readDetails } from "../../shared/feedback.ts";
import { feedbackOf, saveFeedback, setState } from "../../shared/feedback-store.ts";
import { ITEMS, noCount, PARTY } from "../../shared/party.ts";
import { askParty, joinParty, leaveParty, makeParty } from "../../shared/party-store.ts";
import { picturesKept, savePicture } from "../../shared/picture-store.ts";
import { changePassword, makePlayers, makeUser, newPassword, USER } from "../../scripts/site/user.ts";
import { startPostgres, type Postgres } from "../postgres.ts";

const password = newPassword();
let postgres: Postgres;
let owner: string; // the address of the user as whom the SQL Editor works
let ours: string;

beforeAll(async () => {
  postgres = await startPostgres("supabase");
  owner = postgres.address("postgres");
  ours = as(password);
  await ask(owner, makeUser(password));
  // The sign-in program's own user, as whom it deletes an account. The image gives it no password.
  await ask(Object.assign(new URL(owner), { username: "supabase_admin" }).href, "alter role supabase_auth_admin password 'only-for-development'");
  await migrate(ours);
}, 120_000);
afterAll(() => postgres?.stop());

const as = (secret: string) => Object.assign(new URL(owner), { username: USER, password: secret }).href;

const GUIDE = readFileSync(new URL("../../docs/official-site.md", import.meta.url), "utf8");
/** The text for the SQL Editor in the operator's documents that holds this. */
function textWith(part: string): string {
  const found = [...GUIDE.matchAll(/^```sql\n([\s\S]*?)^```$/gm)].map(([, text]) => text!).filter((text) => text.includes(part));
  expect(found, part).toHaveLength(1);
  return found[0]!;
}

async function ask(address: string, question: string): Promise<any[]> {
  const client = new pg.Client({ connectionString: address });
  await client.connect();
  return client.query(question).then(({ rows }) => rows).finally(() => client.end());
}

/** Runs these after the app's own migrations. Afterwards the database is as it was. */
async function migrateWith(...files: string[]): Promise<void> {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  onTestFinished(async () => {
    rmSync(folder, { recursive: true, force: true });
    await ask(ours, `drop table if exists made_up; delete from migrations where number > ${NUMBER}`);
  });
  cpSync(fileURLToPath(new URL("../../database/migrations/", import.meta.url)), folder, { recursive: true });
  files.forEach((sql, index) => writeFileSync(join(folder, `${String(NUMBER + 1 + index).padStart(4, "0")}-new.sql`), sql));
  await migrate(ours, folder);
}

it("the app finds the database at its number", async () => {
  const pool = openPool(ours, 5000);
  await checkNumber(pool).finally(() => pool.end());
});

it("a migration may take longer than the user's limit", async () => {
  expect(await ask(ours, "show statement_timeout")).toEqual([{ statement_timeout: "5s" }]);
  await migrateWith("select pg_sleep(6);");
});

it.each(["select * from auth.users", "create role another", "create schema another", "set role postgres", "set role service_role"])("the user may not: %s", async (question) => {
  await expect(ask(ours, question)).rejects.toMatchObject({ code: "42501" });
});

it("the text holds no password, and one that is run again says that the user is there", async () => {
  expect(password).toMatch(/^[0-9a-f]{64}$/);
  expect(makeUser(password) + changePassword(password)).not.toContain(password);
  await expect(ask(owner, makeUser(newPassword()))).rejects.toMatchObject({ code: "42710" });
  expect(await ask(ours, "select 1 as one")).toEqual([{ one: 1 }]);
});

it("another password takes the place of the first", async () => {
  const another = newPassword();
  await ask(owner, changePassword(another));
  try {
    expect(await ask(as(another), "select 1 as one")).toEqual([{ one: 1 }]);
    await expect(ask(ours, "select 1")).rejects.toMatchObject({ code: "28P01" });
  } finally {
    await ask(owner, changePassword(password));
  }
});

it("after all migrations nothing is open", async () => {
  expect(await whatIsOpen(ours)).toEqual([]);
});

it("a migration that forgets to close its table is found", async () => {
  await migrateWith("create table made_up (a int);");
  expect(await whatIsOpen(ours)).toEqual(["The table made_up has no row level security."]);
});

it("a right on a single column is found", async () => {
  await migrateWith("create table made_up (a int, b int); alter table made_up enable row level security; grant select (a) on made_up to anon;");
  expect(await whatIsOpen(ours)).toEqual(["anon has the right SELECT on made_up."]);
});

it("a table that somebody makes in Supabase's pages is found, with the rights that Supabase gives", async () => {
  await ask(owner, "create table by_hand (a int)");
  onTestFinished(async () => { await ask(owner, "drop table by_hand"); });
  const open = await whatIsOpen(ours);
  expect(open).toContain("The table by_hand has no row level security.");
  for (const role of ["anon", "authenticated", "service_role"]) expect(open).toContain(`${role} has the right SELECT on by_hand.`);
});

describe("what players send hangs on their account", () => {
  /** An account as the sign-in program makes one, in the part that matters here. */
  const account = async () => {
    const id = randomUUID();
    await ask(admin(), `insert into auth.users (id) values ('${id}')`);
    return id;
  };
  const admin = () => Object.assign(new URL(owner), { username: "supabase_auth_admin" }).href;
  const feedback = (of: string) => ({ id: randomUUID(), account: of, kind: "idea" as const, words: "x", details: readDetails({}) });

  it("and goes with it, but nobody else's does; what arrives afterwards is not saved", async () => {
    const [ann, bob] = [await account(), await account()];
    const pool = openPool(ours, 5000);
    try {
      for (const of of [ann, ann, bob]) expect(await saveFeedback(pool, feedback(of))).toBe("saved");
      const mine = feedback(bob);
      await saveFeedback(pool, mine);
      expect(await setState(pool, mine.id, "done")).toBe(true);
      await ask(admin(), `delete from auth.users where id = '${ann}'`);
      expect(await ask(ours, "select id from players")).toEqual([{ id: bob }]);
      expect([(await feedbackOf(pool, ann)).length, (await feedbackOf(pool, bob)).length]).toEqual([0, 2]);
      expect(await saveFeedback(pool, feedback(ann))).toBe("gone");
      expect(await saveFeedback(pool, feedback(randomUUID()))).toBe("gone");
      expect((await ask(ours, "select id from players")).length).toBe(1);
    } finally {
      await pool.end();
    }
  });

  it("and a player's party too, as the sign-in program deletes the account: the others stay in it, and it goes with the last", async () => {
    const [ann, bob] = [await account(), await account()];
    const pool = openPool(ours, 5000);
    const entry = { name: "x", counts: ITEMS.map(noCount) };
    const until = Date.now() + 10_000;
    try {
      const made = await makeParty(pool, ann, entry, until) as { code: string };
      await joinParty(pool, bob, made.code, entry, until);
      await ask(admin(), `delete from auth.users where id = '${ann}'`);
      expect(await askParty(pool, bob, undefined, until)).toMatchObject({ party: { members: [{ you: true }] } });
      expect(await makeParty(pool, ann, entry, until)).toBe("gone");
      await ask(admin(), `delete from auth.users where id = '${bob}'`);
      for (const table of ["parties", "party_members", "party_requests_of_accounts"]) expect(await ask(ours, `select from ${table}`), table).toEqual([]);
    } finally {
      await pool.end();
    }
  });

  it("and a picture goes with the account too, as the sign-in program deletes it", async () => {
    const [ann, bob] = [await account(), await account()];
    const pool = openPool(ours, 5000);
    try {
      for (const of of [ann, bob]) {
        const problem = { ...feedback(of), kind: "problem" as const };
        await saveFeedback(pool, problem);
        expect(await savePicture(pool, problem.id, of, { png: Buffer.from("x"), width: 1, height: 1 })).toBe("saved");
      }
      await ask(admin(), `delete from auth.users where id = '${ann}'`);
      expect(await picturesKept(pool)).toEqual({ pictures: 1, bytes: 1 });
      expect(await ask(ours, "select account from feedback join feedback_pictures on feedback = id")).toEqual([{ account: bob }]);
      await ask(admin(), `delete from auth.users where id = '${bob}'`);
      expect(await picturesKept(pool)).toEqual({ pictures: 0, bytes: 0 });
    } finally {
      await pool.end();
    }
  });

  it("and goes also when the account is deleted between two questions of a send", async () => {
    for (const before of ["insert into players", "insert into feedback"]) {
      const ann = await account();
      const pool = openPool(ours, 5000);
      try {
        await saveFeedback(pool, feedback(ann)); // so that the account is among the players already
        const slow = stepping(pool, (question) => (question.startsWith(before) ? ask(admin(), `delete from auth.users where id = '${ann}'`) : undefined));
        expect(await saveFeedback(slow, feedback(ann)), before).toBe("gone");
        expect(await ask(ours, `select id from players where id = '${ann}' union all select id from feedback where account = '${ann}'`)).toEqual([]);
      } finally {
        await pool.end();
      }
    }
  });
});

describe("the operator's texts about parties, as the user of the SQL Editor", () => {
  const admin = () => Object.assign(new URL(owner), { username: "supabase_auth_admin" }).href;
  const entry = { name: "x", counts: ITEMS.map(noCount) };
  const soon = () => Date.now() + 10_000;
  let pool: pg.Pool;
  let ann: string;
  let bob: string;
  beforeAll(async () => {
    pool = openPool(ours, 5000);
    [ann, bob] = [randomUUID(), randomUUID()];
    await ask(admin(), `insert into auth.users (id) values ('${ann}'), ('${bob}')`);
  });
  afterAll(async () => {
    await pool.end();
    await ask(admin(), `delete from auth.users where id in ('${ann}', '${bob}')`);
    await ask(ours, "delete from party_requests");
  });
  /** Afterwards the user has no more rights than before. */
  const run = async (text: string) => {
    await ask(owner, text);
    expect(await ask(owner, "select pg_has_role('postgres', 'leafpeek_app', 'usage') as has")).toEqual([{ has: false }]);
    for (const change of ["insert into party_requests values ('2020-01-01', 1)", "delete from parties"]) await expect(ask(owner, change), change).rejects.toMatchObject({ code: "42501" });
  };
  const used = async () => (await ask(owner, "select sum(requests)::int as used from party_requests"))[0].used;

  it("close the feature at once, also twice, but for leaving, and open it again with what was used before", async () => {
    const close = textWith("insert into party_requests"), open = textWith("update party_requests");
    await run(close); // on a day without any request yet
    expect(await makeParty(pool, ann, entry, soon())).toBe("site");
    await run(open);
    expect(await makeParty(pool, ann, entry, soon())).toMatchObject({ party: { maker: true } });
    const before = await used();
    for (const _ of [1, 2]) await run(close);
    expect(await used()).toBe(before + PARTY.site);
    expect([await askParty(pool, ann, undefined, soon()), await leaveParty(pool, ann, soon())]).toEqual(["site", "left"]);
    await run(open);
    expect(await used()).toBe(before);
    expect(await askParty(pool, ann, undefined, soon())).toEqual({ party: null });
  });

  it("delete all parties and the accounts' numbers of requests", async () => {
    const { code } = await makeParty(pool, ann, entry, soon()) as { code: string };
    await joinParty(pool, bob, code, entry, soon());
    await run(textWith("delete from parties"));
    for (const table of ["parties", "party_members", "party_requests_of_accounts"]) expect(await ask(ours, `select from ${table}`), table).toEqual([]);
  });

  it("show how much is used, and what is kept of one account", async () => {
    await makeParty(pool, ann, entry, soon());
    const line = (part: string) => GUIDE.match(new RegExp(`\`(select [^\`]*${part}[^\`]*;)\``))![1]!.replace("<account number>", ann);
    expect(await ask(owner, line("from party_requests order"))).toEqual([{ day: expect.any(Date), requests: expect.any(Number) }]);
    expect(await ask(owner, line("from party_members"))).toEqual([{ name: "x", maker: true, counts: {}, joined_at: expect.any(Date), asked_at: expect.any(Date) }]);
    expect(await ask(owner, line("from party_requests_of_accounts"))).toEqual([{ day: expect.any(Date), requests: 1 }]);
  });
});

describe("what a player agreed to", () => {
  const admin = () => Object.assign(new URL(owner), { username: "supabase_auth_admin" }).href;
  const account = async () => {
    const id = randomUUID();
    await ask(admin(), `insert into auth.users (id) values ('${id}')`);
    return id;
  };
  let pool: pg.Pool;
  beforeAll(() => { pool = openPool(ours, 5000); });
  afterAll(() => pool.end());

  it("is shown to the operator by the query of the documents, in the SQL Editor, and to nobody over the web", async () => {
    const id = await account();
    await saveAgreement(pool, id, { terms: 1, privacy: 2 });
    // It is no superuser, and reads the table all the same: Supabase lets it read every one, and the row level security does not hold it.
    expect(await ask(owner, "select rolsuper, rolbypassrls, pg_has_role(oid, 'pg_read_all_data', 'usage') as reads_all from pg_roles where rolname = current_user")).toEqual([{ rolsuper: false, rolbypassrls: true, reads_all: true }]);
    const query = textWith("from agreements");
    expect(query).toContain("<account number>");
    expect(await ask(owner, query.replace("<account number>", id))).toEqual([{ account: id, terms: 1, privacy: 2, agreed_at: expect.any(Date) }]);
    expect(await whatIsOpen(ours)).toEqual([]);
    // The line for an Editor whose user may not, should Supabase change that.
    const line = GUIDE.match(/`(grant [^`]+;)`/)![1]!;
    await ask(owner, line);
    await ask(owner, "revoke leafpeek_app from postgres");
  });

  it("goes with the account, and the first answer stays", async () => {
    const [ann, bob] = [await account(), await account()];
    for (const id of [ann, bob]) expect(await saveAgreement(pool, id, { terms: 1, privacy: 1 })).toBe("saved");
    const first = await ask(ours, `select * from agreements where account = '${bob}'`);
    expect(await saveAgreement(pool, bob, { terms: 2, privacy: 2 })).toBe("saved");
    expect(await ask(ours, `select * from agreements where account = '${bob}'`)).toEqual(first);
    await ask(admin(), `delete from auth.users where id = '${ann}'`);
    expect([await standingOf(pool, ann), await standingOf(pool, bob)]).toEqual([{ agreed: false, sent: false }, { agreed: true, sent: false }]);
  });

  it.each(["insert into players", "insert into agreements"])("is not kept when the account goes just before \"%s\"", async (before) => {
    const ann = await account();
    if (before.endsWith("agreements")) await ask(ours, `insert into players (id) values ('${ann}')`);
    const slow = stepping(pool, (question) => (question.startsWith(before) ? ask(admin(), `delete from auth.users where id = '${ann}'`) : undefined));
    expect(await saveAgreement(slow, ann, { terms: 1, privacy: 1 })).toBe("gone");
    expect(await ask(ours, `select id from players where id = '${ann}' union all select account from agreements where account = '${ann}'`)).toEqual([]);
  });
});

describe("the table of players is the operator's", () => {
  const OF_PLAYERS = 4; // the migration that looks for it

  it("its text can be run again, and changes nothing", async () => {
    const all = () => ask(owner, "select relacl::text, relrowsecurity, (select json_agg(p) from pg_policies p where tablename = 'players') as policies, (select json_agg(conname order by conname) from pg_constraint where conrelid = c.oid) as rules from pg_class c where oid = 'public.players'::regclass");
    const before = await all();
    await ask(owner, makePlayers);
    expect(await all()).toEqual(before);
  });

  /** A database of its own on this Postgres would have no schema "auth", so the one there is goes back to before the migration, and comes back afterwards. */
  const without = async (change: string, then: (failure: Error | undefined) => Promise<void> = async () => undefined) => {
    await ask(ours, `drop table party_requests, party_requests_of_accounts, party_members, parties, agreements, feedback_telling, feedback_pictures, feedback; delete from migrations where number >= ${OF_PLAYERS}`);
    await ask(owner, `drop table public.players; ${change}`);
    const tables = () => ask(owner, "select relname from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r' order by 1");
    try {
      const before = await tables();
      const failure = await migrate(ours).then(() => undefined, (error) => error as Error);
      expect(await tables()).toEqual(before);
      expect(await ask(ours, "select max(number) as number from migrations")).toEqual([{ number: OF_PLAYERS - 1 }]);
      await then(failure);
      return failure;
    } finally {
      await ask(ours, `drop table if exists party_requests, party_requests_of_accounts, party_members, parties, agreements, feedback_telling, feedback_pictures, feedback; delete from migrations where number >= ${OF_PLAYERS}`);
      await ask(owner, `drop table if exists public.players; ${makePlayers}`);
      await migrate(ours);
    }
  };

  it.each<[string, string, RegExp]>([
    ["none", "", /it is missing/],
    ["one without a pointer", `${makePlayers} alter table public.players drop constraint players_id_fkey;`, /does not point to the accounts/],
    ["one whose pointer keeps the row", `${makePlayers} alter table public.players drop constraint players_id_fkey, add constraint players_id_fkey foreign key (id) references auth.users (id);`, /does not point to the accounts/],
    ["one that our user may not point to", `${makePlayers} revoke references on public.players from ${USER};`, /the app may not use it/],
    ["one that our user may not add to", `${makePlayers} revoke insert on public.players from ${USER};`, /the app may not use it/],
    ["one that lets our user see nothing", `${makePlayers} drop policy ${USER} on public.players;`, /does not get through/],
    ["one that is open", `${makePlayers} alter table public.players disable row level security;`, /no row level security/],
    ["one with another key", `create table public.players (id uuid, one int primary key); grant select, insert, references on public.players to ${USER};`, /its key is not the column id/],
  ])("with %s the migration stops, says what to do, and changes nothing", async (_, change, sentence) => {
    const failure = await without(change);
    expect(failure).toBeInstanceOf(StartProblem);
    expect(failure!.message).toMatch(sentence);
    expect(failure!.message).toContain("npm run site -- players");
  });

  it.each<[string, string]>([["missing", ""], ["without a pointer", `${makePlayers} alter table public.players drop constraint players_id_fkey;`], ["closed to our user", `${makePlayers} revoke insert on public.players from ${USER};`]])(
    "what the migration says to do about one that is %s is enough", async (_, change) => {
      const failure = await without(change, async (failure) => {
        const drop = /drop table public\.players;/.exec(failure!.message)?.[0] ?? "";
        await ask(owner, drop + makePlayers);
        await migrate(ours);
      });
      expect(failure).toBeInstanceOf(StartProblem);
    });

  it("on a site that has the user already, the first text fails and the second is enough", async () => {
    await without("", async () => {
      await expect(ask(owner, makeUser(newPassword()))).rejects.toMatchObject({ code: "42710" });
      expect(await ask(owner, "select to_regclass('public.players') as there")).toEqual([{ there: null }]);
      await ask(owner, makePlayers);
      await migrate(ours);
    });
  });
});
