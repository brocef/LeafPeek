// The session program: its start, which openings it refuses, and its end (the spec's section 6). Sessions are made by signing in
// at Next.js, as players do.
import { connect } from "node:net";
import { once } from "node:events";
import { afterAll, beforeAll, beforeEach, describe, expect, it, onTestFinished } from "vitest";
import { NUMBER } from "../../shared/database.ts";
import { emptyDatabase, serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { needsSigterm } from "../program.ts";
import { Server } from "../server.ts";
import { ask, cookieOf, open, runSession, startSession, type Session } from "../session.ts";
import { BROKEN, GOOD, holdsASecret } from "../settings.ts";
import { markOn, PLANTED, type Visitor } from "../visitor.ts";

const COOKIE = "__Host-leafpeek.session_token";

let database: Database;
let server: Server;
let session: Session;
let visitor: Visitor;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
  session = await startSession(database.address);
});
afterAll(async () => {
  await session?.program.stop();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  visitor = server.visitor();
  await visitor.signIn(server.discord);
});

const tokenOf = (who: Visitor) => decodeURIComponent(who.cookies.get(COOKIE)!).split(".")[0]!;

describe("the session program ends at its start and never listens", () => {
  it.each(BROKEN)("when %s is wrong, case %#", async (name, changes) => {
    await using program = runSession(database.address, changes);
    expect(await program.ended).toBe(2);
    expect(program.output).toMatch(new RegExp(`^${name} `, "m"));
    expect(program.output).not.toContain("has started");
    expect(holdsASecret(program.output)).toBe(false);
  });

  it("when the database is one number behind, or ahead", async () => {
    await using behind = await emptyDatabase();
    await using ahead = await serverDatabase();
    await ahead.ask("insert into migrations (number) values ($1)", [NUMBER + 1]);
    for (const [{ address }, number] of [[behind, NUMBER - 1], [ahead, NUMBER + 1]] as const) {
      await using program = runSession(address);
      expect(await program.ended).toBe(2);
      expect(program.output).toContain(`The database is at ${number}, this program expects ${NUMBER}.`);
      expect(program.output).not.toContain("has started");
    }
  });

  it("when there is no such database", async () => {
    await using program = runSession(`${database.address}_not_there`);
    expect(await program.ended).toBe(1);
    expect(program.output).toContain("the start failed error=error code=3D000");
    expect(program.output).not.toContain("not_there");
  });
});

