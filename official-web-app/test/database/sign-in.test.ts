// Signing in (the spec's sections 4 and 5), against `next start` and a made-up Discord.
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, waiting, type Database } from "../database.ts";
import { brokenOff, html, json, newPlayer, nothing, type MadeUpDiscord } from "../discord.ts";
import type { Program } from "../program.ts";
import { Server } from "../server.ts";
import { GOOD, holdsASecret } from "../settings.ts";
import { PLANTED, type Visitor } from "../visitor.ts";

const CANCELLED = "You did not finish at Discord, so you are not signed in.";
const EXPIRED = "This sign-in took too long or was used already. Press the button to begin again.";
const REFUSED = "Discord did not accept this sign-in. Press the button to begin again.";
const SETUP = "Sign-in is not set up correctly on this server. Please tell the person who runs it.";
const NO_ANSWER = "Discord is not answering. Try again in a few minutes.";
const DELETING = "This account is being deleted. Try again later.";
const OTHER = "Sign-in did not work. Try again.";

const STATE = "__Host-leafpeek.state";
const SESSION = "__Host-leafpeek.session_token";
const TOKEN = "/api/oauth2/token";
const ME = "/api/users/@me";

let database: Database;
let server: Server;
let discord: MadeUpDiscord;
let next: Program;
let visitor: Visitor;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
  ({ discord, next } = server);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(() => {
  discord.token = discord.me = undefined;
  discord.player = newPlayer();
  visitor = server.visitor();
});

const count = async (table: string) => Number((await database.ask(`select count(*) from ${table}`))[0].count);

/** The callback failed: no session, back at the sign-in page, which says this sentence and nothing of Discord's. */
async function expectFailure(answer: Awaited<ReturnType<Visitor["go"]>>, sentence: string, sessions: number): Promise<void> {
  expect(answer.status).toBe(303);
  expect(answer.to).toMatch(/^\/sign-in\?problem=\w+$/);
  const page = await visitor.go(answer.to!);
  expect(page.text).toContain(sentence);
  expect(page.html).not.toContain("MARKER");
  expect(visitor.cookies.has(SESSION)).toBe(false);
  expect(await count("sign_in_sessions")).toBe(sessions);
}

