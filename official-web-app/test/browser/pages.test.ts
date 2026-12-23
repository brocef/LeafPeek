// The pages in a real browser, at an https address, with Next.js as in production (the spec's criterion 3).
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { Visitor } from "../visitor.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES, NEIGHBOUR } from "./front.ts";

const HOME = "https://play.example/";
const SIGN_IN = "https://play.example/sign-in";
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
beforeEach(async () => {
  server.discord.player = newPlayer();
  front.neighbour = { html: "", cookies: [] };
  context = await browser.newContext();
  context.setDefaultTimeout(10_000); // much less than the 5 minutes after which a page asks by itself
  await context.clock.install(); // so that a test can let them pass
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
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await isSignedIn(page);
}

const ourCookies = async () => {
  const cookies = (await context.cookies(HOME)).filter(({ name }) => name.includes("leafpeek"));
  for (const { value } of cookies) Visitor.secrets.add(value).add(decodeURIComponent(value).split(".")[0]!);
  return cookies;
};

it("a player signs in, sees the name in a second tab too, and signing out in the first takes the second along at once, and signing in again too", async () => {
  const [first, second] = [await context.newPage(), await context.newPage()];
  await signIn(first);
  expect(first.url()).toBe(HOME);
  expect(await ourCookies()).toEqual([expect.objectContaining({ name: SESSION, domain: "play.example", path: "/", httpOnly: true, secure: true, sameSite: "Lax" })]);
  expect(await first.evaluate(() => document.cookie)).toBe("");
  await hearsNews(second, () => second.goto(HOME));
  await isSignedIn(second);

  await nameOf(first).click();
  await heading(first, "Profile");
  await Promise.all([first, second].map((page) => page.waitForURL(SIGN_IN)).concat(button(first, "Sign out")));
  expect(await ourCookies()).toEqual([]);
  await Promise.all([isSignedIn(second), signIn(first)]);
});

it("after a sign-out the browser's Back button does not bring the name back", async () => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await leave(page, "Sign out");
  await page.waitForURL(SIGN_IN);
  await page.goBack();
  await page.waitForURL(`${SIGN_IN}#/profile`); // a browser keeps what stands behind # when it is sent on
  expect(await page.getByText("Signed in as").count()).toBe(0);
});

it("signing out everywhere takes along the page of another browser, when that asks next", async () => {
  const other = await browser.newContext();
  try {
    const [here, there] = [await context.newPage(), await other.newPage()];
    await signIn(here);
    await ourCookies();
    await there.goto(SIGN_IN);
    await button(there, "Sign in with Discord");
    await there.getByRole("link", { name: "Authorize" }).click();
    await isSignedIn(there);
    await leave(there, "Sign out everywhere");
    await there.waitForURL(SIGN_IN);
    expect(here.url()).toBe(HOME);
    await fiveMinutes(here);
    await here.waitForURL(SIGN_IN);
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
  const answer = await hearsNews(page, () => page.reload());
  expect(answer.url()).toBe(`${HOME}session/renew`);
  expect(await answer.allHeaders()).not.toHaveProperty("set-cookie");
  const [{ left }] = await database.ask("select extract(epoch from expires_at - now())::float8 / 86400 as left from sign_in_sessions where token = $1", [decodeURIComponent(before!.value).split(".")[0]]);
  expect(left).toBeCloseTo(7, 2);
  expect(await ourCookies()).toEqual([before]);
});

it.each([["the proxy cannot reach the server", 502], ["the server cannot reach its database", 503]])("while %s an open page stays, and when all is well again it leaves if its session ended meanwhile", async (_, status) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  const { port } = front;
  if (status === 502) front.port = 9; // nobody listens there
  else await database.ask("alter table accounts rename to away");
  const answers = (wanted: number) => page.waitForResponse((answer) => answer.url() === `${HOME}news` && answer.status() === wanted);
  try {
    await Promise.all([answers(status), fiveMinutes(page)]);
    await answers(status); // it asks again by itself
    await isSignedIn(page);
    expect(page.url()).toBe(HOME);
  } finally {
    front.port = port;
    if (status === 503) await database.ask("alter table away rename to accounts");
  }
  await Promise.all([answers(204), page.clock.fastForward("01:00")]);
  await isSignedIn(page);
  await database.ask("delete from sign_in_sessions where account_id = (select id from accounts where name = $1)", [server.discord.player.global_name]);
  await fiveMinutes(page);
  await page.waitForURL(SIGN_IN);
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
  const [news, read] = await Promise.all([other.waitForResponse("https://play.example/news"),
    other.evaluate(() => fetch("https://play.example/news", { method: "POST", mode: "no-cors" }).then(({ status, headers }) => [status, ...headers]))]);
  expect([news.status(), "leafpeek-news" in news.headers(), read]).toEqual([403, false, [0]]); // and its page is not even told that it was refused
  const [answer] = await Promise.all([other.waitForResponse("**/sign-out/everywhere"), button(other, "Win a prize")]);
  expect(answer.status()).toBe(403);
  expect((await answer.request().allHeaders()).cookie).toContain(SESSION);
  await page.reload();
  await isSignedIn(page);
});

/** The library's pages and ours: what stands behind the address's /, and the heading. */
const PAGES = [["#/", "Overview"], ["#/settings", "Settings"], ["#/settings/core", "Settings"], ["#/plugin/no%20such%20plugin", "Plugins"], ["#/profile", "Profile"]] as const;

