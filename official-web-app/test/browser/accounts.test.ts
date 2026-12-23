// Two accounts in one browser. Ann's page is open, somebody clears the browser's cookies, and Bob signs in in another tab: the browser now sends
// Bob's cookie with everything that Ann's page asks, while her own session goes on.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const SESSION = "__Host-leafpeek.session_token";

let database: Database;
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
  front = new Front(Number(new URL(server.address).port), server.discord);
  browser = await startChromium(NAMES, await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});

let ann: string;
let bob: string;
let annsPage: Page;
let bobsPage: Page;

const player = (page: Page, name: string) => page.getByRole("navigation").getByRole("link", { name, exact: true });
const sessions = () => database.ask("select s.* from sign_in_sessions s join accounts a on a.id = s.account_id where a.name = any($1) order by s.id", [[ann, bob]]);
const cookie = async () => (await context.cookies(HOME)).find(({ name }) => name === SESSION);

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

it("a renewal of Ann's session whose answer comes only after Bob has signed in leaves his cookie as it is", async () => {
  await annSignsIn();
  const [{ id }] = await sessions();
  await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where id = $1", [id]); // due
  const [ready, over] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
  front.holds = (what) => {
    if (what !== "POST /session/renew") return undefined;
    front.holds = () => undefined; // only this one
    ready.resolve();
    return over.promise;
  };
  // Asked for by itself, so that nothing gives it up. The browser takes a cookie from an answer before any script sees it.
  const { promise: late, resolve } = Promise.withResolvers<number>();
  await annsPage.exposeFunction("came", resolve);
  await annsPage.evaluate(() => { void fetch("/session/renew", { method: "POST" }).then(({ status }) => (window as unknown as { came: (status: number) => void }).came(status)); });
  await ready.promise; // the server has renewed Ann's session and answered
  const annsCookie = await cookie();
  await bobSignsInQuietly(); // else Ann's page would leave, and no answer reach it
  const bobsCookie = await cookie();
  expect(bobsCookie?.value).not.toBe(annsCookie?.value);
  over.resolve();
  expect(await late).toBe(204);
  expect(await cookie()).toEqual(bobsCookie);
  await bobsPage.reload();
  await player(bobsPage, bob).waitFor();
});
