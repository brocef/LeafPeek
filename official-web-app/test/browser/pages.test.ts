// The pages in a real browser, at an https address, with Next.js as in production (the spec's criterion 3).
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, afterEach, beforeAll, beforeEach, expect, it } from "vitest";
import { BODIES } from "../../scripts/site/firewall.ts";
import { Between } from "../between.ts";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { holdsFor } from "../firewall.ts";
import { makeVersion } from "../reader.ts";
import { Server } from "../server.ts";
import { ONLY_NOW, Visitor } from "../visitor.ts";
import { expire, fiveMinutes, hearsNews, ourCookies as cookiesOf, startChromium, visitorOf } from "./chromium.ts";
import { Front, NAMES, NEIGHBOUR } from "./front.ts";

const HOME = "https://play.example/";
const SIGN_IN = "https://play.example/sign-in";
const AWAY = "The sign-in is not answering. Try again in a minute.";
const STILL = "You are still signed in, because the sign-in is not answering. Try again in a minute.";
const between = new Between();
/** Supabase answers 503 to each question whose path begins so. */
const away = (path = "/") => { between.instead = (asked) => (asked.startsWith(path) ? { status: 503, body: "{}" } : undefined); };

let database: Database;
let program: Database; // the sign-in program's
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;

beforeAll(async () => {
  await between.open();
  [database, program] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address, { SUPABASE_URL: between.address });
  front = new Front(Number(new URL(server.address).port), server.discord);
  browser = await startChromium(NAMES, await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await program?.[Symbol.asyncDispose]();
  await between.close();
});
beforeEach(async () => {
  between.instead = () => undefined;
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
  const cookies = await cookiesOf(context);
  const { session } = await visitorOf(context);
  for (const secret of [...cookies.map(({ value }) => value), session?.access_token, session?.refresh_token, session?.user.id]) if (secret) Visitor.secrets.add(secret);
  return cookies;
};

/** No script and no neighbouring host reaches any of our cookies. */
async function expectClosed(): Promise<void> {
  const cookies = await ourCookies();
  expect(cookies.length).toBeGreaterThan(0);
  for (const cookie of cookies) expect(cookie).toMatchObject({ name: expect.stringMatching(/^__Host-leafpeek/), domain: "play.example", path: "/", httpOnly: true, secure: true, sameSite: "Lax" });
}

/** Ends the player's sign-ins at Supabase, with no word to the browser. */
const endSession = () => program.ask("delete from auth.sessions s using auth.identities i where i.user_id = s.user_id and i.provider_id = $1", [server.discord.player.id]);

it("a player signs in, sees the name in a second tab too, and signing out in the first takes the second along at once, and signing in again too", async () => {
  const [first, second] = [await context.newPage(), await context.newPage()];
  await signIn(first);
  expect(first.url()).toBe(HOME);
  await expectClosed();
  expect(await first.evaluate(() => document.cookie)).toBe("");
  await hearsNews(second, () => second.goto(HOME));
  await isSignedIn(second);

  await nameOf(first).click();
  await heading(first, "Profile");
  await Promise.all([first, second].map((page) => page.waitForURL(SIGN_IN)).concat(button(first, "Sign out")));
  expect((await ourCookies()).map(({ name }) => name)).toEqual(ONLY_NOW);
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
  expect(page.url().split("#")[0]).toBe(`${SIGN_IN}?problem=cancelled`); // behind it stands what the sign-in program said, which no page of ours reads
});

it("opening the page renews a pass that has run out, and the new cookie is as closed as the first", async () => {
  const page = await context.newPage();
  await signIn(page);
  await expire(context);
  const before = (await visitorOf(context)).session!;
  await page.reload();
  await isSignedIn(page);
  expect((await visitorOf(context)).session!.refresh_token).not.toBe(before.refresh_token);
  await expectClosed();
});

it.each([["the proxy cannot reach the server", 502], ["Supabase is away", 503]])("while %s an open page stays, and when all is well again it leaves if its session ended meanwhile", async (_, status) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  const { port } = front;
  if (status === 502) front.port = 9; // nobody listens there
  else away();
  const answers = (wanted: number) => page.waitForResponse((answer) => answer.url() === `${HOME}news` && answer.status() === wanted);
  try {
    await Promise.all([answers(status), fiveMinutes(page)]);
    await answers(status); // it asks again by itself
    await isSignedIn(page);
    expect(page.url()).toBe(HOME);
  } finally {
    front.port = port;
    between.instead = () => undefined;
  }
  await Promise.all([answers(204), page.clock.fastForward("01:00")]);
  await isSignedIn(page);
  await endSession();
  await fiveMinutes(page);
  await page.waitForURL(SIGN_IN);
});

