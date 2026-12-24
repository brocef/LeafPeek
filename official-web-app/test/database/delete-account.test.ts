// Deleting an account: all of it, nobody else's, and what the page hears when Supabase is away.
import { randomUUID } from "node:crypto";
import { request } from "node:http";
import { afterAll, beforeAll, beforeEach, expect, inject, it } from "vitest";
import { Between } from "../between.ts";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer, type DiscordPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";
import { accountOn, type Answer, ONLY_NOW, type Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
const between = new Between();
let database: Database;
let accounts: Database;
let server: Server;
let visitor: Visitor;
let player: DiscordPlayer;
let account: string;

beforeAll(async () => {
  await between.open();
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address, { SUPABASE_URL: between.address, SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, NODE_OPTIONS: `--import ${new URL("../less-time.mjs", import.meta.url)}` });
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
  await between.close();
});
beforeEach(async () => {
  between.instead = () => undefined;
  player = server.discord.player = newPlayer();
  visitor = await signedIn();
  account = accountOn(await visitor.go("/"))!;
});

async function signedIn(): Promise<Visitor> {
  const one = server.visitor();
  await one.signIn(server.discord);
  return one;
}
const remove = (who: Visitor, named: string | null = account): Promise<Answer> =>
  who.go("/delete-account", { method: "POST", headers: FORM, body: String(new URLSearchParams(named === null ? {} : { account: named })) });
const news = (who: Visitor) => who.go("/news", { method: "POST" });

/** The tables of both databases in which one of these words stands. */
async function where(...words: string[]): Promise<string[]> {
  const found: string[] = [];
  for (const one of [accounts, database]) {
    for (const { name } of await one.ask("select format('%I.%I', schemaname, tablename) as name from pg_tables where schemaname not in ('pg_catalog', 'information_schema') order by 1")) {
      const [{ is }] = await one.ask(`select exists (select from ${name} as one, unnest($1::text[]) as word where strpos(one::text, word) > 0) as is`, [words]);
      if (is) found.push(name);
    }
  }
  return found;
}
const isThere = async (id = account) => (await accounts.ask("select from auth.users where id = $1", [id])).length === 1;

it("leaves no row that names the player, and the sign-in's cookies go", async () => {
  const second = await signedIn();
  const words = [account, player.id, player.username, player.global_name, ...(await accounts.ask("select id from auth.sessions where user_id = $1", [account])).map(({ id }) => id)];
  expect(await where(...words)).toEqual(["auth.identities", "auth.mfa_amr_claims", "auth.refresh_tokens", "auth.sessions", "auth.users"]);
  const { session } = visitor;
  expect(await remove(visitor)).toMatchObject({ status: 204, to: null });
  expect(visitor.names).toEqual(ONLY_NOW);
  expect(await where(...words)).toEqual([]);
  visitor.session = session;
  for (const old of [visitor, second]) expect(await news(old)).toMatchObject({ status: 401, news: { account: null } });
});

it("lets the same Discord player come back, with a new account", async () => {
  await remove(visitor);
  const again = accountOn(await (await signedIn()).go("/"));
  expect(again).toMatch(/^[0-9a-f-]{36}$/);
  expect(again).not.toBe(account);
});

it("deletes with a pass that has run out, too", async () => {
  visitor.expire();
  expect(await remove(visitor)).toMatchObject({ status: 204 });
  expect([await isThere(), visitor.names]).toEqual([false, ONLY_NOW]);
});

it("deletes neither account when the page shows another than the cookie's, or none", async () => {
  const ann = account;
  server.discord.player = newPlayer();
  const bob = await signedIn();
  const his = accountOn(await bob.go("/"))!;
  for (const named of [ann, randomUUID(), "", "x", null]) expect(await remove(bob, named), String(named)).toMatchObject({ status: 409, cookies: [] });
  expect([await isThere(ann), await isThere(his)]).toEqual([true, true]);
  expect(await remove(bob, his)).toMatchObject({ status: 204 });
  expect([await isThere(ann), await isThere(his)]).toEqual([true, false]);
  expect((await news(visitor)).status).toBe(204);
});

it("deletes nothing for who is not signed in, whatever account they name", async () => {
  const { session } = visitor;
  await visitor.signOut();
  visitor.session = session; // an old cookie, whose pass still counts for an hour
  for (const who of [server.visitor(), visitor]) expect(await remove(who)).toMatchObject({ status: 401 });
  expect(await isThere()).toBe(true);
});

it.each(["https://evil.example", "https://sub.play.example", "null", null])("deletes nothing for a page of %s", async (origin) => {
  expect(await visitor.go("/delete-account", { method: "POST", origin, headers: FORM, body: `account=${account}` })).toMatchObject({ status: 403, cookies: [] });
  expect((await news(visitor)).status).toBe(204);
});

it("deletes nothing for another kind of request", async () => {
  expect((await visitor.go(`/delete-account?account=${account}`)).status).toBe(405);
  for (const [headers, body, status] of [[{ "content-type": "application/json" }, JSON.stringify({ account }), 415], [{ "content-type": "text/plain" }, `account=${account}`, 415],
    [FORM, `account=${account}&more=${"x".repeat(1000)}`, 413]] as const) {
    expect(await visitor.go("/delete-account", { method: "POST", headers, body })).toMatchObject({ status, cookies: [] });
  }
  expect((await news(visitor)).status).toBe(204);
});

