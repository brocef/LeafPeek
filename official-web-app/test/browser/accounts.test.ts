// Two accounts in one browser. Ann's page is open, somebody clears the browser's cookies, and Bob signs in in another tab: the browser now sends
// Bob's cookie with everything that Ann's page asks, while her own session goes on.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";
import { ONLY_NOW } from "../visitor.ts";
import { expire, fiveMinutes, hearsNews, namesOfCookies, ourCookies, startChromium, visitorOf } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";

let database: Database;
let program: Database; // the sign-in program's
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;

beforeAll(async () => {
  [database, program] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address, { SUPABASE_SECRET_KEY: DEVELOPMENT_KEY! }); // with it an account can be deleted
  front = new Front(Number(new URL(server.address).port), server.discord);
  browser = await startChromium(NAMES, await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await program?.[Symbol.asyncDispose]();
});

let ann: string;
let bob: string;
let annsPage: Page;
let bobsPage: Page;

const player = (page: Page, name: string) => page.getByRole("navigation").getByRole("link", { name, exact: true });
const sessions = () => program.ask("select s.id from auth.sessions s join auth.users u on u.id = s.user_id where u.raw_user_meta_data->'custom_claims'->>'global_name' = any($1) order by s.id", [[ann, bob]]);

async function signIn(page: Page): Promise<void> {
  await page.goto(HOME);
  await page.getByRole("button", { name: "Sign in with Discord" }).click();
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
}

beforeEach(async () => {
  bob = "";
  context = await browser.newContext();
  context.setDefaultTimeout(10_000); // much less than the 5 minutes after which a page asks by itself
  [annsPage, bobsPage] = [await context.newPage(), await context.newPage()];
  await annsPage.clock.install(); // so that a test can let time pass there
});
afterEach(async () => {
  front.holds = () => undefined;
  await context.close();
});

async function annSignsIn(): Promise<void> {
  server.discord.player = newPlayer();
  ann = server.discord.player.global_name;
  await signIn(annsPage);
  await player(annsPage, ann).waitFor();
}

async function bobSignsIn(): Promise<void> {
  await context.clearCookies();
  server.discord.player = newPlayer();
  bob = server.discord.player.global_name;
  await signIn(bobsPage);
  await player(bobsPage, bob).waitFor();
  expect(await sessions()).toHaveLength(2);
}

describe("Ann's page hears of it from Bob's tab,", () => {
  beforeEach(annSignsIn);

  it("and shows Bob at once", async () => {
    await bobSignsIn();
    const before = await sessions();
    await player(annsPage, bob).waitFor();
    expect(annsPage.url()).toBe(HOME);
    expect(await player(annsPage, ann).count()).toBe(0);
    expect(await sessions()).toEqual(before);
  });

  it("and when it is Ann who signs out there, and in again, her page goes along both times", async () => {
    await bobsPage.goto(`${HOME}#/profile`); // the other tab; it is Ann's in this test
    await player(bobsPage, ann).waitFor();
    const [before] = await sessions();
    await bobsPage.getByRole("button", { name: "Sign out", exact: true }).click();
    await annsPage.waitForURL(`${HOME}sign-in`);
    await bobsPage.getByRole("button", { name: "Sign in with Discord" }).click();
    await bobsPage.getByRole("link", { name: "Authorize" }).click();
    await player(annsPage, ann).waitFor();
    expect(annsPage.url()).toBe(HOME);
    const now = await sessions();
    expect(now).toHaveLength(1);
    expect(now[0].id).not.toBe(before.id);
  });
});

/** Bob signs in, and his tab tells nothing, so that Ann's page stays as it is. */
async function bobSignsInQuietly(): Promise<void> {
  await bobsPage.addInitScript(() => { BroadcastChannel.prototype.postMessage = () => undefined; });
  await bobSignsIn();
  expect(await player(annsPage, ann).count()).toBe(1);
}