it("a neighbouring host can neither sign a player in to its own account nor use a player's session", async () => {
  const attacker = server.visitor();
  await attacker.signIn(server.discord);
  const page = await context.newPage();

  // Its own session, planted for the server's address too, under names that a browser lets it set.
  front.neighbour.cookies = ["\xA0__Host-", "__Host-", "__HOST-"].flatMap((start) =>
    [...attacker.cookies].map(([name, value]) => `${name.replace("__Host-", start)}=${value}; Domain=play.example; Path=/; Secure`));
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
  expect((await answer.request().allHeaders()).cookie).toMatch(/__Host-leafpeek-in1-[0-9a-f]{32}(\.0)?=/);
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

it("a sign-out everywhere that fails says so once: not after a reload, and not after another page", async () => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  const sentence = page.getByText(STILL, { exact: true });
  away("/logout");
  const fail = async () => {
    await leave(page, "Sign out everywhere");
    await sentence.waitFor();
    await expect.poll(() => page.url()).toBe(`${HOME}#/profile`);
  };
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
  ["", AWAY],
  ["?problem=still_signed_in", STILL],
])("a page that is loaded at /%s while Supabase is away says so, and Try again leads to the page that was asked for", async (query, sentence) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await goTo(page, "#/settings");
  const again = page.getByRole("link", { name: "Try again" });
  away();
  await page.evaluate((query) => history.replaceState(null, "", `/${query}#/settings`), query);
  await page.reload();
  await says(page, sentence);
  await Promise.all([page.waitForEvent("load"), again.click()]);
  await says(page, AWAY); // what the ? named was said once
  expect(page.url()).toBe(`${HOME}#/settings`);
  between.instead = () => undefined;
  await again.click();
  await heading(page, "Settings");
  expect(page.url()).toBe(`${HOME}#/settings`);
});

it.each(PAGES)("%s goes to the sign-in page when its session has ended", async (hash) => {
  const page = await context.newPage();
  await signIn(page);
  await ourCookies();
  await goTo(page, hash);
  await endSession();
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

it("the sign-in page and a page that is not there lead to the Privacy Policy, and that leads back", async () => {
  const page = await context.newPage();
  for (const [path, name] of [["sign-in", "Privacy Policy"], ["nowhere", "Privacy Policy"]] as const) {
    await page.goto(HOME + path);
    await page.getByRole("link", { name, exact: true }).click();
    await heading(page, "Privacy Policy");
  }
  await page.getByRole("link", { name: "Go to LeafPeek", exact: true }).click();
  await page.waitForURL(SIGN_IN);
});

it("LeafPeek's version stands under the logo, where the site has a reader, and moves nothing", async () => {
  const versions = () => page.locator(".lp-version").allInnerTexts();
  /** Where the logo's parts and what follows it are, and how much wider than the window the page is. */
  const places = () => page.evaluate(() => {
    const at = (chosen: string) => { const { left, right, top, bottom } = document.querySelector(chosen)!.getBoundingClientRect(); return { left, right, top, bottom }; };
    return { mark: at(".lp-brand-mark"), source: at(".lp-source"), next: at(".lp-brand + *"), wider: document.documentElement.scrollWidth - document.documentElement.clientWidth };
  });
  const page = await context.newPage();
  await using other = await Server.start(database.address, { SUPABASE_URL: between.address, LEAFPEEK_READER_VERSION: "0.2.0-0123456789ab" });
  const { port } = front;
  const both = async (path: string, there: () => Promise<void>) => {
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 700 });
      front.port = port;
      await page.goto(HOME + path);
      await there();
      expect(await versions()).toEqual([]);
      const without = await places();
      front.port = Number(new URL(other.address).port);
      await page.goto(HOME + path);
      await there();
      expect(await versions()).toEqual(["Version 0.2.0"]);
      expect(await places()).toEqual(without);
      const line = (await page.locator(".lp-version").boundingBox())!;
      expect(line.y + line.height).toBeLessThanOrEqual(without.next.top);
      expect(line.x + line.width).toBeLessThanOrEqual(without.source.left);
    }
  };
  try {
    for (const [path, name] of [["sign-in", "Sign in"], ["privacy", "Privacy Policy"], ["nowhere", "There is no such page"]] as const) await both(path, () => heading(page, name));
    front.port = port;
    await signIn(page);
    await both("", () => isSignedIn(page));
  } finally {
    front.port = port;
  }
});

