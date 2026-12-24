// Signing in with a name alone, in `npm run dev` with its setting on: who gets which account, and what keeps everybody but the person
// at this computer out. The only file of this project that runs Next.js's development mode, which allows one at a time in a folder.
import { connect } from "node:net";
import { request } from "node:http";
import { networkInterfaces } from "node:os";
import { createRequire } from "node:module";
import { text } from "node:stream/consumers";
import { afterAll, beforeAll, describe, expect, inject, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { startDev, type Dev } from "../dev.ts";
import { MadeUpDiscord, newPlayer } from "../discord.ts";
import { Program } from "../program.ts";
import { Server } from "../server.ts";
import { BESIDE, BY_NAME, DEVELOPMENT_KEY } from "../settings.ts";
import { accountOn, cookieOf, nameOn, ONLY_NOW, Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
const RULE = "A name is 1 to 20 of the letters a to z, digits, - and _.";
const LOCAL = "Only for local use, on your own computer.";

let database: Database;
let program: Database; // the sign-in program's
let discord: MadeUpDiscord;
let dev: Dev;
beforeAll(async () => {
  [database, program] = [await serverDatabase(), signInDatabase()];
  discord = new MadeUpDiscord(inject("auth"));
  dev = await startDev({
    LEAFPEEK_DATABASE: database.address, SUPABASE_URL: inject("auth"), SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, LEAFPEEK_NAME_SIGN_IN: "yes",
    DISCORD_CLIENT_ID: BESIDE.DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET: BESIDE.DISCORD_CLIENT_SECRET,
    LEAFPEEK_DEVELOPMENT_RUN: BY_NAME.LEAFPEEK_DEVELOPMENT_RUN, // as from a settings file that kept an old one
  });
}, 60_000);
afterAll(async () => {
  await dev?.program.stop();
  await database?.[Symbol.asyncDispose]();
  await program?.[Symbol.asyncDispose]();
});

const visitor = () => new Visitor(dev.home, dev.home, fetch, true);
const type = (who: Visitor, name: string) => who.go("/sign-in/name", { method: "POST", headers: FORM, body: String(new URLSearchParams({ name })) });
/** The names that have an account. No other test file makes one of a name alone. */
const accounts = async () => (await program.ask("select email from auth.users where email like '%@name.invalid' order by created_at")).map(({ email }) => email.split("@")[0]);
const sessions = async () => Number((await program.ask("select count(*) from auth.sessions s join auth.users u on u.id = s.user_id where u.email like '%@name.invalid'"))[0].count);

async function signedIn(name: string): Promise<Visitor> {
  const who = visitor();
  expect(await type(who, name)).toMatchObject({ status: 303, to: "/" });
  return who;
}

describe("a name", () => {
  it("signs in, with the cookie of any other sign-in, and out again", async () => {
    const who = await signedIn("first");
    expect(who.session).toBeDefined();
    expect(nameOn(await who.go("/"))).toBe("first");
    expect(await who.go("/sign-in")).toMatchObject({ status: 307, to: "/" });
    expect(await type(who, "somebody-else")).toMatchObject({ status: 303, to: "/", cookies: [] });
    expect(await who.signOut()).toMatchObject({ status: 303, to: "/sign-in" });
    expect(who.names).toEqual(ONLY_NOW);
  });

  it("is the same account each time, also in capitals and between spaces, and another name is another", async () => {
    for (const name of ["alex", "Alex", "  ALEX "]) await signedIn(name);
    await signedIn("alexa");
    expect((await accounts()).filter((name) => name.startsWith("alex"))).toEqual(["alex", "alexa"]);
  });

  it("may be any that the rule allows, also of signs alone", async () => {
    for (const name of ["-", "_", "--a", "a-", "7", "x".repeat(20)]) expect(nameOn(await (await signedIn(name)).go("/"))).toBe(name);
  });

  it("that is new and comes eight times at the same moment makes one account and eight sessions", async () => {
    const before = await sessions();
    await Promise.all(Array.from({ length: 8 }, () => signedIn("eight")));
    expect((await accounts()).filter((name) => name === "eight")).toHaveLength(1);
    expect(await sessions()).toBe(before + 8);
  });

  it.each(["", "a b", "x".repeat(21), "аlex", "alex@discord.invalid", "<b>MARKER</b>"])("%j is refused with the rule, and makes no account", async (name) => {
    const before = (await accounts()).length;
    const who = visitor();
    const { status, to, cookies } = await type(who, name);
    expect({ status, to, cookies }).toEqual({ status: 303, to: "/sign-in?problem=name", cookies: [] });
    const page = await who.go(to!);
    expect(page.text).toContain(RULE);
    expect(page.html).not.toContain("MARKER");
    expect((await accounts()).length).toBe(before);
  });
});

it("the page says that this is for local use, and shows Discord beside it", async () => {
  const page = await visitor().go("/sign-in");
  expect(page.text).toContain(LOCAL);
  expect(page.text).toContain("Sign in with Discord");
  expect(page.html).toMatch(/<form[^>]*action="\/sign-in\/name"[^>]*>/);
});

describe("a name account and a Discord account in one database are two", () => {
  const inDiscord = async (player: MadeUpDiscord["player"]) => {
    discord.player = player;
    const who = visitor();
    await who.signIn(discord);
    return who;
  };
  const both = async (name: Visitor, player: Visitor) => [nameOn(await name.go("/")), nameOn(await player.go("/")), accountOn(await name.go("/")) === accountOn(await player.go("/"))];

  it("when the name is the player's Discord id, and comes first", async () => {
    const { id } = newPlayer();
    const name = await signedIn(id);
    expect(await both(name, await inDiscord({ ...newPlayer("Made-up name one"), id }))).toEqual([id, "Made-up name one", false]);
  });

  it("when the Discord player comes first", async () => {
    const { id } = newPlayer();
    const player = await inDiscord({ ...newPlayer("Made-up name two"), id });
    expect(await both(await signedIn(id), player)).toEqual([id, "Made-up name two", false]);
  });

  it("when a player at Discord is called as a name account", async () => {
    expect(await both(await signedIn("namesake"), await inDiscord(newPlayer("namesake")))).toEqual(["namesake", "namesake", false]);
  });
});

it("with the setting off, the session of a name account counts for nothing, and Discord's still count", async () => {
  const named = await signedIn("only-by-name");
  await using server = await Server.start(database.address);
  const player = server.visitor();
  await player.signIn(server.discord);
  expect((await player.go("/")).status).toBe(200);
  expect((await player.go("/news", { method: "POST" })).status).toBe(204);

  const same = server.visitor();
  for (const [name, value] of named.cookies) same.cookies.set(name, value);
  expect(await same.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
  expect(await same.go("/news", { method: "POST" })).toMatchObject({ status: 401, news: { account: null } });
  expect(nameOn(await named.go("/"))).toBe("only-by-name"); // where the setting is on, it is as good as before
});

/** Sends a request as it stands, also with a `Host` that fetch would not send. */
async function send(path: string, headers: Record<string, string>, body?: string): Promise<{ status: number; html: string; cookies: string[] }> {
  return new Promise((resolve, reject) => {
    request(`${dev.home}${path}`, { method: body === undefined ? "GET" : "POST", headers }, async (answer) => {
      resolve({ status: answer.statusCode!, html: await text(answer), cookies: answer.headers["set-cookie"] ?? [] });
    }).on("error", reject).end(body);
  });
}

/** Whether the WebSocket of Next.js's development tools opens to a request with these headers. */
async function toolsOpen(headers: Record<string, string>): Promise<boolean> {
  const asked = request(`${dev.home}/_next/hmr`, { headers: { connection: "Upgrade", upgrade: "websocket", "sec-websocket-version": "13", "sec-websocket-key": `${"A".repeat(22)}==`, ...headers } });
  return new Promise((resolve) => {
    asked.on("upgrade", (_, socket) => { socket.destroy(); resolve(true); }).on("response", (answer) => { answer.destroy(); resolve(false); }).on("error", () => resolve(false)).end();
  });
}

describe("another web site in the same browser", () => {
  const nothingMade = async (work: () => Promise<unknown>) => {
    const before = [await sessions(), (await accounts()).length];
    await work();
    expect([await sessions(), (await accounts()).length]).toEqual(before);
  };

  it("cannot sign the person in: the request must come from the app's own page", async () => {
    const { port } = new URL(dev.home);
    const others = ["https://evil.example", `http://evil.example:${port}`, "http://localhost", "http://localhost:1", `https://localhost:${port}`,
      `http://127.0.0.1:${port}`, `http://localhost:${port}.evil.example`, `http://a.localhost:${port}`, "null", null];
    await nothingMade(async () => {
      for (const origin of others) {
        expect(await visitor().go("/sign-in/name", { method: "POST", origin, headers: FORM, body: "name=mallory" }), String(origin)).toMatchObject({ status: 403, to: null, cookies: [] });
      }
    });
  });

  it("cannot do it with a link, a picture or another method", async () => {
    await nothingMade(async () => {
      for (const method of ["GET", "PUT", "PATCH", "DELETE"]) {
        expect(await visitor().go("/sign-in/name?name=of-a-link", { method, origin: dev.home }), method).toMatchObject({ status: 405, cookies: [] });
      }
    });
  });

  it.each([
    ["JSON", { "content-type": "application/json" }, '{"name":"mallory"}', 415],
    ["plain text, which a form of another site can send", { "content-type": "text/plain" }, "name=mallory", 415],
    ["no type", {}, "name=mallory", 415],
    ["a type that only begins as a form's", { "content-type": "application/x-www-form-urlencodedx" }, "name=mallory", 415],
    ["a long body", FORM, `name=mallory&more=${"x".repeat(1000)}`, 413],
    ["a body of no stated length", { ...FORM, "transfer-encoding": "chunked" }, "name=mallory", 404],
  ])("a body that is no short form is refused: %s", async (_, headers, body, status) => {
    await nothingMade(async () => {
      expect(await send("/sign-in/name", { origin: dev.home, ...headers as Record<string, string> }, body)).toMatchObject({ status, cookies: [] });
    });
  });

  it("whose name is made to lead to this computer gets the answer for an unknown page, whatever it asks", async () => {
    const who = await signedIn("rebound");
    const { port } = new URL(dev.home);
    for (const host of [`evil.example:${port}`, "evil.example", "localhost", `127.0.0.1:${port}`, `[::1]:${port}`, `localhost:${port}.evil.example`, `localhost.:${port}`]) {
      for (const path of ["/", "/sign-in", "/health"]) {
        const { status, html } = await send(path, { host, cookie: cookieOf(who) });
        expect(status, `${host} ${path}`).toBe(404);
        expect(html).not.toContain("rebound");
        expect(html).not.toContain(LOCAL);
      }
      await nothingMade(async () => {
        expect(await send("/sign-in/name", { host, origin: dev.home, ...FORM }, "name=mallory")).toMatchObject({ status: 404, cookies: [] });
      });
    }
  });

  it("through a tunnel or a proxy that says so gets the answer for an unknown page, also with the right Host and Origin", async () => {
    const { host } = new URL(dev.home);
    for (const header of ["x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "forwarded", "x-real-ip", "via"]) {
      expect((await send("/sign-in", { host, [header]: "203.0.113.9" })).status, header).toBe(404);
      await nothingMade(async () => {
        expect(await send("/sign-in/name", { host, origin: dev.home, ...FORM, [header]: "203.0.113.9" }, "name=mallory"), header).toMatchObject({ status: 404, cookies: [] });
      });
      expect(await toolsOpen({ origin: dev.home, [header]: "203.0.113.9" }), header).toBe(false);
    }
  });

  it("can read nothing: no answer allows another site to", async () => {
    const who = await signedIn("unread");
    for (const path of ["/", "/sign-in", "/health"]) {
      const { headers } = await fetch(dev.home + path, { redirect: "manual", headers: { origin: "https://evil.example", cookie: cookieOf(who) } });
      expect([...headers.keys()].filter((name) => name.startsWith("access-control")), path).toEqual([]);
    }
  });

  it("gets no WebSocket of Next.js's development tools", async () => {
    const cookie = cookieOf(await signedIn("unheard"));
    expect(await toolsOpen({ origin: dev.home, cookie })).toBe(true); // so the address is right
    for (const origin of ["https://evil.example", "http://localhost:1", `http://a.localhost:${dev.port}`]) expect(await toolsOpen({ origin, cookie }), origin).toBe(false);
    expect(await toolsOpen({ origin: dev.home, cookie, host: `evil.example:${dev.port}` })).toBe(false);
  });
});

it("it listens on this computer alone", async (test) => {
  const outside = Object.values(networkInterfaces()).flat().find((one) => one && !one.internal && one.family === "IPv4")?.address;
  if (!outside) return test.skip("this computer has no address of its own in a network");
  // Only true and false go through expect: the address is nobody's business, also not when this fails.
  const answers = (host: string, port: string) => new Promise<boolean>((resolve) => {
    const socket = connect(Number(port), host).setTimeout(5000);
    const say = (is: boolean) => { socket.destroy(); resolve(is); };
    socket.on("connect", () => say(true)).on("error", () => say(false)).on("timeout", () => say(false));
  });
  expect(await answers("localhost", dev.port)).toBe(true);
  expect(await answers(outside, dev.port)).toBe(false);
});

it("no name is in the output of any program", async () => {
  expect((await accounts()).length).toBeGreaterThan(8);
  const written = dev.program.output;
  expect(written).toContain("/sign-in/name"); // Next.js writes a line for each request in development
  // "first" and the like are ordinary words; these are not.
  for (const name of ["alexa", "only-by-name", "rebound", "unheard", "namesake", "mallory", "MARKER"]) expect(written).not.toContain(name);
});

it("`next dev` by hand does not start with the setting, whatever stands in the place of the run", async () => {
  await dev.program.stop(); // one at a time in a folder, so this comes last
  const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
  const { LEAFPEEK_DEVELOPMENT_RUN, ...rest } = BY_NAME;
  for (const run of [{}, { LEAFPEEK_DEVELOPMENT_RUN }]) {
    await using program = new Program(process.execPath, [next, "dev", "-H", "127.0.0.1", "-p", "0"],
      { ...rest, ...run, LEAFPEEK_DATABASE: database.address, NEXT_TELEMETRY_DISABLED: "1" });
    expect(await program.ended).not.toBe(0);
    expect(program.output).toContain("it was not started by `npm run dev`");
    expect(program.output).not.toContain("Next.js has started");
  }
}, 60_000);