/** Goes to a page as a link to it does, also where there is no link while no game is shared. */
const goTo = (page: Page, hash: string) => page.evaluate((to) => { location.hash = to; }, hash);

it("a player goes from page to page by click, reload and Back, and stays signed in on the way", async () => {
  const page = await context.newPage();
  const wrong: string[] = [];
  page.on("console", (message) => { if (["error", "warning"].includes(message.type())) wrong.push(message.text()); }).on("pageerror", (error) => wrong.push(String(error)));
  await signIn(page);
  await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
  const isAt = async (hash: string, name: string, tab = page) => {
    await expect.poll(() => tab.url()).toBe(HOME + hash);
    await heading(tab, name);
    await isSignedIn(tab);
  };
  await page.getByRole("navigation").getByText("No game is shared", { exact: true }).waitFor();
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await isAt("#/settings", "Settings");
  expect(await page.locator('[aria-current="page"]').allTextContents()).toEqual(["Settings"]);
  await nameOf(page).click();
  await isAt("#/profile", "Profile");
  expect(await page.locator('[aria-current="page"]').allTextContents()).toEqual([server.discord.player.global_name]);
  await says(page, "Discord");
  await page.goBack();
  await isAt("#/settings", "Settings");
  await page.goBack();
  await isAt("", "Overview");
  await page.goForward();
  await isAt("#/settings", "Settings");
  expect(await page.evaluate(() => document.documentElement.dataset.same)).toBe("yes");
  for (const [hash, name] of PAGES) {
    const tab = await context.newPage(); // a new tab with the same address
    await tab.goto(HOME + hash);
    await isAt(hash, name, tab);
    await tab.reload();
    await isAt(hash, name, tab);
    await tab.close();
  }
  expect(wrong).toEqual([]);
});

it("the server's answer holds the side bar and no page, so that the page behind # is the first that is seen", async () => {
  const visitor = server.visitor();
  await visitor.signIn(server.discord);
  const { html, text } = await visitor.go("/");
  expect(text).toContain("Signed in as");
  expect(html.includes("<h1")).toBe(false);
});

it.each(["MARKER", "database", "still_signed_in&problem=MARKER"])("an address that asks for %s gets no sentence", async (problem) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await page.goto(`${HOME}?problem=${problem}#/profile`);
  await expect.poll(() => page.url()).toBe(`${HOME}#/profile`);
  await heading(page, "Profile");
  expect(await page.getByRole("main").getByRole("alert").count()).toBe(0);
});

it.each(["Sign out", "Sign out everywhere"] as const)("%s that fails says so once: not after a reload, and not after another page", async (name) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  const sentence = page.getByText("You are still signed in, because the server cannot reach its database. Try again in a minute.", { exact: true });
  await database.ask(`create function refuse() returns trigger language plpgsql as $$ begin raise 'no'; end $$;
    create trigger refuse before delete on sign_in_sessions for each row execute function refuse()`);
  const fail = async () => {
    await leave(page, name);
    await sentence.waitFor();
    await expect.poll(() => page.url()).toBe(`${HOME}#/profile`);
  };
  try {
    await fail();
    await page.reload();
    await heading(page, "Profile");
    expect(await sentence.count()).toBe(0);
    await fail();
    await page.getByRole("link", { name: "Settings", exact: true }).click();
    await heading(page, "Settings");
    await page.goBack();
    await heading(page, "Profile");
    expect(await sentence.count()).toBe(0);
  } finally {
    await database.ask("drop function refuse() cascade");
  }
});

it("signing out everywhere on a page whose cookie is gone says that other devices may still be signed in", async () => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await context.clearCookies();
  await leave(page, "Sign out everywhere");
  await says(page, "You were already signed out in this browser. Your other devices may still be signed in: sign in again to sign out everywhere.");
  await page.getByRole("button", { name: "Sign in with Discord" }).waitFor();
});

it.each([
  ["", "The server cannot reach its database. Try again in a minute."],
  ["?problem=still_signed_in", "You are still signed in, because the server cannot reach its database. Try again in a minute."],
])("a page that is loaded at /%s while the database is away says so, and Try again leads to the page that was asked for", async (query, sentence) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await goTo(page, "#/settings");
  const again = page.getByRole("link", { name: "Try again" });
  await database.ask("alter table sign_in_sessions rename to away");
  try {
    await page.evaluate((query) => history.replaceState(null, "", `/${query}#/settings`), query);
    await page.reload();
    await says(page, sentence);
    await Promise.all([page.waitForEvent("load"), again.click()]);
    await says(page, "The server cannot reach its database. Try again in a minute."); // what the ? named was said once
    expect(page.url()).toBe(`${HOME}#/settings`);
  } finally {
    await database.ask("alter table away rename to sign_in_sessions");
  }
  await again.click();
  await heading(page, "Settings");
  expect(page.url()).toBe(`${HOME}#/settings`);
});

it.each(PAGES)("%s goes to the sign-in page when its session has ended", async (hash) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await goTo(page, hash);
  await database.ask("delete from sign_in_sessions where account_id = (select id from accounts where name = $1)", [server.discord.player.global_name]);
  await fiveMinutes(page);
  await page.waitForURL(SIGN_IN);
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
  await says(page, "This ends every sign-in of this account that is open now.");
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
  for (const [hash, name] of PAGES) {
    await goTo(page, hash);
    await heading(page, name);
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

it("the output holds nothing of a player and no secret", () => {
  expect(server.discord.secrets.size).toBeGreaterThan(10);
  expect(server.leaks()).toEqual([]);
});