it("the page of the licences names each part of the reader's list, and leads to the texts also when the list does not come", async () => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const part = (name: string, more = {}) => ({ name, version: `1.0 of ${name}`, licence: `Licence of ${name}`, in: ["a.whl"], source: `https://example.org/${name}`, ...more });
  makeVersion(folder, "v1", { "licences.txt": "The texts", "packages.json": JSON.stringify([part("One"), part("Two", { version: "f".repeat(40), recipe: "https://example.org/how" }), part("One")]) });
  await using other = await Server.start(database.address, { SUPABASE_URL: between.address, LEAFPEEK_READER_VERSION: "v1" });
  const { port } = front;
  [front.port, front.reader] = [Number(new URL(other.address).port), folder];
  try {
    const page = await context.newPage();
    await page.setViewportSize({ width: 360, height: 700 });
    await page.goto(`${HOME}licences`);
    const rows = page.getByRole("table").getByRole("row");
    await rows.nth(2).waitFor();
    expect(await rows.allInnerTexts()).toEqual([
      expect.stringMatching(/^Part\s+Version\s+Licence\s+Source$/i), expect.stringMatching(/^One\s+1\.0 of One\s+Licence of One\s+Source$/), expect.stringMatching(/^Two\s+f{40}\s+Licence of Two\s+Source, how it was built$/),
      expect.stringMatching(/^One\s+1\.0 of One\s+Licence of One\s+Source$/), // as SQLite, which stands inside two other parts
    ]);
    expect(await rows.nth(2).getByRole("link").evaluateAll((links) => links.map((link) => (link as HTMLAnchorElement).href))).toEqual(["https://example.org/Two", "https://example.org/how"]);
    const opened = page.locator("details");
    for (const one of await opened.all()) await one.locator("summary").click();
    await opened.filter({ hasText: "core-js 3.38.1" }).getByText("Copyright (c) 2014-2024 Denis Pushkarev").waitFor();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
    const texts = page.getByRole("link", { name: "The texts of all these licences", exact: true });
    await texts.click();
    await page.getByText("The texts", { exact: true }).waitFor();
    expect(page.url()).toBe(`${HOME}reader/v1/licences.txt`);

    rmSync(join(folder, "v1/packages.json"));
    await (await context.browser()!.newContext()).newPage().then(async (fresh) => { // another browser: this one keeps the list for a year
      await fresh.goto(`${HOME}licences`);
      await fresh.getByText("The list of the parts could not be loaded.").waitFor();
      expect(await fresh.getByRole("link", { name: "The texts of all these licences", exact: true }).getAttribute("href")).toBe("/reader/v1/licences.txt");
      expect(await fresh.getByRole("table").count()).toBe(0);
      await fresh.context().close();
    });
  } finally {
    [front.port, front.reader] = [port, undefined];
    rmSync(folder, { recursive: true, force: true });
  }
});

it("the sign-in page, a page that is not there and the Privacy Policy lead to the Terms of Service, and those to the policy", async () => {
  const page = await context.newPage();
  for (const [path, name] of [["sign-in", "Terms of Service"], ["nowhere", "Terms of Service"], ["privacy", "Terms of Service"]] as const) {
    await page.goto(HOME + path);
    await page.getByRole("link", { name, exact: true }).click();
    await heading(page, "Terms of Service");
  }
  await page.getByRole("link", { name: "Privacy Policy", exact: true }).click();
  await heading(page, "Privacy Policy");
});

it.each(["Licences", "Terms of Service"])("the Privacy Policy and the profile lead to the page \"%s\"", async (name) => {
  const page = await context.newPage();
  await page.goto(`${HOME}privacy`);
  await page.getByRole("link", { name, exact: true }).click();
  await heading(page, name);
  await signIn(page);
  await ourCookies();
  await nameOf(page).click();
  const [opened] = await Promise.all([context.waitForEvent("page"), page.getByRole("link", { name, exact: true }).click()]);
  await heading(opened, name);
});

it("no page scrolls sideways in a narrow window, also with the longest name", async () => {
  server.discord.player = { ...newPlayer(), global_name: "W".repeat(32) };
  const page = await context.newPage();
  const fits = async (width: number) => {
    await page.setViewportSize({ width, height: 700 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${page.url()} at ${width}`).toBe(0);
  };
  for (const problem of ["", "?problem=already_signed_out"]) {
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
  for (const path of ["nowhere", "privacy", "licences"]) {
    await page.goto(HOME + path);
    await fits(360);
  }
});

it("the browser reaches no address but the test's own", async () => {
  const page = await context.newPage();
  for (const address of ["https://example.com/", "https://discord.com:444/", "http://192.0.2.1/"]) {
    await expect(page.goto(address), address).rejects.toThrow(/ERR_NAME_NOT_RESOLVED/);
  }
});

it("every request that the pages made above names the length of its body where it can have one, and the official site's firewall lets it through", () => {
  const withBody = front.asked.filter(({ method }) => method !== "GET" && method !== "HEAD");
  const paths = new Set(withBody.map(({ path }) => path));
  for (const path of ["/sign-in/start", "/news", "/sign-out", "/sign-out/everywhere"]) expect(paths).toContain(path); // so that it does not pass on nothing
  expect(withBody.filter(({ headers }) => headers["content-length"] === undefined)).toEqual([]);
  expect(front.asked.filter((asked) => holdsFor(BODIES, asked)).map(({ what }) => what)).toEqual([]);
});

it("the output holds nothing of a player and no secret", () => {
  expect(server.discord.secrets.size).toBeGreaterThan(10);
  expect(server.leaks()).toEqual([]);
});
