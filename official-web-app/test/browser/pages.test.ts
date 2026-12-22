// The pages in a real browser, at an https address, with both programs as in production (the spec's criterion 3).
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { startSession, type Session } from "../session.ts";
import { Visitor } from "../visitor.ts";
import { connected, startChromium } from "./chromium.ts";
import { Front, NAMES, NEIGHBOUR } from "./front.ts";

const HOME = "https://play.example/";
const SIGN_IN = "https://play.example/sign-in";
const SOCKET = "wss://play.example/ws";
const SESSION = "__Host-leafpeek.session_token";

let database: Database;
let server: Server;
let session: Session;
let front: Front;
let browser: Browser;
let context: BrowserContext;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
  session = await startSession(database.address);
  front = new Front({ next: Number(new URL(server.address).port), session: session.port }, server.discord);
  browser = await startChromium(NAMES, await front.open());
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await session?.program.stop();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  front.neighbour = { html: "", cookies: [] };
  context = await browser.newContext({ ignoreHTTPSErrors: true });
  context.setDefaultTimeout(10_000);
});
afterEach(() => context.close());

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true }).click();
const says = (page: Page, sentence: string) => page.getByText(sentence, { exact: true }).waitFor();
const nameOf = (page: Page, name = server.discord.player.global_name) => page.getByRole("navigation").getByRole("link", { name, exact: true });
const isSignedIn = (page: Page) => nameOf(page).waitFor();
const heading = (page: Page, name: string) => page.getByRole("heading", { level: 1, name, exact: true }).waitFor();

/** Goes to the profile with the player's name, and presses one of its buttons. */
async function leave(page: Page, name: "Sign out" | "Sign out everywhere"): Promise<void> {
  await nameOf(page).click();
  await heading(page, "Profile");
  await button(page, name);
}

/** Signs in with the button, and allows it at the made-up Discord. */
async function signIn(page: Page): Promise<void> {
  await page.goto(HOME);
  expect(page.url()).toBe(SIGN_IN);
  await button(page, "Sign in with Discord");
  await page.waitForURL("https://discord.com/api/oauth2/authorize?**");
  await connected(page, SOCKET, () => page.getByRole("link", { name: "Authorize" }).click());
  await isSignedIn(page);
}

const ourCookies = async () => {
  const cookies = (await context.cookies(HOME)).filter(({ name }) => name.includes("leafpeek"));
  for (const { value } of cookies) Visitor.secrets.add(value).add(decodeURIComponent(value).split(".")[0]!);
  return cookies;
};

it("a player signs in, sees the name in a second tab too, and signing out in the first takes the second along", async () => {
  const [first, second] = [await context.newPage(), await context.newPage()];
  await signIn(first);
  expect(first.url()).toBe(HOME);
  expect(await ourCookies()).toEqual([expect.objectContaining({ name: SESSION, domain: "play.example", path: "/", httpOnly: true, secure: true, sameSite: "Lax" })]);
  expect(await first.evaluate(() => document.cookie)).toBe("");
  await connected(second, SOCKET, () => second.goto(HOME));
  await isSignedIn(second);

  await nameOf(first).click();
  await heading(first, "Profile");
  const began = performance.now();
  const taken = second.waitForURL(SIGN_IN).then(() => performance.now() - began);
  await button(first, "Sign out");
  await first.waitForURL(SIGN_IN);
  expect(await taken).toBeLessThan(5000);
  expect(await ourCookies()).toEqual([]);
});

it("after a sign-out the browser's Back button does not bring the name back", async () => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await leave(page, "Sign out");
  await page.waitForURL(SIGN_IN);
  await page.goBack();
  await page.waitForURL(SIGN_IN);
  expect(await page.getByText("Signed in as").count()).toBe(0);
});

it("signing out everywhere takes along the page of another browser", async () => {
  const other = await browser.newContext({ ignoreHTTPSErrors: true });
  try {
    const [here, there] = [await context.newPage(), await other.newPage()];
    await signIn(here);
    await ourCookies();
    await there.goto(SIGN_IN);
    await button(there, "Sign in with Discord");
    await there.getByRole("link", { name: "Authorize" }).click();
    await isSignedIn(there);
    await leave(there, "Sign out everywhere");
    await here.waitForURL(SIGN_IN, { timeout: 5000 });
  } finally {
    await other.close();
  }
});