it("a player's own pass opens none of the administrator's addresses", async () => {
  const answer = await fetch(`${inject("auth")}/admin/users/${account}`, { method: "DELETE", headers: { authorization: `Bearer ${visitor.session!.access_token}` } });
  expect(answer.status).toBe(403);
  expect(await isThere()).toBe(true);
});

it("pressed twice at the same moment, says both times that it is done", async () => {
  const twin = server.visitor();
  for (const [name, value] of visitor.cookies) twin.cookies.set(name, value);
  expect((await Promise.all([remove(visitor), remove(twin)])).map(({ status }) => status)).toEqual([204, 204]);
  expect(await isThere()).toBe(false);
});

it("says that it is done when the account was gone before, but not of another account than the page's", async () => {
  await accounts.ask("delete from auth.users where id = $1", [account]);
  expect(await remove(visitor, randomUUID())).toMatchObject({ status: 401 });
  const other = server.visitor();
  server.discord.player = newPlayer();
  await other.signIn(server.discord);
  const { session } = other;
  await accounts.ask("delete from auth.users where id = $1", [session!.user.id]);
  expect(await remove(other, session!.user.id)).toMatchObject({ status: 204 });
  expect(other.names).toEqual(ONLY_NOW);
});

const ways: [string, () => Promise<void> | void, () => Promise<void> | void][] = [
  ["answers 500", () => { between.instead = () => ({ status: 500, body: '{"code":"unexpected_failure","message":"MARKER"}' }); }, () => undefined],
  ["never answers", () => { between.instead = () => "nothing"; }, () => undefined],
  ["refuses connections", () => between.close(), () => between.open()],
  ["refuses our key", () => { between.instead = (path) => (path.startsWith("/admin/") ? { status: 401, body: '{"code":"no_authorization","message":"MARKER"}' } : undefined); }, () => undefined],
  ["never answers to the deletion itself", () => { between.instead = (path) => (path.startsWith("/admin/") ? "nothing" : undefined); }, () => undefined],
];
it.each(ways)("when Supabase %s, nothing is deleted, no cookie changes, and a second try works", async (_, goAway, comeBack) => {
  const before = new Map(visitor.cookies);
  await goAway();
  try {
    expect(await remove(visitor)).toMatchObject({ status: 503, cookies: [] });
  } finally {
    between.instead = () => undefined;
    await comeBack();
  }
  expect(visitor.cookies).toEqual(before);
  expect(await isThere()).toBe(true);
  expect(await remove(visitor)).toMatchObject({ status: 204 });
  expect(await isThere()).toBe(false);
});

it.each(["good", "run out"])("when Supabase deletes and its answer is lost, a second try says that it is done, with a pass that was %s", async (kind) => {
  let lost: Promise<unknown> | undefined;
  let questions = 0;
  between.instead = (path) => {
    // The library looks the account up first, and then deletes it at the same address.
    if (!path.startsWith("/admin/users/") || (questions += 1) < 2) return undefined;
    lost ??= new Promise((done) => request(inject("auth") + path, { method: "DELETE", headers: { authorization: `Bearer ${DEVELOPMENT_KEY}` } }, (answer) => answer.resume().once("end", () => done(undefined))).end());
    return "nothing";
  };
  if (kind === "run out") visitor.expire();
  const before = visitor.session!;
  const answer = await remove(visitor);
  expect([answer.status, answer.cookies.length > 0]).toEqual([503, kind === "run out"]); // the renewed pass comes along
  await lost;
  between.instead = () => undefined;
  expect(await isThere()).toBe(false);
  if (kind === "good") expect(visitor.session).toEqual(before);
  expect(await remove(visitor)).toMatchObject({ status: 204 });
  expect(visitor.names).toEqual(ONLY_NOW);
});

it("nobody can say whether it is done when the browser still has only the pass that had run out", async () => {
  visitor.expire();
  const { session } = visitor;
  expect(await remove(visitor)).toMatchObject({ status: 204 });
  visitor.session = session; // as when that answer never came
  expect(await remove(visitor)).toMatchObject({ status: 401 });
  expect(await isThere()).toBe(false);
});

it.each([1, 2])("another press that is quicker, just before question %d to the administrator's address, is as good", async (before) => {
  let questions = 0;
  between.instead = async (path) => {
    if (path.startsWith("/admin/users/") && (questions += 1) === before) await accounts.ask("delete from auth.users where id = $1", [account]);
    return undefined;
  };
  expect(await remove(visitor)).toMatchObject({ status: 204 });
  expect([visitor.names, questions]).toEqual([ONLY_NOW, before]);
});

it.each(["is there", "is gone"])("a pass that somebody made themselves does nothing, for an account that %s", async (kind) => {
  if (kind === "is gone") await accounts.ask("delete from auth.users where id = $1", [account]);
  const stranger = server.visitor();
  const { access_token } = visitor.session!;
  stranger.session = { ...visitor.session!, access_token: `${access_token.slice(0, access_token.lastIndexOf(".") + 1)}${"A".repeat(43)}`, refresh_token: "made-up" };
  expect(await remove(stranger)).toMatchObject({ status: 401 });
  expect(await isThere()).toBe(kind === "is there");
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.next.output).toContain("an account could not be deleted");
  expect(server.leaks()).toEqual([]);
});
