// The look (the spec's section 2): a WebSocket lives at most 5 seconds after its session ended, whatever the database does, and a
// good one is not closed for a single missed answer. First with both programs and Postgres, then with a clock of the test's own.
import { once } from "node:events";
import { connect, type AddressInfo, type Socket } from "node:net";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { Sockets } from "../../session/sockets.ts";
import type { Player } from "../../shared/sign-in.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { ask, cookieOf, open, runSession, startSession, type Page, type Session } from "../session.ts";
import { GOOD } from "../settings.ts";
import { Silent } from "../silent.ts";
import type { Visitor } from "../visitor.ts";

const COOKIE = "__Host-leafpeek.session_token";
const health = async (port: number) => (await fetch(`http://127.0.0.1:${port}/health`)).status;

/** A browser that never confirms a close, and what it is sent after the welcome. */
class Mute {
  heardMore = false;
  /** When it was sent the close, and when it was cut. */
  readonly closed: Promise<number>;
  readonly cut: Promise<number>;

  private constructor(socket: Socket) {
    // Not with `once` of node:events, which fails at an error: Windows resets the connection of a program ended by force, and
    // a test that awaits neither of these would leave that failure unhandled.
    this.closed = new Promise<Buffer>((heard) => socket.once("data", heard)).then((frame) => {
      const at = performance.now();
      expect(frame[0]).toBe(0x88);
      socket.write(Buffer.from([0x89, 0x80, 0, 0, 0, 0])); // a ping, which an open WebSocket answers
      socket.on("data", () => { this.heardMore = true; });
      return at;
    });
    this.cut = new Promise((closed) => socket.once("close", closed)).then(() => performance.now());
  }

  static async open(port: number, visitor: Visitor): Promise<Mute> {
    const socket = connect(port, "127.0.0.1").on("error", () => undefined);
    socket.write(["GET /ws HTTP/1.1", "Host: x", "Upgrade: websocket", "Connection: Upgrade", "Sec-WebSocket-Version: 13",
      "Sec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==", `Origin: ${GOOD.LEAFPEEK_ADDRESS}`, `Cookie: ${cookieOf(visitor)}`, "", ""].join("\r\n"));
    let heard = "";
    while (!heard.includes('"}')) heard += String((await once(socket, "data"))[0]); // to the end of the welcome
    expect(heard).toMatch(/^HTTP\/1\.1 101 /);
    return new Mute(socket);
  }

  /** It is cut soon after the close, at most 5 seconds after its session ended. */
  async expectCut(ended: number): Promise<void> {
    const [closed, cut] = await Promise.all([this.closed, this.cut]);
    expect(cut - closed).toBeGreaterThan(800);
    expect(cut - closed).toBeLessThan(1400);
    expect(cut - ended).toBeLessThan(5000);
    expect(this.heardMore).toBe(false);
  }
}

/** The WebSocket is closed with this code, at most 5 seconds after its session ended. */
async function expectClosed(page: Page, code: number, ended: number): Promise<void> {
  const closed = await page.closed;
  expect(closed.code).toBe(code);
  expect(closed.at - ended).toBeLessThan(5000);
}

