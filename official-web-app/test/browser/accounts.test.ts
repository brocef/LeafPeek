// Two accounts in one browser. Ann's page is open and connected, somebody clears the browser's cookies, and Bob signs in in another tab: the
// browser now sends Bob's cookie with everything that Ann's page asks, while her own session goes on.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { startSession, type Session } from "../session.ts";
import { Silent } from "../silent.ts";
import { connected, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const SOCKET = "wss://play.example/ws";

let database: Database;
let silent: Silent; // before the session program alone
let server: Server;
let session: Session;
let front: Front;
let browser: Browser;
let context: BrowserContext;

beforeAll(async () => {
  database = await serverDatabase();
  silent = await Silent.before(database.address);
  server = await Server.start(database.address);
  session = await startSession(silent.address);
  front = new Front({ next: Number(new URL(server.address).port), session: session.port }, server.discord);
  browser = await startChromium(NAMES, await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await session?.program.stop();
  await server?.[Symbol.asyncDispose]();
  await silent?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});

let ann: string;
let bob: string;
let annsPage: Page;
let bobsPage: Page;

const player = (page: Page, name: string) => page.getByRole("navigation").getByRole("link", { name, exact: true });
const sessions = () => database.ask("select s.* from sign_in_sessions s join accounts a on a.id = s.account_id where a.name = any($1) order by s.id", [[ann, bob]]);

async function signIn(page: Page): Promise<void> {
  await page.goto(HOME);
  await page.getByRole("button", { name: "Sign in with Discord" }).click();
  await connected(page, SOCKET, () => page.getByRole("link", { name: "Authorize" }).click());
}

beforeEach(async () => {
  context = await browser.newContext();
  context.setDefaultTimeout(10_000);
  [annsPage, bobsPage] = [await context.newPage(), await context.newPage()];
  await annsPage.clock.install(); // so that a test can let a day pass there
  const first = newPlayer();
  server.discord.player = first;
  ann = first.global_name;
  await signIn(annsPage);
  await player(annsPage, ann).waitFor();
  await annsPage.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
});
afterEach(() => context.close());

async function bobSignsIn(): Promise<void> {
  await context.clearCookies();
  server.discord.player = newPlayer();
  bob = server.discord.player.global_name;
  await signIn(bobsPage);
  await player(bobsPage, bob).waitFor();
  expect(await player(annsPage, ann).count()).toBe(1);
  expect(await sessions()).toHaveLength(2);
}

it.each<[string, () => Promise<unknown>]>([
  ["after a day, still connected", () => annsPage.clock.fastForward("24:00:00")],
  ["when it connects again", async () => {
    await session.program.stop();
    session = await startSession(silent.address);
    front.ports.session = session.port;
  }],
])("Ann's page shows Bob at its next renewal: %s", async (_, renews) => {
  await bobSignsIn();
  const before = await sessions();
  await renews();
  await player(annsPage, bob).waitFor();
  expect(annsPage.url()).toBe(HOME);
  expect(await player(annsPage, ann).count()).toBe(0);
  expect(await sessions()).toEqual(before);
});

it.each(["Sign out", "Sign out everywhere"])("%s on Ann's page ends nobody's session, and leads to Bob's profile, where it signs Bob out", async (name) => {
  await bobSignsIn();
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

it("when Ann signs out and in again in another tab, her connected page ends up on her own page again", async () => {
  await bobsPage.goto(`${HOME}#/profile`); // the other tab; it is Ann's in this test
  await player(bobsPage, ann).waitFor();
  bob = "";
  const [before] = await sessions();
  // The session program looks every 2 seconds which sessions are good. It hears of the old one's end only when Ann is signed in again.
  await silent.nextAnswer();
  silent.silence();
  try {
    await bobsPage.getByRole("button", { name: "Sign out", exact: true }).click();
    await bobsPage.getByRole("button", { name: "Sign in with Discord" }).click();
    await bobsPage.getByRole("link", { name: "Authorize" }).click();
    await player(bobsPage, ann).waitFor();
    expect(await annsPage.evaluate(() => document.documentElement.dataset.same)).toBe("yes");
  } finally {
    silent.speak();
  }
  await connected(annsPage, SOCKET, () => annsPage.waitForFunction(() => document.documentElement.dataset.same === undefined));
  await player(annsPage, ann).waitFor();
  expect(annsPage.url()).toBe(HOME);
  const now = await sessions();
  expect(now).toHaveLength(1);
  expect(now[0].id).not.toBe(before.id);
});