it("a player who presses Cancel at Discord is told so", async () => {
  const page = await context.newPage();
  await page.goto(SIGN_IN);
  await button(page, "Sign in with Discord");
  await page.getByRole("link", { name: "Cancel" }).click();
  await says(page, "You did not finish at Discord, so you are not signed in.");
  expect(page.url()).toBe(`${SIGN_IN}?problem=cancelled`);
});

it("opening the page renews a session that is due", async () => {
  const page = await context.newPage();
  await signIn(page);
  const [before] = await ourCookies();
  await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days' where token = $1", [decodeURIComponent(before!.value).split(".")[0]]);
  const renewed = page.waitForResponse("**/session/renew");
  await page.reload();
  expect((await (await renewed).allHeaders())["set-cookie"]).toMatch(/^__Host-leafpeek\.session_token=.*Max-Age=604800;/);
});

it("a page connects again when the session program is back, and leaves when its session ended in between", async () => {
  const [stays, leaves] = [await context.newPage(), await (await browser.newContext({ ignoreHTTPSErrors: true })).newPage()];
  try {
    await signIn(stays);
    await ourCookies();
    const name = server.discord.player.global_name;
    server.discord.player = newPlayer();
    await leaves.goto(SIGN_IN);
    await button(leaves, "Sign in with Discord");
    await leaves.getByRole("link", { name: "Authorize" }).click();
    await isSignedIn(leaves);

    await session.program.stop();
    await database.ask("delete from sign_in_sessions where account_id = (select id from accounts where name = $1)", [server.discord.player.global_name]);
    await connected(stays, SOCKET, async () => {
      session = await startSession(database.address);
      front.ports.session = session.port;
    });
    await leaves.waitForURL(SIGN_IN);
    expect(stays.url()).toBe(HOME);
    await nameOf(stays, name).waitFor();
  } finally {
    await leaves.context().close();
  }
});

it("a neighbouring host can neither sign a player in to its own account nor use a player's session", async () => {
  const attacker = server.visitor();
  await attacker.signIn(server.discord);
  const page = await context.newPage();

  // Its own session, planted for the server's address too, under names that a browser lets it set.
  front.neighbour.cookies = ["\xA0__Host-", "__Host-", "__HOST-"]
    .map((start) => `${start}leafpeek.session_token=${attacker.cookies.get(SESSION)}; Domain=play.example; Path=/; Secure`);
  await page.goto(`https://${NEIGHBOUR}/`);
  expect((await context.cookies(HOME)).length).toBeGreaterThan(0); // the browser took some
  await page.goto(HOME);
  expect(page.url()).toBe(SIGN_IN);

  front.neighbour.cookies = [];
  server.discord.player = newPlayer();
  await signIn(page);
  await ourCookies();
  // The browser sends the player's cookie along, since a neighbour counts as the same site. Only the origin is another.
  front.neighbour.html = '<form method="post" action="https://play.example/sign-out/everywhere"><button>Win a prize</button></form>';
  const other = await context.newPage();
  await other.goto(`https://${NEIGHBOUR}/`);
  expect(await other.evaluate(() => new Promise((resolve) => {
    const socket = new WebSocket("wss://play.example/ws");
    socket.onopen = () => resolve("open");
    socket.onclose = () => resolve("refused");
  }))).toBe("refused");
  const [answer] = await Promise.all([other.waitForResponse("**/sign-out/everywhere"), button(other, "Win a prize")]);
  expect(answer.status()).toBe(403);
  expect((await answer.request().allHeaders()).cookie).toContain(SESSION);
  await page.reload();
  await isSignedIn(page);
});

/** The library's pages and ours: each address, and its heading. */
const PAGES = [["/", "Overview"], ["/settings", "Settings"], ["/settings/core", "Settings"], ["/plugins/no%20such%20plugin", "Plugins"], ["/profile", "Profile"]] as const;