describe("with both programs", () => {
  let database: Database;
  let server: Server;
  let silent: Silent;
  let session: Session;
  let visitor: Visitor;

  beforeAll(async () => {
    database = await serverDatabase();
    server = await Server.start(database.address);
  });
  afterAll(async () => {
    await server?.[Symbol.asyncDispose]();
    await database?.[Symbol.asyncDispose]();
  });
  // Each test has a session program of its own, so that a line of its output is about this test.
  beforeEach(async () => {
    silent = await Silent.before(database.address);
    session = await startSession(silent.address);
    server.discord.player = newPlayer();
    visitor = await signedIn();
  });
  afterEach(async () => {
    await session?.program.stop();
    await silent?.[Symbol.asyncDispose]();
    expect(server.leaks(session.program.output)).toEqual([]);
  });

  async function signedIn(): Promise<Visitor> {
    const one = server.visitor();
    await one.signIn(server.discord);
    return one;
  }
  const tokenOf = (who: Visitor) => decodeURIComponent(who.cookies.get(COOKIE)!).split(".")[0]!;
  it("signing out closes the session's WebSockets and leaves the account's others; signing out everywhere closes those", async () => {
    const other = await signedIn();
    const [one, two, three] = [await open(session.port, visitor), await open(session.port, visitor), await open(session.port, other)];
    let ended = performance.now();
    await visitor.signOut();
    await Promise.all([one, two].map((page) => expectClosed(page, 4401, ended)));
    await three.isOpen();
    const again = await signedIn();
    const four = await open(session.port, again);
    ended = performance.now();
    await again.signOut("/sign-out/everywhere");
    await Promise.all([three, four].map((page) => expectClosed(page, 4401, ended)));
  });

  it("a session that expires closes its WebSocket, and one that is renewed does not", async () => {
    const other = await signedIn();
    const [expires, renewed] = [await open(session.port, visitor), await open(session.port, other)];
    await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [tokenOf(other)]);
    expect((await other.go("/session/renew", { method: "POST" })).cookies).toHaveLength(1);
    const ended = performance.now();
    await database.ask("update sign_in_sessions set expires_at = now() where token = $1", [tokenOf(visitor)]);
    await expectClosed(expires, 4401, ended);
    await silent.nextAnswer();
    await renewed.isOpen();
  });

  it("an account that is being deleted has its WebSockets closed, and gets no new one", async () => {
    const [cookie, page] = [cookieOf(visitor), await open(session.port, visitor)];
    server.discord.player = newPlayer();
    const other = await open(session.port, await signedIn());
    const ended = performance.now();
    await database.ask(`update accounts set deleting_since = now()
      where id = (select account_id from sign_in_sessions where token = $1)`, [tokenOf(visitor)]);
    await expectClosed(page, 4401, ended);
    expect(await ask(session.port, { cookie })).toBe(401);
    await other.isOpen();
  });

  /** Ends the visitor's session while the look cannot be answered: every WebSocket is closed in time, and no other opens. */
  async function expectAllClosed(table = "sign_in_sessions"): Promise<Visitor> {
    const other = await signedInBefore;
    const ended = performance.now();
    await database.ask(`delete from ${table} where token = $1`, [tokenOf(visitor)]);
    await Promise.all([...pages.map((page) => expectClosed(page, 1013, ended)), mute.expectCut(ended)]);
    expect(await ask(session.port, { cookie: cookieOf(other) })).toBe(503);
    expect(await health(session.port)).toBe(503);
    return other;
  }
  let signedInBefore: Promise<Visitor>;
  let pages: Page[];
  let mute: Mute;
  const openTwo = async () => {
    signedInBefore = signedIn();
    pages = [await open(session.port, visitor), await open(session.port, await signedInBefore)];
    mute = await Mute.open(session.port, visitor);
    expect(await health(session.port)).toBe(200);
  };
  const expectWellAgain = async (other: Visitor) => {
    await session.program.line(/the look at the sessions is good again/);
    await (await open(session.port, other)).isOpen();
    expect(await ask(session.port, { cookie: cookieOf(visitor) })).toBe(401);
    expect(await health(session.port)).toBe(200);
  };

  it.each([["and then speaks again", false], ["and then answers only on new connections", true]])("Postgres goes silent right after a look, %s", async (_, forget) => {
    await openTwo();
    await silent.nextAnswer(); // the longest wait: the last good look began just before the session ends
    silent.silence();
    const other = await expectAllClosed();
    silent.speak({ forget });
    await session.program.line(/the look at the sessions is good again/);
    // The first opening meets a connection that stays silent. It is refused after its second, and the connection is given up.
    if (forget) expect(await ask(session.port, { cookie: cookieOf(other) })).toBe(503);
    await expectWellAgain(other);
  });

  it("Postgres answers every look with an error", async () => {
    await openTwo();
    await silent.nextAnswer();
    await database.ask("alter table sign_in_sessions rename to away");
    let other: Visitor;
    try {
      other = await expectAllClosed("away");
    } finally {
      await database.ask("alter table away rename to sign_in_sessions");
    }
    await expectWellAgain(other);
    expect(session.program.output.match(/a look at the sessions failed/g)).toHaveLength(1); // not one for each look
  });

  it("one missed answer closes nobody", async () => {
    await openTwo();
    await silent.swallow();
    await session.program.line(/a look at the sessions failed error=NoAnswer/);
    await session.program.line(/the look at the sessions is good again/);
    await silent.nextAnswer(); // by now more than 4 seconds have passed since the last good look before the missed one
    await Promise.all(pages.map((page) => page.isOpen()));
    expect(await health(session.port)).toBe(200);
  });

  it("a browser that does not confirm the close is cut, and is sent nothing more", async () => {
    const mute = await Mute.open(session.port, visitor);
    const ended = performance.now();
    await visitor.signOut();
    await mute.expectCut(ended);
  });

  it("the program does not start when its first look fails", async () => {
    await database.ask("alter table sign_in_sessions rename to away");
    try {
      await using program = runSession(database.address);
      expect(await program.ended).toBe(1);
      expect(program.output).toContain("the start failed error=error code=42P01");
      expect(program.output).not.toContain("has started");
    } finally {
      await database.ask("alter table away rename to sign_in_sessions");
    }
  });
});

