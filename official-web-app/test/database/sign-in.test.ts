// Signing in with Discord, against `next start`, Supabase's sign-in program and a made-up Discord.
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer, type MadeUpDiscord } from "../discord.ts";
import { Server } from "../server.ts";
import { BESIDE } from "../settings.ts";
import { accountOn, nameOn, type Visitor } from "../visitor.ts";

const CANCELLED = "You did not finish at Discord, so you are not signed in.";
const EXPIRED = "This sign-in took too long or was used already. Press the button to begin again.";
const OTHER = "Sign-in did not work. Try again.";

let database: Database;
let accounts: Database;
let server: Server;
let discord: MadeUpDiscord;
let visitor: Visitor;

beforeAll(async () => {
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address);
  ({ discord } = server);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
});
beforeEach(() => {
  discord.player = newPlayer();
  visitor = server.visitor();
});

const sessions = async (id = discord.player.id) =>
  (await accounts.ask("select from auth.sessions s join auth.identities i on i.user_id = s.user_id where i.provider_id = $1", [id])).length;

describe("a sign-in", () => {
  it("leads from the button to the player's name, for each player", async () => {
    for (const player of [newPlayer(), newPlayer()]) {
      discord.player = player;
      const who = server.visitor();
      expect(await who.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
      expect((await who.go("/sign-in")).html).toMatch(/<form[^>]*action="\/sign-in\/start"[^>]*>/);
      await who.signIn(discord);
      expect(nameOn(await who.go("/"))).toBe(player.global_name);
      expect(await who.go("/sign-in")).toMatchObject({ status: 307, to: "/" });
      expect(await who.go("/sign-in/start", { method: "POST" })).toMatchObject({ status: 303, to: "/", cookies: [] });
    }
  });

  it("asks Discord for who the player is and nothing more, whatever the request asks", async () => {
    const hostile = { provider: "github", scopes: "email", scope: "email guilds", redirect_to: "https://evil.example", redirect_uri: "https://evil.example", prompt: "consent" };
    for (const body of [undefined, String(new URLSearchParams(hostile))]) {
      const { to } = await visitor.go(`/sign-in/start?${new URLSearchParams(hostile)}`, { method: "POST", body, headers: { "content-type": "application/x-www-form-urlencoded" } });
      const asked = new URL(to!);
      expect(asked.origin + asked.pathname).toBe("https://discord.com/api/oauth2/authorize");
      const { state, ...rest } = Object.fromEntries(asked.searchParams);
      expect(state).toBeTruthy();
      expect(rest).toEqual({ response_type: "code", client_id: BESIDE.DISCORD_CLIENT_ID, scope: "identify", prompt: "none", redirect_uri: "https://play.example/auth/v1/callback",
        redirect_to: "https://play.example/sign-in/end" }); // the last goes along by itself, and is nothing to Discord
    }
  });

  it("with another name at Discord is the same account, with the new name", async () => {
    await visitor.signIn(discord);
    discord.player = { ...discord.player, global_name: "Another made-up name" };
    const second = server.visitor();
    await second.signIn(discord);
    const page = await second.go("/");
    expect(nameOn(page)).toBe("Another made-up name");
    expect(accountOn(page)).toBe(accountOn(await visitor.go("/")));
  });

  it("of a player who has no name of their own at Discord shows the one that Discord gave them", async () => {
    discord.player = { ...discord.player, global_name: null as unknown as string };
    await visitor.signIn(discord);
    expect(nameOn(await visitor.go("/"))).toBe(discord.player.username);
    discord.secrets.delete(null as unknown as string);
  });

  it("stores no e-mail address, though the player has one at Discord", async () => {
    await visitor.signIn(discord);
    const account = accountOn(await visitor.go("/"));
    const rows = await Promise.all([accounts.ask("select * from auth.users where id = $1", [account]), accounts.ask("select * from auth.identities where user_id = $1", [account])]);
    expect(rows.map((found) => found.length)).toEqual([1, 1]);
    const { access_token } = visitor.session!;
    const pass = Buffer.from(access_token.split(".")[1]!, "base64url").toString();
    for (const text of [JSON.stringify(rows), pass, JSON.stringify(visitor.session)]) {
      expect(text).toContain(discord.player.global_name);
      expect(text).not.toContain("@");
    }
  });
});

describe("a sign-in that fails makes no session and says why", () => {
  async function expectFailure(address: string, sentence: string, who = visitor): Promise<void> {
    const { status, to } = await who.go(address);
    expect(status).toBe(303);
    expect(to).toMatch(/^\/sign-in\?problem=\w+$/);
    const page = await who.go(to!);
    expect(page.text).toContain(sentence);
    expect(page.html).not.toContain("MARKER");
    expect(who.session).toBeUndefined();
  }

  it("the player pressed Cancel", async () => {
    await expectFailure(await discord.agree(await visitor.start(), { cancel: true }), CANCELLED);
    expect(await sessions()).toBe(0);
  });

  it("the code was used before", async () => {
    const asked = await visitor.start();
    const cookies = new Map(visitor.cookies);
    const back = await discord.agree(asked);
    expect((await visitor.go(back)).to).toBe("/");
    const again = server.visitor();
    for (const [name, value] of cookies) again.cookies.set(name, value);
    await expectFailure(back, EXPIRED, again);
    expect(await sessions()).toBe(1);
  });

  it("the attempt began in another browser", async () => {
    const back = await discord.agree(await server.visitor().start());
    await expectFailure(back, EXPIRED); // with no cookie
    await visitor.start();
    await expectFailure(back, EXPIRED); // with the cookie of its own attempt
    expect(await sessions()).toBe(0);
  });

  it.each([
    ["an error of its own", "error=server_error&error_code=unexpected_failure&error_description=MARKER", OTHER],
    ["an attempt that is too old", "error=invalid_request&error_code=flow_state_expired&error_description=MARKER", EXPIRED],
    ["a refusal that is none of the player's", "error=access_denied&error_code=signup_disabled", OTHER],
    ["an error that nobody knows", "error=MARKER&error_code=MARKER&code=MARKER", OTHER],
    ["nothing", "", OTHER],
  ])("Supabase names %s", async (_, query, sentence) => {
    await visitor.start();
    await expectFailure(`/sign-in/end?${query}`, sentence);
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

it.each(["https://evil.example", "https://play.example.evil.example", "http://play.example", "https://play.example:444", "https://play.example\xA0",
  "https://play.example, https://play.example", "null", null])(
  "a sign-in that a page of %s starts is refused", async (origin) => {
    expect(await visitor.go("/sign-in/start", { method: "POST", origin })).toMatchObject({ status: 403, to: null, cookies: [] });
  });

it("starts no sign-in by a GET", async () => {
  expect(await visitor.go("/sign-in/start")).toMatchObject({ status: 405, cookies: [] });
});

it("no address of the sign-in program is there", async () => {
  await visitor.signIn(discord);
  for (const path of ["/auth/v1/user", "/auth/v1/callback", "/auth/v1/token", "/callback", "/api/auth/callback/discord"]) {
    for (const method of ["GET", "POST"]) expect((await visitor.go(path, { method })).status, `${method} ${path}`).toBe(404);
  }
});

it("Next.js's picture service is not there", async () => {
  expect((await fetch(`${server.address}/_next/image?url=%2Fx.png&w=64&q=75`)).status).toBe(404);
});

it("the output holds no cookie, code, state, token, id or name", () => {
  expect(discord.secrets.size).toBeGreaterThan(30);
  expect(server.leaks()).toEqual([]);
});
