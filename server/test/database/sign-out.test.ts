// Renewing a session, signing out, and an account that is being deleted (the spec's section 5).
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, waiting, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { PLANTED, type Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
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
    expect(await post(visitor, "/sign-out")).toMatchObject({ status: 303, to: "/sign-in" });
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
    expect(await post(visitor, "/sign-out/everywhere")).toMatchObject({ status: 303, to: "/sign-in" });
    expect(visitor.cookies.size).toBe(0);
    expect(await same.go("/")).toMatchObject(SIGNED_OUT);
    expect((await somebodyElse.go("/")).status).toBe(200);
  });

  it("everywhere does not stop a sign-in that is under way in another browser", async () => {
    const other = server.visitor();
    const back = server.discord.agree(await other.start());
    await post(visitor, "/sign-out/everywhere");
    expect((await other.go(back)).to).toBe("/");
    expect((await other.go("/")).text).toContain(`Signed in as ${server.discord.player.global_name}`);
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
  });

  it("twice, or with no session, leads to the sign-in page", async () => {
    const cookie = visitor.cookies.get(SESSION)!;
    await post(visitor, "/sign-out");
    for (const path of ["/sign-out", "/sign-out/everywhere"]) {
      visitor.cookies.set(SESSION, cookie);
      expect(await post(visitor, path)).toMatchObject({ status: 303, to: "/sign-in" });
      expect(visitor.cookies.size).toBe(0);
      expect(await post(server.visitor(), path)).toMatchObject({ status: 303, to: "/sign-in" });
    }
  });

  it("has its two buttons on the page, with what the second does", async () => {
    const page = await visitor.go("/");
    expect(page.html).toMatch(/<form[^>]*action="\/sign-out"[^>]*>/);
    expect(page.html).toMatch(/<form[^>]*action="\/sign-out\/everywhere"[^>]*>/);
    expect(page.text).toContain("This ends every sign-in of this account that is open now.");
  });
});

describe.each(["/sign-out", "/sign-out/everywhere", "/session/renew"])("%s", (path) => {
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
    for (const [path, answer] of [["/session/renew", 401], ["/sign-out", 303], ["/sign-out/everywhere", 303]] as const) {
      expect((await victim.go(path, { method: "POST", headers })).status, path).toBe(answer);
    }
    expect((await visitor.go("/")).status).toBe(200);
  });
});

describe("a session", () => {
  it("is renewed once a day, only by /session/renew, which sends the cookie again", async () => {
    const fresh = await rowOf(visitor);
    expect(await post(visitor, "/session/renew")).toMatchObject({ status: 204, cookies: [] }); // not due yet
    expect(await rowOf(visitor)).toEqual(fresh);

    await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [tokenOf(visitor)]);
    const due = await rowOf(visitor);
    await visitor.go("/");
    await visitor.go("/sign-in");
    await post(visitor, "/sign-in/start");
    expect(await rowOf(visitor)).toEqual(due);

    const renewed = await post(visitor, "/session/renew");
    expect(renewed.status).toBe(204);
    expect(renewed.cookies).toEqual([expect.stringMatching(/^__Host-leafpeek\.session_token=.*Max-Age=604800;/)]);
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
      expect((await renewed).status).toBe(401);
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
    const answer = await post(visitor, "/session/renew");
    expect(answer.status).toBe(401);
    expect(visitor.cookies.size).toBe(0);
  });

  it("there is none to renew without a cookie", async () => {
    expect((await post(server.visitor(), "/session/renew")).status).toBe(401);
  });

  it("counts as signed out while its account is being deleted", async () => {
    await database.ask("update accounts set deleting_since = now() where id = $1", [(await rowOf(visitor)).account_id]);
    expect(await visitor.go("/")).toMatchObject(SIGNED_OUT);
    expect((await visitor.go("/sign-in")).status).toBe(200);
    expect((await post(visitor, "/session/renew"))).toMatchObject({ status: 401, cookies: [] });
    expect((await post(visitor, "/sign-out")).to).toBe("/sign-in");
  });
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.leaks()).toEqual([]);
});