describe("Ann's page has not heard of it,", () => {
  beforeEach(async () => {
    await annSignsIn();
    await bobSignsInQuietly();
  });

  it("and shows Bob when it asks next, 5 minutes after the last answer", async () => {
    const before = await sessions();
    await fiveMinutes(annsPage);
    await player(annsPage, bob).waitFor();
    expect(annsPage.url()).toBe(HOME);
    expect(await sessions()).toEqual(before);
  });

  it("and comes back after hours in which it stood still: it shows nothing of Ann before the answer, and then Bob", async () => {
    const turn = (state: string) => annsPage.evaluate((state) => {
      Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, state);
    await turn("hidden");
    await annsPage.clock.setSystemTime(Date.now() + 8 * 60 * 60 * 1000); // no timer of the page runs, as when the browser froze it
    const [ready, over] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
    front.holds = (what) => {
      if (what !== "POST /news") return undefined;
      ready.resolve();
      return over.promise;
    };
    expect(await player(annsPage, ann).isVisible()).toBe(true);
    await turn("visible");
    expect(await player(annsPage, ann).isVisible()).toBe(false);
    await ready.promise;
    expect(await annsPage.getByRole("navigation").isVisible()).toBe(false);
    over.resolve();
    await player(annsPage, bob).waitFor();
    expect(await player(annsPage, ann).count()).toBe(0);
  });

  it.each(["Sign out", "Sign out everywhere"])("and %s on it ends nobody's session, and leads to Bob's profile, where it signs Bob out", async (name) => {
    const [before, cookies] = [await sessions(), await context.cookies(HOME)];
    const press = () => annsPage.getByRole("button", { name, exact: true }).click();
    await player(annsPage, ann).click();
    await press();
    await player(annsPage, bob).waitFor();
    await annsPage.getByRole("heading", { level: 1, name: "Profile" }).waitFor();
    expect(annsPage.url()).toBe(`${HOME}#/profile`);
    expect(await sessions()).toEqual(before);
    expect(await context.cookies(HOME)).toEqual(cookies);

    await press();
    await annsPage.waitForURL(`${HOME}sign-in`);
    expect(await sessions()).toHaveLength(1); // Ann's own, which this browser has no cookie of any more
  });
});

describe("an answer to Ann that arrives only after Bob has signed in", () => {
  /** Holds back the next answer to this request, once the server has given it. */
  function hold(request: string) {
    const [ready, over] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
    front.holds = (what) => {
      if (what !== request) return undefined;
      front.holds = () => undefined; // only this one
      ready.resolve();
      return over.promise;
    };
    return { ready: ready.promise, letGo: () => over.resolve() };
  }
  /** Bob signs in after somebody has cleared the cookies. His tab tells nothing, so no page of Ann's gives up what it asked. */
  async function bobBegins(): Promise<void> {
    await bobsPage.addInitScript(() => { BroadcastChannel.prototype.postMessage = () => undefined; });
    await context.clearCookies();
    server.discord.player = newPlayer();
    bob = server.discord.player.global_name;
    await bobsPage.goto(HOME);
    await bobsPage.getByRole("button", { name: "Sign in with Discord" }).click();
    await bobsPage.getByRole("link", { name: "Authorize" }).waitFor();
  }
  async function bobEnds(): Promise<void> {
    await bobsPage.getByRole("link", { name: "Authorize" }).click();
    await player(bobsPage, bob).waitFor();
  }
  /** Sends it from a page that follows no news, and so gives nothing up. Gives what is settled once the browser has the answer. */
  async function send(path: string, form: Record<string, string> = {}): Promise<{ answered: Promise<number> }> {
    await annsPage.goto(`${HOME}privacy`);
    return { answered: annsPage.evaluate(async ([path, form]) => (await fetch(path, { method: "POST", body: new URLSearchParams(form) })).status, [path, form] as const) };
  }
  /** Ann's page presses this button of the profile. Once the answer is there, the browser leads her page on to Bob's. */
  async function press(name: string): Promise<{ answered: Promise<unknown> }> {
    await annsPage.goto(`${HOME}#/profile`);
    return { answered: annsPage.getByRole("button", { name, exact: true }).click() }; // which is over only when the browser has gone on
  }

  const ways: [string, string, () => Promise<{ answered: Promise<unknown> }>][] = [
    ["to a question for news, which renews her sign-in", "POST /news", async () => { await expire(context); return send("/news"); }],
    ["to the opening of a page, which renews her sign-in", "GET /?ann", async () => { await expire(context); return { answered: annsPage.goto(`${HOME}?ann`) }; }], // at the same address as his, Chromium would let his page wait for hers
    ["to Sign out", "POST /sign-out", () => press("Sign out")],
    ["to Sign out everywhere", "POST /sign-out/everywhere", () => press("Sign out everywhere")],
    ["to the deletion of her account", "POST /delete-account", async () => send("/delete-account", { account: (await visitorOf(context)).session!.user.id })],
  ];
  it.each(ways)("%s, leaves him signed in", async (_, request, ask) => {
    await annSignsIn();
    const held = hold(request);
    const { answered } = await ask();
    await held.ready;
    await bobBegins();
    await bobEnds();
    const his = await ourCookies(context);
    held.letGo();
    const status = await answered;
    if (typeof status === "number") expect(status).toBe(204); // it was renewed, or deleted
    else await player(annsPage, bob).waitFor(); // her page has gone on, and found him

    await bobsPage.reload();
    await player(bobsPage, bob).waitFor();
    expect(await ourCookies(context)).toEqual(his); // and nothing of hers is left
    const { session } = await visitorOf(context);
    await expire(context);
    await bobsPage.reload();
    await player(bobsPage, bob).waitFor();
    expect((await visitorOf(context)).session!.refresh_token).not.toBe(session!.refresh_token);
    expect(await namesOfCookies(context)).toEqual(his.map(({ name }) => name).sort());
  });

  it("and out again: nobody is signed in then", async () => {
    await annSignsIn();
    await expire(context);
    const held = hold("POST /news");
    const { answered } = await send("/news");
    await held.ready;
    await bobBegins();
    await bobEnds();
    await bobsPage.goto(`${HOME}#/profile`);
    await bobsPage.getByRole("button", { name: "Sign out", exact: true }).click();
    await bobsPage.waitForURL(`${HOME}sign-in`);
    held.letGo();
    expect(await answered).toBe(204);
    await bobsPage.goto(HOME);
    await bobsPage.waitForURL(`${HOME}sign-in`);
    expect(await namesOfCookies(context)).toEqual(ONLY_NOW);
  });

  it("at Discord, but has not come back yet, does not break his sign-in off", async () => {
    await annSignsIn();
    const held = hold("POST /sign-out");
    const { answered } = await press("Sign out");
    await held.ready;
    await bobBegins();
    held.letGo();
    await answered;
    await annsPage.waitForURL(`${HOME}sign-in`);
    await bobEnds();
  });
});