describe("an opening", () => {
  it("with a session, from our own page, gives a WebSocket", async () => {
    await (await open(session.port, visitor)).isOpen();
  });

  it("is greeted first with the version and the mark of its account, and with nothing else of the player", async () => {
    const page = await open(session.port, visitor);
    const mark = markOn(await visitor.go("/"));
    expect(await page.first).toBe(`{"type":"welcome","version":"development","account":"${mark}"}`);
    const [row] = await database.ask("select id, account_id from sign_in_sessions where token = $1", [tokenOf(visitor)]);
    for (const secret of [tokenOf(visitor), row.id, row.account_id]) expect((await page.first).includes(secret)).toBe(false);
  });

  it.each(["/", "/ws/", "/ws/x", "/wss", "/health", "//ws", "/WS"])("at %s is refused with 404", async (path) => {
    expect(await ask(session.port, { cookie: cookieOf(visitor), path })).toBe(404);
  });

  it.each([
    "https://evil.example", "https://sub.play.example", "https://play.example.evil.example", "http://play.example", "https://play.example:444",
    "https://play.example/", "https://PLAY.example", "https://play.example\xA0", "https://play.example, https://play.example", "null", null,
  ])("from %s is refused with 403", async (origin) => {
    expect(await ask(session.port, { cookie: cookieOf(visitor), origin })).toBe(403);
  });

  it.each([
    ["none", () => undefined],
    ["one with no signature", (value: string) => `${COOKIE}=${value.split(".")[0]}`],
    ["one with another signature", (value: string) => `${COOKIE}=${value.split(".")[0]}.${"A".repeat(43)}%3D`],
    ["one with the signature of another token", (value: string) => `${COOKIE}=x${value}`],
    ["the token in the address of another cookie", (value: string) => `leafpeek.session_token=${value}`],
  ])("with a cookie that is not ours, %s, is refused with 401", async (_, change) => {
    expect(await ask(session.port, { cookie: change(visitor.cookies.get(COOKIE)!) })).toBe(401);
  });

  it.each(PLANTED)("with the attacker's cookie, planted %s, is refused with 401", async (_, plant) => {
    expect(await ask(session.port, { cookie: plant(cookieOf(visitor)) })).toBe(401);
  });

  it("with a session that has expired, was signed out, or whose account is being deleted, is refused with 401", async () => {
    const [expired, signedOut, deleting] = [cookieOf(visitor), server.visitor(), server.visitor()];
    await database.ask("update sign_in_sessions set expires_at = now() - interval '1 second' where token = $1", [tokenOf(visitor)]);
    expect(await ask(session.port, { cookie: expired })).toBe(401);

    await signedOut.signIn(server.discord);
    const cookie = cookieOf(signedOut);
    await signedOut.signOut();
    expect(await ask(session.port, { cookie })).toBe(401);

    await deleting.signIn(server.discord);
    await database.ask("update accounts set deleting_since = now() where name = $1", [server.discord.player.global_name]);
    expect(await ask(session.port, { cookie: cookieOf(deleting) })).toBe(401);
  });

  it("is refused with 503 while the sessions cannot be read", async () => {
    await database.ask("alter table sign_in_sessions rename to away");
    try {
      expect(await ask(session.port, { cookie: cookieOf(visitor) })).toBe(503);
    } finally {
      await database.ask("alter table away rename to sign_in_sessions");
    }
    await (await open(session.port, visitor)).isOpen();
  });

  it("does not renew the session", async () => {
    await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [tokenOf(visitor)]);
    const row = () => database.ask("select * from sign_in_sessions where token = $1", [tokenOf(visitor)]);
    const before = await row();
    await open(session.port, visitor);
    expect(await row()).toEqual(before);
  });

  it("that the browser gives up during the check harms nobody", async () => {
    const page = await open(session.port, visitor);
    const request = ["GET /ws HTTP/1.1", "Host: x", "Upgrade: websocket", "Connection: Upgrade", "Sec-WebSocket-Version: 13",
      "Sec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==", `Origin: ${GOOD.LEAFPEEK_ADDRESS}`, `Cookie: ${cookieOf(visitor)}`, "", ""].join("\r\n");
    await Promise.all(Array.from({ length: 10 }, async () => {
      const socket = connect(session.port, "127.0.0.1");
      await once(socket, "connect");
      await new Promise((sent) => { socket.write(request, sent); });
      socket.resetAndDestroy();
    }));
    await page.isOpen();
  });
});

describe("a WebSocket", () => {
  it.each([["text", "hello"], ["bytes", Buffer.from([1, 2])], ["nothing", ""]])("that sends a message, %s, is closed with 1008, and no other", async (_, message) => {
    const [one, other] = [await open(session.port, visitor), await open(session.port, visitor)];
    one.send(message);
    expect((await one.closed).code).toBe(1008);
    await other.isOpen();
  });

  it("that sends more than 1 KB, or what is no message at all, is closed, and no other", async () => {
    const [long, broken, other] = [await open(session.port, visitor), await open(session.port, visitor), await open(session.port, visitor)];
    long.send("x".repeat(1025));
    expect((await long.closed).code).toBe(1009);
    broken.sendRaw([0xff, 0xff, 0xff, 0xff]);
    expect((await broken.closed).code).toBe(1002);
    await other.isOpen();
  });
});

it.each(["/", "/ws", "/anything"])("an ordinary request for %s is answered 404", async (path) => {
  for (const method of ["GET", "POST"]) expect((await fetch(`http://127.0.0.1:${session.port}${path}`, { method })).status).toBe(404);
});

it("closes every WebSocket with 1001 when it is stopped, and ends with code 0", async (test) => {
  needsSigterm(test);
  const own = await startSession(database.address);
  try {
    const pages = [await open(own.port, visitor), await open(own.port, visitor)];
    own.program.signal("SIGTERM");
    expect((await Promise.all(pages.map(({ closed }) => closed))).map(({ code }) => code)).toEqual([1001, 1001]);
    expect(await own.program.ended).toBe(0);
    expect(own.program.output).toContain("the session program has stopped");
  } finally {
    await own.program.stop();
  }
});

it("ends by itself in a test whose process is gone, so that no run leaves one behind", async () => {
  const own = await startSession(database.address);
  onTestFinished(() => own.program.stop());
  await own.program.cutTie();
  expect(await own.program.ended).toBe(1);
});

it("says why it refused, and nothing of a player", async () => {
  await ask(session.port, {});
  await session.program.line(/an opening was refused status=401/);
  expect(server.leaks(session.program.output)).toEqual([]);
});