it("a player goes from page to page by click, reload and Back, and stays connected on the way", async () => {
  const page = await context.newPage();
  const wrong: string[] = [];
  page.on("console", (message) => { if (["error", "warning"].includes(message.type())) wrong.push(message.text()); }).on("pageerror", (error) => wrong.push(String(error)));
  await signIn(page);
  await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
  const isAt = async (path: string, name: string) => {
    await heading(page, name);
    expect(new URL(page.url()).pathname).toBe(path);
    await isSignedIn(page);
  };
  await page.getByRole("navigation").getByText("No game is shared", { exact: true }).waitFor();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await isAt("/settings", "Settings");
  expect(await page.locator('[aria-current="page"]').allTextContents()).toEqual(["Settings"]);
  await nameOf(page).click();
  await isAt("/profile", "Profile");
  expect(await page.locator('[aria-current="page"]').allTextContents()).toEqual([server.discord.player.global_name]);
  await says(page, "Discord");
  await page.goBack();
  await isAt("/settings", "Settings");
  await page.goBack();
  await isAt("/", "Overview");
  await page.goForward();
  await isAt("/settings", "Settings");
  expect(await page.evaluate(() => document.documentElement.dataset.same)).toBe("yes");
  for (const [path, name] of PAGES) {
    await page.goto(`https://play.example${path}`);
    await isAt(path, name);
    await page.reload();
    await isAt(path, name);
  }
  expect(wrong).toEqual([]);
});

it.each(PAGES)("%s goes to the sign-in page when its session ends", async (path) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await connected(page, SOCKET, () => page.goto(`https://play.example${path}`));
  await database.ask("delete from sign_in_sessions where account_id = (select id from accounts where name = $1)", [server.discord.player.global_name]);
  await page.waitForURL(SIGN_IN, { timeout: 5000 });
});

it("every page can be used with the keyboard alone", async () => {
  const page = await context.newPage();
  /** Presses Tab until this has the focus, which must then be seen. */
  const tabTo = async (name: string) => {
    for (let press = 0; press < 12; press += 1) {
      await page.keyboard.press("Tab");
      const [text, outline] = await page.evaluate(() => [document.activeElement!.textContent, getComputedStyle(document.activeElement!).outlineStyle]);
      if (text === name) return expect(outline).toBe("solid");
    }
    throw new Error(`Tab does not lead to ${name}`);
  };
  await page.goto(SIGN_IN);
  await tabTo("Sign in with Discord");
  await page.keyboard.press("Enter");
  await page.getByRole("link", { name: "Authorize" }).click();
  await isSignedIn(page);
  await ourCookies();
  await tabTo("Settings");
  await page.keyboard.press("Enter");
  await heading(page, "Settings");
  await tabTo(server.discord.player.global_name);
  await page.keyboard.press("Enter");
  await heading(page, "Profile");
  await tabTo("Sign out");
  await page.keyboard.press("Enter");
  await page.waitForURL(SIGN_IN);
});

it("no page scrolls sideways in a narrow window, also with the longest name", async () => {
  server.discord.player = { ...newPlayer(), global_name: "W".repeat(32) };
  const page = await context.newPage();
  const fits = async (width: number) => {
    await page.setViewportSize({ width, height: 700 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${page.url()} at ${width}`).toBe(0);
  };
  for (const problem of ["", "?problem=setup"]) {
    await page.goto(SIGN_IN + problem);
    await fits(360);
  }
  await signIn(page);
  await ourCookies();
  for (const [path] of PAGES) {
    await page.goto(`https://play.example${path}`);
    await fits(700);
  }
  await page.goto("https://play.example/nowhere");
  await fits(360);
});

it("the browser reaches no address but the test's own", async () => {
  const page = await context.newPage();
  for (const address of ["https://example.com/", "https://discord.com:444/", "http://192.0.2.1/"]) {
    await expect(page.goto(address), address).rejects.toThrow(/ERR_NAME_NOT_RESOLVED/);
  }
});

it("the output of both programs holds nothing of a player and no secret", () => {
  expect(server.discord.secrets.size).toBeGreaterThan(10);
  expect(server.leaks()).toEqual([]);
  expect(server.leaks(session.program.output)).toEqual([]);
});
