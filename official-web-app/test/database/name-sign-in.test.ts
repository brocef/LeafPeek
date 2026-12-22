// Signing in with a name alone, in `npm run dev` with its setting on: who gets which account, and what keeps everybody but the person
// at this computer out. The only file of this project that runs Next.js's development mode, which allows one at a time in a folder.
import { connect } from "node:net";
import { request } from "node:http";
import { networkInterfaces } from "node:os";
import { createRequire } from "node:module";
import { text } from "node:stream/consumers";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { startDev, type Dev } from "../dev.ts";
import { MadeUpDiscord, newPlayer } from "../discord.ts";
import { startPostgres, type Postgres } from "../postgres.ts";
import { Program } from "../program.ts";
import { Server } from "../server.ts";
import { askAt, ask, cookieOf, startSession } from "../session.ts";
import { BY_NAME, GOOD } from "../settings.ts";
import { nameOn, Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
const FORM = { "content-type": "application/x-www-form-urlencoded" };
const RULE = "A name is 1 to 20 of the letters a to z, digits, - and _.";
const LOCAL = "Only for local use, on your own computer.";

let postgres: Postgres; // of its own, for its log
let database: Database;
let discord: MadeUpDiscord;
let dev: Dev;
beforeAll(async () => {
  postgres = await startPostgres();
  database = await serverDatabase(postgres.address("postgres"));
  discord = await MadeUpDiscord.open();
  dev = await startDev({
    LEAFPEEK_SECRET: GOOD.LEAFPEEK_SECRET, LEAFPEEK_DATABASE: database.address, LEAFPEEK_NAME_SIGN_IN: "yes", ...discord.variables,
    DISCORD_CLIENT_ID: GOOD.DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET: GOOD.DISCORD_CLIENT_SECRET,
    LEAFPEEK_DEVELOPMENT_RUN: BY_NAME.LEAFPEEK_DEVELOPMENT_RUN, // as from a settings file that kept an old one
  });
}, 60_000);
afterAll(async () => {
  await dev?.program.stop();
  await discord?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await postgres?.stop();
});

const visitor = () => new Visitor(dev.home, dev.home);
const type = (who: Visitor, name: string) => who.go("/sign-in/name", { method: "POST", headers: FORM, body: String(new URLSearchParams({ name })) });
const accounts = () => database.ask("select a.id, a.name, a.email, i.discord_id from accounts a left join discord_identities i on i.account_id = a.id order by a.created_at");
const sessions = async () => Number((await database.ask("select count(*) from sign_in_sessions"))[0].count);

async function signedIn(name: string): Promise<Visitor> {
  const who = visitor();
  expect(await type(who, name)).toMatchObject({ status: 303, to: "/" });
  return who;
}

describe("a name", () => {
  it("signs in, with the cookie of any other sign-in, and out again", async () => {
    const who = await signedIn("first");
    expect([...who.cookies.keys()]).toEqual([SESSION]);
    expect(nameOn(await who.go("/"))).toBe("first");
    expect((await who.go("/profile")).text).toContain("A name, for local use");
    expect(await who.go("/sign-in")).toMatchObject({ status: 307, to: "/" });
    expect(await type(who, "somebody-else")).toMatchObject({ status: 303, to: "/", cookies: [] });
    expect(await who.go("/sign-out", { method: "POST" })).toMatchObject({ status: 303, to: "/sign-in" });
    expect(who.cookies.size).toBe(0);
  });

  it("is the same account each time, also in capitals and between spaces, and another name is another", async () => {
    for (const name of ["alex", "Alex", "  ALEX "]) await signedIn(name);
    await signedIn("alexa");
    const names = (await accounts()).map(({ name }) => name).filter((name) => name.startsWith("alex"));
    expect(names).toEqual(["alex", "alexa"]);
  });

  it("that is new and comes eight times at the same moment makes one account and eight sessions", async () => {
    const before = await sessions();
    await Promise.all(Array.from({ length: 8 }, () => signedIn("eight")));
    expect((await accounts()).filter(({ name }) => name === "eight")).toHaveLength(1);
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

  it("whose account is being deleted is refused", async () => {
    await signedIn("leaving");
    await database.ask("update accounts set deleting_since = now() where name = 'leaving'");
    expect(await type(visitor(), "leaving")).toMatchObject({ status: 303, to: "/sign-in?problem=deleting", cookies: [] });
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
  const both = async (id: string) => (await accounts()).filter(({ name, discord_id }) => name === id || discord_id === id);

  it("when the name is the player's Discord id, and comes first", async () => {
    const { id } = newPlayer();
    await signedIn(id);
    await inDiscord({ ...newPlayer("Made-up name one"), id });
    expect((await both(id)).map(({ name, discord_id }) => [name, discord_id])).toEqual([[id, null], ["Made-up name one", id]]);
  });

  it("when the Discord player comes first", async () => {
    const { id } = newPlayer();
    await inDiscord({ ...newPlayer("Made-up name two"), id });
    expect(nameOn(await (await signedIn(id)).go("/"))).toBe(id);
    expect((await both(id)).map(({ name, discord_id }) => [name, discord_id])).toEqual([["Made-up name two", id], [id, null]]);
  });

  it("when a player at Discord is called as a name account", async () => {
    await signedIn("namesake");
    await inDiscord(newPlayer("namesake"));
    expect((await accounts()).filter(({ name }) => name === "namesake").map(({ discord_id }) => discord_id === null)).toEqual([true, false]);
  });
});

it("with the setting off, neither program takes the session of a name account, and Discord's still count", async () => {
  const named = await signedIn("only-by-name");
  await using server = await Server.start(database.address);
  const session = await startSession(database.address);
  try {
    const player = server.visitor();
    await player.signIn(server.discord);
    expect((await player.go("/")).status).toBe(200);
    const opened = await ask(session.port, { cookie: cookieOf(player) });
    expect(typeof opened).not.toBe("number");

    const same = server.visitor();
    for (const [name, value] of named.cookies) same.cookies.set(name, value);
    expect(await same.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
    expect((await same.go("/session/renew", { method: "POST" })).status).toBe(401);
    expect(await ask(session.port, { cookie: cookieOf(named) })).toBe(401);
  } finally {
    await session.program.stop();
  }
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
    ["a body of no stated length", { ...FORM, "transfer-encoding": "chunked" }, "name=mallory", 413],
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
      expect(await askAt(`ws://${host}/_next/hmr`, { headers: { origin: dev.home, [header]: "203.0.113.9" } }).then((opened) => typeof opened !== "number", () => false), header).toBe(false);
    }
  });

  it("can read nothing: no answer allows another site to", async () => {
    const who = await signedIn("unread");
    for (const path of ["/", "/sign-in", "/health"]) {
      const { headers } = await fetch(dev.home + path, { redirect: "manual", headers: { origin: "https://evil.example", cookie: cookieOf(who) } });
      expect([...headers.keys()].filter((name) => name.startsWith("access-control")), path).toEqual([]);
    }
  });

  it("gets no WebSocket, of the app or of Next.js's development tools", async () => {
    const who = await signedIn("unheard");
    const [next, session] = dev.ports;
    const opens = (address: string, origin: string, host?: string) =>
      askAt(address, { headers: { origin, cookie: cookieOf(who), ...(host && { host }) } }).then((opened) => typeof opened !== "number", () => false);
    const [app, tools] = [`ws://localhost:${session}/ws`, `ws://localhost:${next}/_next/hmr`];
    for (const address of [app, tools]) {
      expect(await opens(address, dev.home), address).toBe(true); // so the address is right
      for (const origin of ["https://evil.example", "http://localhost:1", `http://a.localhost:${next}`]) expect(await opens(address, origin), `${address} ${origin}`).toBe(false);
    }
    expect(await opens(tools, dev.home, `evil.example:${next}`)).toBe(false);
  });
});

it("both programs listen on this computer alone", async (test) => {
  const outside = Object.values(networkInterfaces()).flat().find((one) => one && !one.internal && one.family === "IPv4")?.address;
  if (!outside) return test.skip("this computer has no address of its own in a network");
  // Only true and false go through expect: the address is nobody's business, also not when this fails.
  const answers = (host: string, port: string) => new Promise<boolean>((resolve) => {
    const socket = connect(Number(port), host).setTimeout(5000);
    const say = (is: boolean) => { socket.destroy(); resolve(is); };
    socket.on("connect", () => say(true)).on("error", () => say(false)).on("timeout", () => say(false));
  });
  for (const port of dev.ports) {
    expect(await answers("localhost", port)).toBe(true);
    expect(await answers(outside, port)).toBe(false);
  }
});

it("no name is in the output of any program", async () => {
  const names = (await accounts()).map(({ name }) => name);
  expect(names.length).toBeGreaterThan(8);
  const written = dev.program.output;
  expect(written).toContain("/sign-in/name"); // Next.js writes a line for each request in development
  // "first" and the like are ordinary words; these are not.
  for (const name of ["alexa", "only-by-name", "rebound", "unheard", "namesake", "mallory", "MARKER"]) expect(written).not.toContain(name);
  // A developer's Postgres writes the row beside each error, so there must be none.
  expect(postgres.program.output).not.toMatch(/ERROR/);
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