describe("a sign-in", () => {
  it("sets one cookie at the start and the session's at the end, under __Host- names", async () => {
    const start = await visitor.go("/sign-in/start", { method: "POST" });
    expect(start.cookies.map((line) => line.split("=")[0])).toEqual([STATE]);
    expect(start.cookies[0]).toContain("Max-Age=300;");
    const end = await visitor.go(discord.agree(start.to!));
    expect([end.status, end.to]).toEqual([303, "/"]);
    expect([...visitor.cookies.keys()]).toEqual([SESSION]);
    expect(end.cookies.find((line) => line.startsWith(SESSION))).toContain("Max-Age=604800;");
  });

  it("leads from the button to the player's name", async () => {
    expect(await visitor.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
    expect((await visitor.go("/sign-in")).html).toMatch(/<form[^>]*action="\/sign-in\/start"[^>]*>/);
    await visitor.signIn(discord);
    expect((await visitor.go("/")).text).toContain(`Signed in as ${discord.player.global_name}`);
    expect(await visitor.go("/sign-in")).toMatchObject({ status: 307, to: "/" });
    expect(await visitor.go("/sign-in/start", { method: "POST" })).toMatchObject({ status: 303, to: "/", cookies: [] });
  });

  it("asks Discord for who the player is and nothing more, whatever the request asks", async () => {
    const hostile = { provider: "discord", scopes: "email", scope: "email guilds", callbackURL: "https://evil.example", redirect_uri: "https://evil.example", prompt: "consent" };
    for (const body of [undefined, JSON.stringify(hostile), String(new URLSearchParams(hostile))]) {
      const type = body?.startsWith("{") ? "application/json" : "application/x-www-form-urlencoded";
      const { to } = await visitor.go(`/sign-in/start?${new URLSearchParams(hostile)}`, { method: "POST", body, headers: { "content-type": type } });
      const asked = new URL(to!);
      expect(asked.origin + asked.pathname).toBe("https://discord.com/api/oauth2/authorize");
      const { state, ...rest } = Object.fromEntries(asked.searchParams);
      expect(state).toMatch(/^[\w-]{32}$/);
      expect(rest).toEqual({
        response_type: "code", client_id: GOOD.DISCORD_CLIENT_ID, scope: "identify", prompt: "none",
        redirect_uri: "https://play.example/api/auth/callback/discord",
      });
      expect((await visitor.go(discord.agree(to!))).to).toBe("/");
      visitor.cookies.clear();
    }
  });

  it("keeps the Discord id, the name and the picture's address, and nothing else of the player", async () => {
    await visitor.go("/");
    const asked = await visitor.go("/sign-in/start", { method: "POST", headers: { "x-forwarded-for": "203.0.113.9" } });
    await visitor.go(discord.agree(asked.to!), { headers: { "x-forwarded-for": "203.0.113.9", "x-real-ip": "203.0.113.9" } });
    const { id, global_name, avatar } = discord.player;
    const tables = await database.ask("select table_name from information_schema.tables where table_schema = 'public'");
    const rows = await Promise.all(tables.map(({ table_name }) => database.ask(`select * from ${table_name}`)));
    const all = JSON.stringify(rows);
    for (const kept of [id, global_name, `https://cdn.discordapp.com/avatars/${id}/${avatar}.png`]) expect(all).toContain(kept);
    for (const other of ["access-", "refresh-", "MARKER", "203.0.113.9", "127.0.0.1", discord.player.username]) expect(all, other).not.toContain(other);
  });

  it("changes the name at the next sign-in, and makes no second account", async () => {
    await visitor.signIn(discord);
    const accounts = await count("accounts");
    discord.player = { ...discord.player, global_name: "Another made-up name" };
    const second = server.visitor();
    await second.signIn(discord);
    expect((await second.go("/")).text).toContain("Signed in as Another made-up name");
    expect(await count("accounts")).toBe(accounts);
    expect(visitor.cookies.get(SESSION)).not.toBe(second.cookies.get(SESSION));
  });

  it("is limited by nothing yet: twenty at once all lead to Discord", async () => {
    await Promise.all(Array.from({ length: 20 }, () => server.visitor().start()));
  });
});

describe("a sign-in that fails makes no session and says why", () => {
  it.each([
    ["the player pressed Cancel", { error: "access_denied", error_description: "MARKER" }, CANCELLED],
    ["Discord sends another error", { error: "MARKER", error_description: "MARKER" }, OTHER],
    ["Discord sends neither a code nor an error", { iss: "" }, OTHER],
  ])("%s", async (_, answer, sentence) => {
    const sessions = await count("sign_in_sessions");
    await expectFailure(await visitor.go(discord.agree(await visitor.start(), answer)), sentence, sessions);
  });

  it.each([
    ["invalid_grant", json(400, { error: "invalid_grant", error_description: "MARKER" }), REFUSED],
    ["invalid_client with 400", json(400, { error: "invalid_client", error_description: "MARKER" }), SETUP],
    ["invalid_client with 401", json(401, { error: "invalid_client" }), SETUP],
    ["500", json(500, { message: "MARKER" }), NO_ANSWER],
    ["HTML in place of JSON", html(200), NO_ANSWER],
    ["HTML with 502", html(502), NO_ANSWER],
    ["a broken connection", brokenOff, NO_ANSWER],
  ])("asked for the token, Discord answers with %s", async (_, answer, sentence) => {
    const sessions = await count("sign_in_sessions");
    discord.token = answer;
    await expectFailure(await visitor.go(discord.agree(await visitor.start())), sentence, sessions);
  });

  it.each([
    ["401", json(401, { message: "MARKER" })],
    ["500", json(500, { message: "MARKER" })],
    ["HTML in place of JSON", html(200)],
    ["JSON that is no player", json(200, { MARKER: "MARKER" })],
    ["an id that is none", json(200, { id: "MARKER", username: "MARKER", avatar: "MARKER" })],
    ["a broken connection", brokenOff],
  ])("asked for the player, Discord answers with %s", async (_, answer) => {
    const [sessions, accounts] = [await count("sign_in_sessions"), await count("accounts")];
    discord.me = answer;
    await expectFailure(await visitor.go(discord.agree(await visitor.start())), NO_ANSWER, sessions);
    expect(await count("accounts")).toBe(accounts);
  });

  it.each([[TOKEN, "token"], [ME, "me"]] as const)("Discord never answers at %s", async (path, which) => {
    const sessions = await count("sign_in_sessions");
    discord[which] = nothing;
    const back = discord.agree(await visitor.start());
    const [limit, asked] = [discord.nextLimit(), discord.next(path)];
    const answer = visitor.go(back);
    await asked;
    (await limit)();
    await expectFailure(await answer, NO_ANSWER, sessions);
  });

  it("Discord answers after the page has said that it does not", async () => {
    const sessions = await count("sign_in_sessions");
    let letGo = () => {};
    discord.me = (response) => { letGo = () => json(200, discord.player)(response); };
    const back = discord.agree(await visitor.start());
    const [limit, asked] = [discord.nextLimit(), discord.next(ME)];
    const answer = visitor.go(back);
    await asked;
    (await limit)();
    await expectFailure(await answer, NO_ANSWER, sessions);
    expect(next.output).not.toContain("too late");
    letGo();
    await next.line(/a sign-in was refused as too late/);
    expect(await count("sign_in_sessions")).toBe(sessions);
  });

  it("the attempt was used before", async () => {
    const asked = await visitor.start();
    const cookies = new Map(visitor.cookies);
    const back = discord.agree(asked);
    expect((await visitor.go(back)).to).toBe("/");
    visitor.cookies.clear();
    for (const [name, value] of cookies) visitor.cookies.set(name, value);
    await expectFailure(await visitor.go(back), EXPIRED, await count("sign_in_sessions"));
  });

  it("the attempt is used eight times at the same moment: one works", async () => {
    const sessions = await count("sign_in_sessions");
    const back = discord.agree(await visitor.start());
    const answers = await Promise.all(Array.from({ length: 8 }, () => visitor.go(back)));
    expect(answers.map(({ to }) => to).sort()).toEqual(["/", ...Array(7).fill("/sign-in?problem=expired")]);
    expect(await count("sign_in_sessions")).toBe(sessions + 1);
  });

  it("the attempt has no state, or one that was never given out", async () => {
    const sessions = await count("sign_in_sessions");
    await visitor.start();
    await expectFailure(await visitor.go("/api/auth/callback/discord?code=x"), EXPIRED, sessions);
    await expectFailure(await visitor.go("/api/auth/callback/discord"), EXPIRED, sessions);
    await expectFailure(await visitor.go("/api/auth/callback/discord?code=x&state=x"), EXPIRED, sessions);
  });

  it("the attempt began in another browser", async () => {
    const sessions = await count("sign_in_sessions");
    const back = discord.agree(await server.visitor().start());
    const requests = discord.asked.length;
    await expectFailure(await visitor.go(back), EXPIRED, sessions); // with no cookie
    await visitor.start();
    await expectFailure(await visitor.go(back), EXPIRED, sessions); // with the cookie of its own attempt
    expect(discord.asked.length).toBe(requests);
  });

  it.each(PLANTED)("the attempt is the attacker's own, its cookie planted %s", async (_, plant) => {
    const sessions = await count("sign_in_sessions");
    const attacker = server.visitor();
    const back = discord.agree(await attacker.start());
    const headers = { cookie: plant(`${STATE}=${attacker.cookies.get(STATE)}`) };
    await expectFailure(await visitor.go(back, { headers }), EXPIRED, sessions);
  });

  it("a new player ends four first sign-ins at the same moment: one works, and none blames the database", async () => {
    const backs = await Promise.all(Array.from({ length: 4 }, async () => {
      const one = server.visitor();
      return { one, back: discord.agree(await one.start()) };
    }));
    const locker = new pg.Client({ connectionString: database.address });
    await locker.connect();
    try {
      await locker.query("begin; lock table accounts in share mode"); // can be read; the four new accounts wait
      const answers = Promise.all(backs.map(({ one, back }) => one.go(back)));
      await expect.poll(() => waiting(database), { timeout: 3000 }).toBe(4);
      await locker.query("commit");
      expect((await answers).map(({ to }) => to).sort()).toEqual(["/", ...Array(3).fill("/sign-in?problem=failed")]);
    } finally {
      await locker.end();
    }
  });

  it("the attempt is too old", async () => {
    const back = discord.agree(await visitor.start());
    await database.ask("update sign_in_attempts set value = jsonb_set(value::jsonb, '{expiresAt}', '1000')::text");
    await expectFailure(await visitor.go(back), EXPIRED, await count("sign_in_sessions"));
  });

  it("the account is being deleted", async () => {
    await visitor.signIn(discord);
    await database.ask("update accounts set deleting_since = now() where name = $1", [discord.player.global_name]);
    visitor.cookies.clear();
    await expectFailure(await visitor.go(discord.agree(await visitor.start())), DELETING, await count("sign_in_sessions"));
  });

  it("the page's address names a problem it does not know", async () => {
    for (const problem of ["<script>MARKER</script>", "toString", "__proto__", "MARKER"]) {
      const page = await visitor.go(`/sign-in?problem=${encodeURIComponent(problem)}`);
      expect(page.text).toContain(OTHER);
      expect(page.text).not.toContain("MARKER");
      expect(page.html).not.toContain("<script>MARKER");
    }
    expect((await visitor.go("/sign-in?problem=cancelled&problem=expired")).text).toContain(OTHER);
    expect((await visitor.go("/sign-in")).text).not.toContain(OTHER);
  });
});

it("tells the operator which settings Discord refused, and shows neither", async () => {
  const before = next.output.length;
  discord.token = json(400, { error: "invalid_client" });
  await visitor.go(discord.agree(await visitor.start()));
  await next.line(/Discord refused this server's id or secret/);
  const written = next.output.slice(before);
  expect(written).toContain("Discord refused this server's id or secret (invalid_client). Copy DISCORD_CLIENT_ID and DISCORD_CLIENT_SECRET again from " +
    "Discord's developer portal into official-web-app/.env.production.local, and start the server again.");
  expect(written).not.toContain(GOOD.DISCORD_CLIENT_ID);
  expect(holdsASecret(written)).toBe(false);
});

it.each(["https://evil.example", "https://play.example.evil.example", "http://play.example", "https://play.example:444", "https://play.example\xA0",
  "https://play.example, https://play.example", "null", null])(
  "a sign-in that a page of %s starts is refused", async (origin) => {
    const attempts = await count("sign_in_attempts");
    expect(await visitor.go("/sign-in/start", { method: "POST", origin })).toMatchObject({ status: 403, to: null, cookies: [] });
    expect(await count("sign_in_attempts")).toBe(attempts);
  });

it("starts no sign-in by a GET", async () => {
  expect(await visitor.go("/sign-in/start")).toMatchObject({ status: 405, cookies: [] });
});

it.each(["list-sessions", "get-session", "sign-in/social", "sign-up/email", "update-user", "sign-out", "ok", "error", "callback/github"])(
  "the library's own address /api/auth/%s is not there", async (path) => {
    await visitor.signIn(discord);
    for (const method of ["GET", "POST"]) expect((await visitor.go(`/api/auth/${path}`, { method })).status, method).toBe(404);
  });

it("Next.js's picture service is not there", async () => {
  expect((await fetch(`${server.address}/_next/image?url=%2Fx.png&w=64&q=75`)).status).toBe(404);
});

it("the output holds no cookie, code, state, token, id or name, and nobody outside was asked", () => {
  expect(discord.secrets.size).toBeGreaterThan(50);
  expect(server.leaks()).toEqual([]);
});
