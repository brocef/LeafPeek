// What a player sees while the database is away (the spec's section 5), and that all is well again without a restart.
import pg from "pg";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, waiting, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { Silent } from "../silent.ts";
import { markOn, nameOn, type Visitor } from "../visitor.ts";

const AWAY = "The server cannot reach its database. Try again in a minute.";
const STILL = "You are still signed in, because the server cannot reach its database. Try again in a minute.";
const SESSION = "__Host-leafpeek.session_token";

let database: Database;
let silent: Silent;
let server: Server;
let visitor: Visitor;
let name: string;
let mark: string | undefined; // of the page that the visitor has open

beforeAll(async () => {
  database = await serverDatabase();
  silent = await Silent.before(database.address);
  server = await Server.start(silent.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await silent?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  name = server.discord.player.global_name;
  visitor = server.visitor();
  await visitor.signIn(server.discord);
  mark = markOn(await visitor.go("/"));
});

const post = (who: Visitor, path: string) => who.go(path, { method: "POST" });

/** Runs the work while a table has another name, so that Postgres answers each question about it with an error. */
async function without(table: string, work: () => Promise<void>): Promise<void> {
  await database.ask(`alter table ${table} rename to away`);
  await work().finally(() => database.ask(`alter table away rename to ${table}`));
}

/** The page says this, shows no name, and offers to try again. */
async function expectSentence(path: string, sentence: string): Promise<void> {
  const page = await visitor.go(path);
  expect(page.status).toBe(200);
  expect(page.text).toContain(sentence);
  expect(page.text).toContain("Try again\n");
  expect(page.html).not.toContain(name);
}

const expectSignedIn = async () => expect(nameOn(await visitor.go("/"))).toBe(name);

describe("a table is out of reach", () => {
  it.each(["/sign-out", "/sign-out/everywhere"] as const)("%s keeps the cookie and says that the player is still signed in", async (path) => {
    const cookie = visitor.cookies.get(SESSION);
    await without("sign_in_sessions", async () => {
      const answer = await visitor.signOut(path, mark);
      expect(visitor.cookies.get(SESSION)).toBe(cookie);
      expect(answer.status).toBe(303);
      await expectSentence(answer.to!, STILL);
    });
    await expectSignedIn();
  });

  it("the sign-out can read the session and not delete it", async () => {
    await database.ask(`create function refuse() returns trigger language plpgsql as $$ begin raise 'MARKER'; end $$;
      create trigger refuse before delete on sign_in_sessions for each row execute function refuse()`);
    try {
      for (const path of ["/sign-out", "/sign-out/everywhere"] as const) {
        const answer = await visitor.signOut(path, mark);
        expect(answer.cookies).toEqual([]);
        expect(answer.to).toBe("/?problem=still_signed_in#/profile"); // the page then says it (test/browser/pages.test.ts)
      }
    } finally {
      await database.ask("drop function refuse() cascade");
    }
    await expectSignedIn();
  });

  it.each(["sign_in_sessions", "accounts"])("%s: the pages, the button, the renewal and the news say so", async (table) => {
    await without(table, async () => {
      await expectSentence("/", AWAY);
      await expectSentence("/sign-in", AWAY);
      expect((await post(visitor, "/sign-in/start")).to).toBe("/sign-in?problem=database");
      for (const path of ["/session/renew", "/news"]) expect(await post(visitor, path), path).toMatchObject({ status: 503, news: undefined, cookies: [] });
    });
    await expectSignedIn();
  });

  it("sign_in_attempts: no sign-in begins, and none ends", async () => {
    const other = server.visitor();
    const back = server.discord.agree(await other.start());
    await without("sign_in_attempts", async () => {
      expect((await post(server.visitor(), "/sign-in/start")).to).toBe("/sign-in?problem=database");
      expect((await other.go(back)).to).toBe("/sign-in?problem=database");
    });
    expect((await server.visitor().go("/sign-in?problem=database")).text).toContain(AWAY);
  });

  it.each(["discord_identities", "accounts", "sign_in_sessions"])("%s: a sign-in does not end, and makes no session", async (table) => {
    const other = server.visitor();
    const back = server.discord.agree(await other.start());
    await without(table, async () => {
      expect((await other.go(back)).to).toBe("/sign-in?problem=database");
    });
    expect(other.cookies.has(SESSION)).toBe(false);
  });
});

it("a table is out of reach when the first player comes, and all is well once it is back", async () => {
  await using own = await serverDatabase();
  await using first = await Server.start(own.address);
  await own.ask("alter table sign_in_attempts rename to away");
  expect((await post(first.visitor(), "/sign-in/start")).to).toBe("/sign-in?problem=database");
  await own.ask("alter table away rename to sign_in_attempts");
  await first.visitor().signIn(first.discord);
  expect(first.leaks()).toEqual([]);
});

/** Every address at once, so that a silent database is waited for only once. */
async function expectAway(): Promise<void> {
  const other = server.visitor();
  const began = performance.now();
  const [start, signOut, everywhere, renew, news, health] = await Promise.all([
    post(other, "/sign-in/start"), visitor.signOut("/sign-out", mark), visitor.signOut("/sign-out/everywhere", mark), post(visitor, "/session/renew"), post(visitor, "/news"), visitor.go("/health"),
    expectSentence("/", AWAY), expectSentence("/sign-in", AWAY), expectSentence("/?problem=still_signed_in", STILL),
  ]);
  expect(performance.now() - began).toBeLessThan(10_000);
  expect([start.to, signOut.to, everywhere.to]).toEqual(["/sign-in?problem=database", "/?problem=still_signed_in#/profile", "/?problem=still_signed_in#/profile"]);
  expect([renew.status, news.status, health.status]).toEqual([503, 503, 503]);
  expect([renew.news, news.news]).toEqual([undefined, undefined]);
  expect(visitor.cookies.has(SESSION)).toBe(true);
}

describe("Postgres", () => {
  it("has stopped, and is started again", async () => {
    await silent.stop();
    try {
      await expectAway();
    } finally {
      await silent.start();
    }
    await expectSignedIn();
  });

  it("takes connections and never answers, and then does", async () => {
    silent.silence();
    try {
      await expectAway();
    } finally {
      silent.speak();
    }
    await expectSignedIn();
  });

  it("answers again only on new connections", async () => {
    silent.silence();
    try {
      await expectAway();
    } finally {
      silent.speak({ forget: true });
    }
    await expectSignedIn();
  });

  it("goes silent while Discord is asked", async () => {
    const other = server.visitor();
    server.discord.me = (response) => {
      silent.silence();
      response.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify(server.discord.player));
    };
    try {
      expect((await other.go(server.discord.agree(await other.start()))).to).toBe("/sign-in?problem=database");
    } finally {
      server.discord.me = undefined;
      silent.speak();
    }
  });
});

