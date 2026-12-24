// What a player sees while Supabase is away, and that nobody is signed out by it.
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { Between } from "../between.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { accountOn, nameOn, ONLY_NOW, type Visitor } from "../visitor.ts";

const AWAY = "The sign-in is not answering. Try again in a minute.";
const STILL = "You are still signed in, because the sign-in is not answering. Try again in a minute.";

const between = new Between();
let database: Database;
let server: Server;
let visitor: Visitor;
let name: string;
let account: string | undefined; // of the page that the visitor has open

beforeAll(async () => {
  await between.open();
  database = await serverDatabase();
  server = await Server.start(database.address, { SUPABASE_URL: between.address, NODE_OPTIONS: `--import ${new URL("../less-time.mjs", import.meta.url)}` });
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await between.close();
});
beforeEach(async () => {
  between.instead = () => undefined;
  server.discord.player = newPlayer();
  name = server.discord.player.global_name;
  visitor = server.visitor();
  await visitor.signIn(server.discord);
  account = accountOn(await visitor.go("/"));
});

const post = (who: Visitor, path: string) => who.go(path, { method: "POST" });

/** The page says this, shows no name, and offers to try again. */
async function expectSentence(path: string, sentence: string): Promise<void> {
  const page = await visitor.go(path);
  expect(page).toMatchObject({ status: 200, cookies: [] });
  expect(page.text).toContain(sentence);
  expect(page.text).toContain("Try again\n");
  expect(page.html).not.toContain(name);
}

const answers = (status: number, body: string): Way => [`answers ${status}`, () => { between.instead = () => ({ status, body }); }, () => { between.instead = () => undefined; }];
type Way = [string, () => Promise<void> | void, () => Promise<void> | void];
const WAYS: Way[] = [
  ...[500, 503].map((status) => answers(status, '{"code":"unexpected_failure","message":"MARKER"}')),
  answers(502, "<h1>MARKER</h1>"), // a gateway's own words
  answers(401, '{"message":"Invalid API key MARKER"}'), // our key is wrong there, or was changed
  ["never answers", () => { between.instead = () => "nothing"; }, () => { between.instead = () => undefined; }],
  ["refuses connections", () => between.close(), () => between.open()],
];

describe.each(WAYS)("Supabase %s:", (_, goAway, comeBack) => {
  it("each page and answer says so, no cookie changes, and afterwards the player is signed in as before", async () => {
    const [starting, before] = [server.visitor(), new Map(visitor.cookies)];
    const back = await server.discord.agree(await starting.start());
    await goAway();
    try {
      await expectSentence("/", AWAY);
      await expectSentence("/sign-in", AWAY);
      await expectSentence("/?problem=still_signed_in", STILL);
      expect(await post(visitor, "/news")).toMatchObject({ status: 503, news: undefined, cookies: [] });
      expect(await visitor.signOut("/sign-out/everywhere", account)).toMatchObject({ to: "/?problem=still_signed_in#/profile", cookies: [] });
      expect((await post(visitor, "/sign-in/start")).to).toBe("/sign-in?problem=database");
      expect((await post(server.visitor(), "/sign-in/start")).to).toBe("/sign-in?problem=database");
      expect((await starting.go(back)).to).toBe("/sign-in?problem=database");
      expect(starting.session).toBeUndefined();
      expect(await post(server.visitor(), "/news")).toMatchObject({ status: 401, news: { account: null } }); // who has no cookie is nobody, whoever is away
      expect(visitor.cookies).toEqual(before);
    } finally {
      await comeBack();
    }
    expect(nameOn(await visitor.go("/"))).toBe(name);
  });

  it("a pass that has run out is not renewed, no cookie changes, and afterwards it is", async () => {
    visitor.expire();
    const before = new Map(visitor.cookies);
    await goAway();
    try {
      expect(await post(visitor, "/news")).toMatchObject({ status: 503, news: undefined, cookies: [] });
      expect(visitor.cookies).toEqual(before);
    } finally {
      await comeBack();
    }
    expect(await post(visitor, "/news")).toMatchObject({ status: 204, news: { account } });
  });

  it.each(["good", "run out"])('"Sign out" ends the sign-in in this browser all the same, with a pass that is %s', async (pass) => {
    if (pass === "run out") visitor.expire();
    await goAway();
    try {
      expect(await visitor.signOut("/sign-out", account)).toMatchObject({ to: "/sign-in" });
      expect(visitor.names).toEqual(ONLY_NOW);
    } finally {
      await comeBack();
    }
  });
});

it("a short failure while a pass is renewed is waited out", async () => {
  visitor.expire();
  let left = 2;
  between.instead = () => (left-- > 0 ? { status: 503, body: "{}" } : undefined);
  expect(await post(visitor, "/news")).toMatchObject({ status: 204, news: { account } });
  expect(left).toBeLessThan(0);
});

it("the output holds nothing of a player, no secret and no stack of an error", () => {
  expect(server.next.output).toContain("the sign-in is not answering error=AuthRetryableFetchError");
  expect(server.leaks()).toEqual([]);
});
