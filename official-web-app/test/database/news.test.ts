// The address that an open page asks for news: what it answers to whom; and the renewal of a pass, which comes with any answer (proxy.ts). test/database/sign-out.test.ts, attack.test.ts and
// supabase-away.test.ts try it beside the others.
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { accountOn, nameOn, ONLY_NOW, type Visitor } from "../visitor.ts";

const VERSION = "0123456789ab";
const NOBODY = { status: 401, news: { account: null, version: VERSION }, html: "" };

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
  visitor = server.visitor();
  await visitor.signIn(server.discord);
});

const ask = (who: Visitor, options: { origin?: string | null; headers?: Record<string, string> } = {}) => who.go("/news", { method: "POST", ...options });
/** Another browser with the same cookies. */
function copyOf({ cookies }: Visitor): Visitor {
  const copy = server.visitor();
  for (const [name, value] of cookies) copy.cookies.set(name, value);
  return copy;
}

it("names the account and the version, in a header that no cache keeps, and sets no cookie", async () => {
  const account = accountOn(await visitor.go("/"));
  expect(account).toBe(visitor.session!.user.id);
  expect(await ask(visitor)).toMatchObject({ status: 204, news: { account, version: VERSION }, cookies: [], html: "" }); // Visitor looks at the marks against caches
});

it.each(["https://evil.example", "https://sub.play.example", "https://play.example.evil.example", "http://play.example", "https://play.example:444", "https://play.example/",
  "https://PLAY.example", "https://play.example\xA0", "https://play.example, https://play.example", "null", null])("tells a page of %s nothing", async (origin) => {
  expect(await ask(visitor, { origin })).toMatchObject({ status: 403, news: undefined, cookies: [], html: "" });
});

it("says that nobody is signed in to who has no cookie", async () => {
  expect(await ask(server.visitor())).toMatchObject({ ...NOBODY, cookies: [] });
});

describe("a pass that has run out", () => {
  it.each(["/", "/news"])("is renewed by %s, whose answer brings the new cookie; with a good one no answer sets any", async (path) => {
    const method = path === "/news" ? "POST" : "GET";
    const before = visitor.session!;
    expect((await visitor.go(path, { method })).cookies).toEqual([]);
    visitor.expire();
    const answer = await visitor.go(path, { method });
    expect([200, 204]).toContain(answer.status); // the answer itself already counts the new pass
    expect(answer.cookies.length).toBeGreaterThan(0);
    expect(visitor.session!.refresh_token).not.toBe(before.refresh_token); // two passes of one second are the same
    expect(visitor.session!.expires_at).toBeGreaterThan(Date.now() / 1000 + 3000);
    expect((await visitor.go(path, { method })).cookies).toEqual([]);
    expect(nameOn(await visitor.go("/"))).toBe(server.discord.player.global_name);
  });

  it("is renewed for two tabs at once, and neither is signed out", async () => {
    visitor.expire();
    const tabs = [copyOf(visitor), copyOf(visitor)];
    expect((await Promise.all(tabs.map((tab) => ask(tab)))).map(({ status }) => status)).toEqual([204, 204]);
    for (const tab of tabs) expect(await ask(tab)).toMatchObject({ status: 204, cookies: [] });
  });

  it("is not renewed once the sign-in has ended, and the cookie goes", async () => {
    const old = copyOf(visitor);
    old.expire();
    await visitor.signOut();
    expect(await ask(old)).toMatchObject(NOBODY);
    expect(old.names).toEqual(ONLY_NOW);
  });
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.leaks()).toEqual([]);
});