describe("with a clock of the test's own", () => {
  /** The sessions that are good. The cookie of a request is its session's name. */
  let good: Set<string>;
  /** Every look: when it began, and what it asked about. */
  let looks: { at: number; asked: string[] }[];
  /** While set, what is asked is answered when the test says so, with what was true when it was asked. */
  let held: { look?: PromiseWithResolvers<void>; check?: PromiseWithResolvers<void> };
  let sockets: Sockets;
  let port: number;
  let began: number;

  beforeEach(async () => {
    for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value);
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
    [good, looks, held, began] = [new Set(["a", "b"]), [], {}, performance.now()];
    sockets = new Sockets(async (cookie) => {
      const player: Player | "nobody" = good.has(cookie!) ? { session: cookie!, account: "", name: "", by: "discord" } : "nobody";
      await held.check?.promise;
      return player;
    }, async (asked) => {
      looks.push({ at: time(), asked });
      const answer = asked.filter((session) => good.has(session));
      await held.look?.promise;
      return answer;
    });
    await sockets.look.start();
    sockets.server.listen(0, "127.0.0.1");
    await once(sockets.server, "listening");
    ({ port } = sockets.server.address() as AddressInfo);
  });
  afterEach(async () => {
    vi.restoreAllMocks();
    await sockets.stop();
    vi.useRealTimers();
    vi.unstubAllEnvs();
  });

  const time = () => performance.now() - began;
  const until = (moment: number) => vi.advanceTimersByTimeAsync(moment - time());
  const hold = () => Promise.withResolvers<void>();
  const page = async (cookie: string) => {
    const opened = await ask(port, { cookie });
    if (typeof opened === "number") throw new Error(`refused with ${opened}`);
    return opened;
  };
  /** Asks for a WebSocket whose check is held; gives the answer to come, once the check has begun. */
  async function checking(cookie: string): Promise<{ answer: Promise<Page | number> }> {
    held.check = hold();
    const upgrade = once(sockets.server, "upgrade");
    const answer = ask(port, { cookie });
    await upgrade;
    return { answer };
  }

  it("looks every 2 seconds, also when no WebSocket is open, and a quarter of a second after a failure", async () => {
    await until(2000);
    const one = await page("a");
    const two = await page("a");
    await until(4000);
    held.look = hold(); // the look at 6 seconds has no answer
    await until(7249);
    held.look = undefined;
    await until(9250);
    held.look = hold();
    await until(11_250);
    held.look.reject(new Error("an answer that is an error"));
    await vi.advanceTimersByTimeAsync(0);
    held.look = undefined;
    await until(11_500);
    expect(looks.map(({ at }) => at)).toEqual([0, 2000, 4000, 6000, 7250, 9250, 11_250, 11_500]);
    expect(looks.map(({ asked }) => asked.length)).toEqual([0, 0, 1, 1, 1, 1, 1, 1]);
    await one.isOpen();
    await two.isOpen();
  });

  it("a WebSocket that opens while a look waits for its answer stays open after it, and after the next look", async () => {
    held.look = hold();
    await until(2000);
    const one = await page("a");
    held.look.resolve();
    await vi.advanceTimersByTimeAsync(0);
    await one.isOpen();
    held.look = undefined;
    await until(4000);
    expect(looks.at(-1)).toEqual({ at: 4000, asked: ["a"] });
    await one.isOpen();
  });

  it("a session that ends between the check and the upgrade ends with a closed WebSocket", async () => {
    const { answer } = await checking("a");
    good.delete("a");
    held.check!.resolve();
    const one = await answer as Page;
    await one.isOpen();
    await until(2000);
    expect((await one.closed).code).toBe(4401);
  });

  it("an opening whose check has no answer after 1 second is refused with 503", async () => {
    const { answer } = await checking("a");
    await until(1000);
    expect(await answer).toBe(503);
  });

  it("an opening whose check was answered after more than 1 second, before our timer could say so, is refused with 503", async () => {
    const { answer } = await checking("a");
    const now = performance.now.bind(performance);
    vi.spyOn(performance, "now").mockImplementation(() => now() + 1001);
    held.check!.resolve();
    expect(await answer).toBe(503);
  });

  it("an opening is refused with 503 when the last good look is 4 seconds old before the check, or by its end", async () => {
    held.look = hold();
    await until(3500);
    const { answer } = await checking("a");
    await until(4000);
    held.check!.resolve();
    expect(await answer).toBe(503);
    held.check = undefined;
    expect(await ask(port, { cookie: "a" })).toBe(503);
    expect(await health(port)).toBe(503);
  });

  it("a WebSocket is closed with 1013 when 4 seconds have passed since its session was last known to be good", async () => {
    held.look = hold();
    await until(500);
    const one = await page("a");
    await until(1000);
    const { answer } = await checking("b"); // known to be good from the beginning of its check, not from its end
    await until(1900);
    held.check!.resolve();
    const two = await answer as Page;
    await until(4499);
    await one.isOpen();
    await until(4500);
    expect((await one.closed).code).toBe(1013);
    await until(4999);
    await two.isOpen();
    await until(5000);
    expect((await two.closed).code).toBe(1013);
  });

  it("a good look counts from its beginning, and never sets a WebSocket's time back", async () => {
    const one = await page("a");
    held.look = hold();
    await until(2500); // the look at 2 seconds waits
    const two = await page("a");
    const answer = held.look;
    held.look = hold(); // the ones after it have no answer
    answer.resolve();
    await until(5999);
    await one.isOpen();
    expect(await health(port)).toBe(200);
    await until(6000);
    expect((await one.closed).code).toBe(1013);
    expect(await health(port)).toBe(503);
    await until(6499);
    await two.isOpen();
    await until(6500);
    expect((await two.closed).code).toBe(1013);
  });

  it("an answer that comes after its second is ignored", async () => {
    const one = await page("a");
    const late = held.look = hold();
    good.delete("a");
    await until(3000);
    good.add("a");
    held.look = undefined;
    late.resolve();
    await until(3249);
    await one.isOpen();
    await until(3250);
    await one.isOpen();
  });
});
