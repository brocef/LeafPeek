// Renewing a session, signing out, and an account that is being deleted (the spec's section 5).
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, waiting, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { markOn, nameOn, PLANTED, type Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
const ALREADY = "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.";
const SIGNED_OUT = { status: 307, to: "/sign-in" };

let database: Database;
let server: Server;
let visitor: Visitor;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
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

const PATHS = ["/sign-out", "/sign-out/everywhere"] as const;
const post = (who: Visitor, path: string) => who.go(path, { method: "POST" });
const tokenOf = (who: Visitor) => decodeURIComponent(who.cookies.get(SESSION)!).split(".")[0]!;
const rowOf = async (who: Visitor) => (await database.ask("select * from sign_in_sessions where token = $1", [tokenOf(who)]))[0];

/** Makes the visitor's session as if it was made some days ago. An update cannot do that: the database keeps `created_at`. */
async function madeDaysAgo(who: Visitor, days: number, daysLeft: number): Promise<void> {
  const { token, account_id } = await rowOf(who);
  await database.ask("delete from sign_in_sessions where token = $1", [token]);
  await database.ask(`insert into sign_in_sessions (token, account_id, created_at, expires_at)
    values ($1, $2, now() - $3 * interval '24 hours', now() + $4 * interval '24 hours')`, [token, account_id, days, daysLeft]);
}

const days = (from: Date | number, to: Date) => (to.getTime() - Number(from)) / 86_400_000;

describe("signing out", () => {
  it("ends this session and no other", async () => {
    const other = await signedIn();
    const cookie = visitor.cookies.get(SESSION)!;
    const token = tokenOf(visitor);
    expect(await visitor.signOut()).toMatchObject({ status: 303, to: "/sign-in" });
    expect(visitor.cookies.size).toBe(0);
    expect(await database.ask("select from sign_in_sessions where token = $1", [token])).toHaveLength(0);
    visitor.cookies.set(SESSION, cookie); // a copy of the cookie is worth nothing now
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
    expect((await other.go("/")).status).toBe(200);
  });

  it("everywhere ends all of the account's, and nobody else's", async () => {
    const same = await signedIn();
    server.discord.player = newPlayer();
    const somebodyElse = await signedIn();
    expect(await visitor.signOut("/sign-out/everywhere")).toMatchObject({ status: 303, to: "/sign-in" });
    expect(visitor.cookies.size).toBe(0);
    expect(await same.go("/")).toMatchObject(SIGNED_OUT);
    expect((await somebodyElse.go("/")).status).toBe(200);
  });

  it("everywhere does not stop a sign-in that is under way in another browser", async () => {
    const other = server.visitor();
    const back = server.discord.agree(await other.start());
    await visitor.signOut("/sign-out/everywhere");
    expect((await other.go(back)).to).toBe("/");
    expect(nameOn(await other.go("/"))).toBe(server.discord.player.global_name);
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
  });

  it("twice, or with no session, leads to the sign-in page, which says that everywhere reached no other device", async () => {
    const other = await signedIn();
    const cookie = visitor.cookies.get(SESSION)!;
    const mark = markOn(await visitor.go("/"));
    await visitor.signOut("/sign-out", mark);
    for (const [path, to] of [["/sign-out", "/sign-in"], ["/sign-out/everywhere", "/sign-in?problem=already_signed_out"]] as const) {
      visitor.cookies.set(SESSION, cookie);
      expect(await visitor.signOut(path, mark)).toMatchObject({ status: 303, to });
      expect(visitor.cookies.size).toBe(0);
      expect(await server.visitor().signOut(path, mark)).toMatchObject({ status: 303, to });
      expect((await visitor.go(to)).text.includes(ALREADY)).toBe(path === "/sign-out/everywhere");
    }
    expect((await other.go("/")).status).toBe(200);
  });

  describe.each(PATHS)("%s, on a page that was drawn for another account than the browser's cookie is of,", (path) => {
    it.each([["another account's", "another"], ["no account's", "x"], ["an empty one", ""], ["no mark at all", null]])("ends nobody's session and changes no cookie: %s", async (_, kind) => {
      const annsMark = markOn(await visitor.go("/"));
      server.discord.player = newPlayer();
      const bob = await signedIn();
      const [cookie, sessions] = [bob.cookies.get(SESSION), await database.ask("select * from sign_in_sessions order by id")];
      expect(await bob.signOut(path, kind === "another" ? annsMark : kind)).toMatchObject({ status: 303, to: "/#/profile", cookies: [] });
      expect(bob.cookies.get(SESSION)).toBe(cookie);
      expect(await database.ask("select * from sign_in_sessions order by id")).toEqual(sessions);
      expect(nameOn(await bob.go("/"))).toBe(server.discord.player.global_name);
    });

    it("refuses what is no short form", async () => {
      const before = await rowOf(visitor);
      const mark = markOn(await visitor.go("/"));
      const form = { "content-type": "application/x-www-form-urlencoded" };
      for (const [headers, body, status] of [
        [form, `account=${mark}&more=${"x".repeat(1000)}`, 413],
        [{ "content-type": "application/json" }, JSON.stringify({ account: mark }), 415],
        [{ "content-type": "text/plain" }, `account=${mark}`, 415],
      ] as const) {
        expect(await visitor.go(path, { method: "POST", headers, body })).toMatchObject({ status, cookies: [] });
      }
      expect(await rowOf(visitor)).toEqual(before);
    });
  });
});

describe.each(["/sign-out", "/sign-out/everywhere", "/session/renew", "/news"])("%s", (path) => {
  it.each(["https://evil.example", "https://sub.play.example", "null", null])("is refused from %s and changes nothing", async (origin) => {
    await database.ask("update sign_in_sessions set expires_at = now() + interval '1 day' where token = $1", [tokenOf(visitor)]);
    const before = await rowOf(visitor);
    expect(await visitor.go(path, { method: "POST", origin })).toMatchObject({ status: 403, to: null, cookies: [] });
    expect(await rowOf(visitor)).toEqual(before);
  });

  it("is no GET", async () => {
    expect(await visitor.go(path)).toMatchObject({ status: 405, cookies: [] });
    expect((await visitor.go("/")).status).toBe(200);
  });
});

describe("a cookie that is not ours", () => {
  it.each([
    ["with no signature", (value: string) => value.split(".")[0]!],
    ["with another signature", (value: string) => `${value.split(".")[0]}.${"A".repeat(43)}%3D`],
    ["with the signature of another token", (value: string) => `x${value}`],
    ["that is empty", () => ""],
    ["that is no text of ours", () => "%E0%A4%A"],
  ])("%s signs nobody in", async (_, change) => {
    visitor.cookies.set(SESSION, change(visitor.cookies.get(SESSION)!));
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
    expect((await post(visitor, "/session/renew")).status).toBe(401);
  });
});

describe("the attacker's cookie, planted from a neighbouring host", () => {
  it.each(PLANTED)("%s signs nobody in, and ends nobody's session", async (_, plant) => {
    const headers = { cookie: plant(`${SESSION}=${visitor.cookies.get(SESSION)}`) };
    const victim = server.visitor();
    expect(await victim.go("/", { headers })).toMatchObject(SIGNED_OUT);
    expect((await victim.go("/sign-in", { headers })).status).toBe(200);
    expect((await victim.go("/session/renew", { method: "POST", headers })).status).toBe(401);
    const form = { ...headers, "content-type": "application/x-www-form-urlencoded" };
    const mark = markOn(await visitor.go("/"));
    for (const path of PATHS) expect((await victim.go(path, { method: "POST", headers: form, body: `account=${mark}` })).status, path).toBe(303);
    expect((await visitor.go("/")).status).toBe(200);
  });
});

describe("the mark of an account", () => {
  it("is in its page and in each renewal, the same for all its sessions, and another's is another", async () => {
    const [mark, again] = [markOn(await visitor.go("/")), markOn(await (await signedIn()).go("/"))];
    expect(mark).toMatch(/^[\w-]{22}$/);
    expect(again).toBe(mark);
    expect(await post(visitor, "/session/renew")).toMatchObject({ status: 204, news: { account: mark } });
    server.discord.player = newPlayer();
    const other = await signedIn();
    const others = markOn(await other.go("/"));
    expect(others).toMatch(/^[\w-]{22}$/);
    expect(others).not.toBe(mark);
    expect((await post(other, "/session/renew")).news?.account).toBe(others);
  });

  it("is named to nobody who is not signed in", async () => {
    expect(await post(server.visitor(), "/session/renew")).toMatchObject({ status: 401, news: { account: null } });
    expect(await visitor.go("/session/renew", { method: "POST", origin: "https://evil.example" })).toMatchObject({ status: 403, news: undefined });
  });

  it("gives away nothing: no answer holds the id of the session or of the account", async () => {
    const { id, account_id } = await rowOf(visitor);
    const mark = markOn(await visitor.go("/"))!;
    const form = { origin: "https://play.example", "content-type": "application/x-www-form-urlencoded" };
    for (const [path, body] of [["/"], ["/news", ""], ["/session/renew", ""], ["/sign-out", "account=x"], ["/sign-out/everywhere", ""], ["/sign-out", `account=${mark}`]] as const) {
      const answer = await fetch(server.address + path, { redirect: "manual", body, method: body === undefined ? "GET" : "POST",
        headers: { cookie: `${SESSION}=${visitor.cookies.get(SESSION)}`, ...(body !== undefined && form) } });
      const told = JSON.stringify([...answer.headers]) + await answer.text();
      for (const secret of [id, account_id, server.discord.player.id]) expect(told.includes(secret), `${path} ${body}`).toBe(false);
    }
  });
});

describe("a session", () => {
  it("is renewed once a day, only by /session/renew, whose answer holds no cookie: a late one would replace that of a newer sign-in", async () => {
    const fresh = await rowOf(visitor);
    expect(await post(visitor, "/session/renew")).toMatchObject({ status: 204, cookies: [] }); // not due yet
    expect(await rowOf(visitor)).toEqual(fresh);

    await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [tokenOf(visitor)]);
    const due = await rowOf(visitor);
    await visitor.go("/");
    await visitor.go("/sign-in");
    await post(visitor, "/news");
    await post(visitor, "/sign-in/start");
    expect(await rowOf(visitor)).toEqual(due);

    expect(await post(visitor, "/session/renew")).toMatchObject({ status: 204, cookies: [] });
    expect(days(Date.now(), (await rowOf(visitor)).expires_at)).toBeCloseTo(7, 2);
    expect((await visitor.go("/")).status).toBe(200);
  });

  it("is not renewed when it is signed out at the same moment", async () => {
    await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [tokenOf(visitor)]);
    const other = new pg.Client({ connectionString: database.address });
    await other.connect();
    try {
      await other.query("begin");
      await other.query("delete from sign_in_sessions where token = $1", [tokenOf(visitor)]);
      const renewed = post(visitor, "/session/renew"); // still finds the session, and then waits for the deletion to end
      await expect.poll(() => waiting(database), { timeout: 3000 }).toBe(1);
      await other.query("commit");
      expect(await renewed).toMatchObject({ status: 401, cookies: [] });
    } finally {
      await other.end();
    }
  });

  it("ends 90 days after it was made, however often it is renewed", async () => {
    await madeDaysAgo(visitor, 88, 1);
    expect((await post(visitor, "/session/renew")).status).toBe(204);
    const { created_at, expires_at } = await rowOf(visitor);
    expect(days(created_at, expires_at)).toBe(90);
    await madeDaysAgo(visitor, 91, 1);
    expect((await visitor.go("/"))).toMatchObject(SIGNED_OUT);
    expect(await post(visitor, "/session/renew")).toMatchObject({ status: 401, cookies: [] }); // the browser may have a newer cookie by now
  });

  it("there is none to renew without a cookie", async () => {
    expect((await post(server.visitor(), "/session/renew")).status).toBe(401);
  });

  it("counts as signed out while its account is being deleted", async () => {
    await database.ask("update accounts set deleting_since = now() where id = $1", [(await rowOf(visitor)).account_id]);
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
    expect((await visitor.go("/sign-in")).status).toBe(200);
    expect((await post(visitor, "/session/renew"))).toMatchObject({ status: 401, cookies: [] });
    expect((await visitor.signOut("/sign-out", null)).to).toBe("/sign-in");
  });
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.leaks()).toEqual([]);
});