describe("the sessions table is locked", () => {
  let locker: pg.Client;
  beforeEach(async () => {
    locker = new pg.Client({ connectionString: database.address });
    await locker.connect();
    await locker.query("begin; lock table sign_in_sessions in access exclusive mode");
  });
  afterEach(() => locker.end());

  it("eight requests get the sentence, and none of their questions goes on in Postgres", async () => {
    await Promise.all(Array.from({ length: 8 }, () => expectSentence("/", AWAY)));
    await expect.poll(() => waiting(database), { timeout: 3000 }).toBe(0);
  });

  it("a sign-in that Discord answered in time ends well, though the database takes it past the 15 seconds", async () => {
    await locker.query("rollback");
    const other = server.visitor();
    const back = server.discord.agree(await other.start());
    await locker.query("begin; lock table sign_in_sessions in access exclusive mode");
    const limit = server.discord.nextLimit();
    const answer = other.go(back);
    const end = await limit;
    await expect.poll(() => waiting(database), { timeout: 3000 }).toBe(1);
    end();
    await locker.query("rollback");
    expect((await answer).to).toBe("/");
    expect((await other.go("/")).status).toBe(200);
  });
});

it("the output holds nothing of a player, no secret and no stack of an error", () => {
  expect(server.leaks()).toEqual([]);
});
