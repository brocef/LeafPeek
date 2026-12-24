// Signing in with Discord, against `next start`, Supabase's sign-in program and a made-up Discord.
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer, type MadeUpDiscord } from "../discord.ts";
import { Server } from "../server.ts";
import { BESIDE, DEVELOPMENT_KEY } from "../settings.ts";
import { accountOn, cookieOf, nameOn, ONLY_NOW, type Visitor } from "../visitor.ts";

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
  server = await Server.start(database.address, { SUPABASE_SECRET_KEY: DEVELOPMENT_KEY! }); // with it an account can be deleted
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

describe("the cookies of a sign-in", () => {
  const NOW = "__Host-leafpeek-now1";
  const clears = (cookies: string[]) => cookies.filter((line) => /Max-Age=0\b/.test(line)).map((line) => line.split("=")[0]);
  const news = (who: Visitor) => who.go("/news", { method: "POST" });
  /** Another browser with these cookies. */
  function withCookies(...cookies: Iterable<[string, string]>[]): Visitor {
    const who = server.visitor();
    for (const some of cookies) for (const [name, value] of some) who.cookies.set(name, value);
    return who;
  }
  async function signedIn(): Promise<Visitor> {
    discord.player = newPlayer();
    const who = server.visitor();
    await who.signIn(discord);
    return who;
  }
  /** The cookies that the version before each sign-in had a name of its own would have set, in so many pieces. */
  function oldCookies(who: Visitor, pieces: 1 | 2): [string, string][] {
    const value = who.sessionNames.sort().map((name) => who.cookies.get(name)).join("");
    const middle = Math.ceil(value.length / 2);
    return pieces === 1 ? [["__Host-leafpeek", value]] : [["__Host-leafpeek.0", value.slice(0, middle)], ["__Host-leafpeek.1", value.slice(middle)]];
  }

  it("have names of their own for each sign-in, also of the same player, and -now is set first and once", async () => {
    const back = await discord.agree(await visitor.start());
    const { cookies } = await visitor.go(back);
    expect(cookies[0]).toMatch(/^__Host-leafpeek-now1=[0-9a-f]{32}; Max-Age=34560000; /);
    expect(cookies.filter((line) => line.startsWith(NOW))).toHaveLength(1);
    expect(visitor.names).toEqual([...visitor.sessionNames, NOW].sort()); // the attempt's are gone
    const [first, now] = [visitor.sessionNames, visitor.cookies.get(NOW)];
    visitor.expire();
    expect((await news(visitor)).cookies.some((line) => line.startsWith(NOW))).toBe(false); // no renewal sets it
    await visitor.signOut();
    expect(visitor.names).toEqual(ONLY_NOW);
    expect(await news(visitor)).toMatchObject({ status: 401, cookies: [] });
    await visitor.signIn(discord);
    expect(visitor.cookies.get(NOW)).not.toBe(now);
    expect(visitor.sessionNames).not.toEqual(first);
  });

  it.each([1, 2] as const)("of the version before, in %d, still count; they are renewed, signed out, and replaced by a new sign-in", async (pieces) => {
    const { player } = discord;
    await visitor.signIn(discord);
    const old = withCookies(oldCookies(visitor, pieces));
    expect(nameOn(await old.go("/"))).toBe(player.global_name);
    old.expire();
    expect((await news(old)).status).toBe(204);
    expect(old.names.every((name) => /^__Host-leafpeek(\.\d)?$/.test(name))).toBe(true);
    await old.signOut();
    expect(old.names).toEqual([]);
    // With the page of a sign-in that began while the old one was there.
    const begun = server.visitor();
    const back = await discord.agree(await begun.start());
    for (const [name, value] of withCookies(oldCookies(visitor, pieces)).cookies) begun.cookies.set(name, value);
    expect((await begun.go(back)).to).toBe("/");
    expect(begun.names).toEqual([...begun.sessionNames, NOW].sort());
    expect(begun.sessionName).toContain("-in1-");
  });

  it("that count no more are cleared with the next answer, and the one that counts stays", async () => {
    const [ann, bob] = [await signedIn(), await signedIn()];
    const both = withCookies(ann.cookies, oldCookies(ann, 2), bob.cookies);
    const answer = await news(both);
    expect(answer).toMatchObject({ status: 204, news: { account: accountOn(await bob.go("/")) } });
    expect(clears(answer.cookies).sort()).toEqual([...ann.sessionNames, "__Host-leafpeek.0", "__Host-leafpeek.1"].sort());
    expect(both.names).toEqual(bob.names);
  });

  it("with another number count for nothing, as after the site went back and forward again", async () => {
    const [ann, bob] = [await signedIn(), await signedIn()];
    const other = [...ann.cookies].map(([name, value]): [string, string] => [name.replace("-now1", "-now2").replace("-in1-", "-in2-"), value]);
    const both = withCookies(other, oldCookies(bob, 1));
    expect((await news(both)).news).toMatchObject({ account: accountOn(await bob.go("/")) });
    expect(both.names).toEqual(["__Host-leafpeek"]);
  });

  it("of which only some have arrived are cleared by no answer", async () => {
    const [ann, bob] = [await signedIn(), await signedIn()];
    const account = accountOn(await ann.go("/"));
    const value = bob.cookies.get(bob.sessionName) ?? bob.cookies.get(`${bob.sessionName}.0`)!;
    const some = withCookies(ann.cookies, [[NOW, bob.cookies.get(NOW)!], [`${bob.sessionName}.0`, value.slice(0, 500)]]);
    for (const [path, body] of [["/news", ""], ["/sign-out", `account=${account}`], ["/sign-out/everywhere", `account=${account}`], ["/delete-account", `account=${account}`]] as const) {
      const { cookies } = await withCookies(some.cookies).go(path, { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body });
      expect(clears(cookies).sort(), path).toEqual(ann.sessionNames.sort());
    }
    expect(await sessions()).toBe(1);
  });

  it("of an attempt under way are cleared by no renewal, sign-out or deletion, since they can be the next player's by then", async () => {
    const attempt = "__Host-leafpeek-code-verifier";
    for (const path of ["/news", "/sign-out", "/sign-out/everywhere", "/delete-account"]) {
      const who = await signedIn();
      const account = accountOn(await who.go("/"));
      const other = server.visitor();
      await other.start();
      who.cookies.set(attempt, other.cookies.get(attempt)!);
      if (path === "/news") who.expire();
      const { cookies } = await who.go(path, { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: `account=${account}` });
      expect(cookies.length, path).toBeGreaterThan(0); // it renewed the sign-in, or cleared it
      expect(clears(cookies).filter((name) => name!.endsWith("code-verifier")), path).toEqual([]);
      expect(who.cookies.has(attempt), path).toBe(true);
    }
  });

  it("with an odd name that only looks like an attempt's break no sign-in off, and are not in the log", async () => {
    const back = await discord.agree(await visitor.start());
    const cookie = `${cookieOf(visitor)}; __Host-leafpeek-MARKER x-code-verifier=v`;
    expect(await visitor.go(back, { headers: { cookie } })).toMatchObject({ status: 303, to: "/" });
    expect(server.next.output).not.toContain("MARKER x");
  });

  it("stay as they are when a new sign-in fails, and so does -now", async () => {
    await visitor.signIn(discord);
    const before = new Map(visitor.cookies);
    expect((await visitor.go("/sign-in/end?code=MARKER")).to).toBe("/sign-in?problem=expired");
    expect(visitor.cookies).toEqual(before);
    expect((await news(visitor)).status).toBe(204);
  });

  it.each(["", "x", "0".repeat(33), "A".repeat(32)])("count for nobody behind a -now that is no such text (%j), which no answer repeats or clears", async (now) => {
    await visitor.signIn(discord);
    const who = withCookies([...visitor.cookies].filter(([name]) => name !== NOW), [[NOW, now]]);
    const { status, cookies } = await news(who);
    expect([status, clears(cookies)]).toEqual([401, visitor.sessionNames]);
    expect(cookies.join()).not.toContain(NOW);
  });

  it("of two whole sign-ins with the longest names are far from the 16 KB at which Node refuses a request", async () => {
    const both = server.visitor();
    for (let nth = 0; nth < 2; nth += 1) {
      discord.player = { ...newPlayer(), global_name: "\u{10348}".repeat(32) }; // the longest that Discord allows, of letters that are the longest in a cookie
      const who = server.visitor();
      await who.signIn(discord);
      for (const [name, value] of who.cookies) both.cookies.set(name, value);
    }
    const { length } = cookieOf(both);
    process.stdout.write(`the cookies of two sign-ins: ${length} bytes\n`);
    expect(length).toBeLessThan(12_000);
    expect((await news(both)).status).toBe(204);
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
