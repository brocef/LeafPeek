// Signing out, here and everywhere, and an account that is gone.
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { partOf } from "../../shared/part.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { accountOn, nameOn, ONLY_NOW, partOn, type Visitor } from "../visitor.ts";

const ALREADY = "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.";
const SIGNED_OUT = { status: 307, to: "/sign-in" };
const PATHS = ["/sign-out", "/sign-out/everywhere"] as const;

let database: Database;
let accounts: Database;
let server: Server;
let visitor: Visitor;

beforeAll(async () => {
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  visitor = await signedIn();
});

/** A browser signed in as the made-up Discord's player of the moment. */
async function signedIn(): Promise<Visitor> {
  const one = server.visitor();
  await one.signIn(server.discord);
  return one;
}

const news = (who: Visitor) => who.go("/news", { method: "POST" });

describe("signing out", () => {
  it("ends this sign-in and no other, at once: the old cookie is worth nothing, though its pass counts for an hour", async () => {
    const other = await signedIn();
    const { session } = visitor;
    expect(await visitor.signOut()).toMatchObject({ status: 303, to: "/sign-in" });
    expect(visitor.names).toEqual(ONLY_NOW);
    visitor.session = session;
    expect(await news(visitor)).toMatchObject({ status: 401, news: { account: null } });
    visitor.session = session;
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
    expect((await news(other)).status).toBe(204);
  });

  it("everywhere ends all of the account's, and nobody else's", async () => {
    const same = await signedIn();
    server.discord.player = newPlayer();
    const somebodyElse = await signedIn();
    const { session } = visitor;
    expect(await visitor.signOut("/sign-out/everywhere")).toMatchObject({ status: 303, to: "/sign-in" });
    expect(visitor.names).toEqual(ONLY_NOW);
    visitor.session = session;
    for (const ended of [visitor, same]) expect(await news(ended)).toMatchObject({ status: 401, news: { account: null } });
    expect((await news(somebodyElse)).status).toBe(204);
  });

  it("twice, or with no session, leads to the sign-in page, which says that everywhere reached no other device", async () => {
    const other = await signedIn();
    const { session } = visitor;
    const account = accountOn(await visitor.go("/"));
    await visitor.signOut("/sign-out", account);
    for (const [path, to] of [["/sign-out", "/sign-in"], ["/sign-out/everywhere", "/sign-in?problem=already_signed_out"]] as const) {
      visitor.session = session;
      expect(await visitor.signOut(path, account)).toMatchObject({ status: 303, to });
      expect(visitor.names).toEqual(ONLY_NOW);
      expect(await server.visitor().signOut(path, account)).toMatchObject({ status: 303, to });
      expect((await visitor.go(to)).text.includes(ALREADY)).toBe(path === "/sign-out/everywhere");
    }
    expect((await other.go("/")).status).toBe(200);
  });

  it("ends the sign-in also when its pass has run out", async () => {
    const same = await signedIn();
    const account = accountOn(await visitor.go("/"));
    for (const [who, path] of [[visitor, "/sign-out"], [same, "/sign-out/everywhere"]] as const) {
      who.expire();
      expect(await who.signOut(path, account)).toMatchObject({ status: 303, to: "/sign-in" });
      expect(who.names).toEqual(ONLY_NOW);
    }
    expect(await accounts.ask("select from auth.sessions where user_id = $1", [account])).toEqual([]);
  });

  describe.each(PATHS)("%s, on a page that was drawn for another account than the browser's cookie is of,", (path) => {
    it.each([["another account", "another"], ["no account", "x"], ["an empty one", ""], ["nothing", null]])("ends nobody's session and changes no cookie: it names %s", async (_, kind) => {
      const ann = accountOn(await visitor.go("/"));
      server.discord.player = newPlayer();
      const bob = await signedIn();
      expect(await bob.signOut(path, kind === "another" ? ann : kind)).toMatchObject({ status: 303, to: "/#/profile", cookies: [] });
      expect(nameOn(await bob.go("/"))).toBe(server.discord.player.global_name);
      expect((await news(visitor)).status).toBe(204);
    });

    it("refuses what is no short form", async () => {
      const account = accountOn(await visitor.go("/"));
      const form = { "content-type": "application/x-www-form-urlencoded" };
      for (const [headers, body, status] of [
        [form, `account=${account}&more=${"x".repeat(1000)}`, 413],
        [{ "content-type": "application/json" }, JSON.stringify({ account }), 415],
        [{ "content-type": "text/plain" }, `account=${account}`, 415],
      ] as const) {
        expect(await visitor.go(path, { method: "POST", headers, body })).toMatchObject({ status, cookies: [] });
      }
      expect((await news(visitor)).status).toBe(204);
    });
  });
});

describe.each([...PATHS, "/news"])("%s", (path) => {
  it.each(["https://evil.example", "https://sub.play.example", "null", null])("is refused from %s and changes nothing", async (origin) => {
    expect(await visitor.go(path, { method: "POST", origin })).toMatchObject({ status: 403, to: null, cookies: [] });
    expect((await news(visitor)).status).toBe(204);
  });

  it("is no GET", async () => {
    expect(await visitor.go(path)).toMatchObject({ status: 405, cookies: [] });
    expect((await visitor.go("/")).status).toBe(200);
  });
});

it("an account that is deleted at Supabase is nobody at once, and the same player then gets a new one", async () => {
  const page = await visitor.go("/");
  const account = accountOn(page);
  expect(partOn(page)).toBe(partOf(`discord:${server.discord.player.id}`));
  await accounts.ask("delete from auth.users where id = $1", [account]);
  expect(await news(visitor)).toMatchObject({ status: 401, news: { account: null } });
  const again = await (await signedIn()).go("/");
  expect(accountOn(again)).toMatch(/^[0-9a-f-]{36}$/);
  expect(accountOn(again)).not.toBe(account);
  expect(partOn(again)).toBe(partOn(page)); // so the player finds again what this browser holds for them
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.leaks()).toEqual([]);
});
