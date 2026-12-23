// The address that an open page asks for news: what it answers to whom, and that it changes nothing. test/database/sign-out.test.ts, attack.test.ts and
// database-away.test.ts try it beside the others.
import { afterAll, beforeAll, beforeEach, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { cookieOf, markOn, PLANTED, type Visitor } from "../visitor.ts";

const COOKIE = "__Host-leafpeek.session_token";
const VERSION = "0123456789ab";
const NOBODY = { status: 401, news: { account: null, version: VERSION }, cookies: [], html: "" };

let database: Database;
let server: Server;
let visitor: Visitor;
beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_VERSION: VERSION });
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  visitor = await signedIn();
});

async function signedIn(): Promise<Visitor> {
  const one = server.visitor();
  await one.signIn(server.discord);
  return one;
}
const tokenOf = (who: Visitor) => decodeURIComponent(who.cookies.get(COOKIE)!).split(".")[0]!;
const ask = (who: Visitor, options: { origin?: string | null; headers?: Record<string, string> } = {}) => who.go("/news", { method: "POST", ...options });
const rows = () => database.ask("select s.*, a.deleting_since from sign_in_sessions s join accounts a on a.id = s.account_id order by s.id");

it("names the account by its mark, and the version, in a header that no cache keeps; it changes no row and sets no cookie", async () => {
  await database.ask("update sign_in_sessions set expires_at = now() + interval '1 day' where token = $1", [tokenOf(visitor)]); // long due for a renewal
  const before = await rows();
  const mark = markOn(await visitor.go("/"));
  expect(mark).toMatch(/^[\w-]{22}$/);
  expect(await ask(visitor)).toMatchObject({ status: 204, news: { account: mark, version: VERSION }, cookies: [], html: "" }); // Visitor looks at the marks against caches
  expect(await rows()).toEqual(before);
});

it.each(["https://evil.example", "https://sub.play.example", "https://play.example.evil.example", "http://play.example", "https://play.example:444", "https://play.example/",
  "https://PLAY.example", "https://play.example\xA0", "https://play.example, https://play.example", "null", null])("tells a page of %s nothing", async (origin) => {
  expect(await ask(visitor, { origin })).toMatchObject({ status: 403, news: undefined, cookies: [], html: "" });
});

it("says that nobody is signed in to who has no cookie, or one that is not ours", async () => {
  expect(await ask(server.visitor())).toMatchObject(NOBODY);
  const value = visitor.cookies.get(COOKIE)!;
  for (const cookie of [`${COOKIE}=${value.split(".")[0]}`, `${COOKIE}=${value.split(".")[0]}.${"A".repeat(43)}%3D`, `${COOKIE}=x${value}`, `leafpeek.session_token=${value}`,
    ...PLANTED.map(([, plant]) => plant(cookieOf(visitor)))]) {
    expect(await ask(server.visitor(), { headers: { cookie } }), cookie.replace(value, "…")).toMatchObject(NOBODY);
  }
});

it("says so at once when the session has expired or was signed out, here or everywhere, and when its account is being deleted", async () => {
  const [other, expired] = [await signedIn(), await signedIn()];
  await database.ask("update sign_in_sessions set expires_at = now() - interval '1 second' where token = $1", [tokenOf(expired)]);
  expect(await ask(expired)).toMatchObject(NOBODY);
  const copy = server.visitor();
  copy.cookies.set(COOKIE, visitor.cookies.get(COOKIE)!);
  await visitor.signOut();
  expect(await ask(copy)).toMatchObject(NOBODY);
  expect((await ask(other)).status).toBe(204);
  await (await signedIn()).signOut("/sign-out/everywhere");
  expect(await ask(other)).toMatchObject(NOBODY);

  const deleting = await signedIn();
  await database.ask("update accounts set deleting_since = now() where name = $1", [server.discord.player.global_name]);
  expect(await ask(deleting)).toMatchObject(NOBODY);
});

it("tells nothing, and does not say that nobody is signed in, while the sessions cannot be read", async () => {
  await database.ask("alter table sign_in_sessions rename to away");
  try {
    for (const who of [visitor, server.visitor()]) {
      const { status, news } = await ask(who);
      // Without a cookie no database is needed to say that nobody is signed in.
      expect([status, news]).toEqual(who === visitor ? [503, undefined] : [401, NOBODY.news]);
    }
  } finally {
    await database.ask("alter table away rename to sign_in_sessions");
  }
  expect((await ask(visitor)).status).toBe(204);
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.leaks()).toEqual([]);
});
