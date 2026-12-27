// The page that asks a new account to agree, in a real browser: without JavaScript, with the keyboard alone, to a screen reader, and in a narrow window.
import { randomUUID } from "node:crypto";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { PROBLEMS } from "../../shared/problems.ts";
import { SITE } from "../../shared/settings.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";
import type { Visitor } from "../visitor.ts";
import { addCookies, startChromium } from "./chromium.ts";
import { Front } from "./front.ts";

const TERMS = "I am at least 16 years old, and I agree to the Terms of Service.", PRIVACY = "I have read the Privacy Policy.", ALL = "Delete my account and all that I sent. This cannot be undone.";
const NO = "No, delete my account";
let database: Database;
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;
let page: Page;
let visitor: Visitor;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "privacy@example.org", LEAFPEEK_AGREEMENT_SINCE: "2020-01-01T00:00:00Z", SUPABASE_SECRET_KEY: DEVELOPMENT_KEY! });
  front = new Front(Number(new URL(server.address).port), server.discord);
  browser = await startChromium([new URL(SITE).host], await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  visitor = server.visitor();
  await visitor.signIn(server.discord);
});
afterEach(() => context.close());

async function open(options: { javaScriptEnabled?: boolean; viewport?: { width: number; height: number } } = {}): Promise<void> {
  context = await browser.newContext(options);
  context.setDefaultTimeout(10_000);
  await addCookies(context, visitor, SITE);
  page = await context.newPage();
  await page.goto(`${SITE}/`);
  await page.getByRole("heading", { level: 1, name: "Before you go on", exact: true }).waitFor();
}
/** Sends an idea, as from before the account was asked. */
async function sends(): Promise<void> {
  const { id } = visitor.session!.user;
  await database.ask("insert into players (id) values ($1)", [id]);
  await database.ask("insert into feedback (id, account, kind, words, details) values ($1, $2, 'idea', 'x', '{}')", [randomUUID(), id]);
}
const box = (name: string) => page.getByRole("checkbox", { name, exact: true });
const button = (name: string) => page.getByRole("button", { name, exact: true });
/** Presses "Continue" in a browser that does not hold the form back for a missing tick. */
async function sendUnchecked(): Promise<void> {
  await button("Continue").evaluate((one) => { (one as HTMLButtonElement).formNoValidate = true; });
  await button("Continue").click();
}
/** What each alert says, without the sign before it. */
const alerts = async () => (await page.getByRole("alert").allInnerTexts()).map((text) => text.replace(/^!\s*/, ""));

describe("without JavaScript", () => {
  it("a player who forgets a box is led to it by the browser, keeps the other tick, and then agrees", async () => {
    await open({ javaScriptEnabled: false });
    await box(TERMS).check();
    await button("Continue").click();
    await expect.poll(() => box(PRIVACY).evaluate((one) => one === document.activeElement)).toBe(true);
    expect([page.url(), await box(TERMS).isChecked(), await box(PRIVACY).isChecked()]).toEqual([`${SITE}/`, true, false]);
    await box(PRIVACY).check();
    await button("Continue").click();
    await page.getByText("Signed in as").waitFor();
  });

  it("a player whose browser does not look at the boxes is told by the page which one is missing, and then agrees", async () => {
    await open({ javaScriptEnabled: false });
    expect(await alerts()).toEqual([]);
    await box(TERMS).check();
    await sendUnchecked();
    await page.waitForURL("**/?problem=no_tick_privacy");
    expect(await alerts()).toEqual([PROBLEMS.no_tick_privacy]);
    expect([await box(TERMS).isChecked(), await box(PRIVACY).isChecked()]).toEqual([false, false]);
    await box(TERMS).check();
    await box(PRIVACY).check();
    await button("Continue").click();
    await page.getByText("Signed in as").waitFor();
    expect(page.url()).toBe(`${SITE}/`);
  });

  it("a player who has sent something deletes the account only with the tick for that", async () => {
    await sends();
    await open({ javaScriptEnabled: false });
    await button(NO).click();
    await page.waitForURL("**/?problem=tick_first");
    expect(await alerts()).toEqual([PROBLEMS.tick_first]);
    await box(ALL).check();
    await button(NO).click();
    await page.waitForURL("**/sign-in?problem=deleted_not_here");
    expect(await alerts()).toEqual([PROBLEMS.deleted_not_here]);
  });
});

describe("with the keyboard alone", () => {
  /** Presses Tab until this has the focus, which must then be seen. */
  async function tabTo(target: ReturnType<typeof box>): Promise<void> {
    for (let press = 0; press < 20; press += 1) {
      await page.keyboard.press("Tab");
      if (await target.evaluate((one) => one === document.activeElement)) return expect(await target.evaluate((one) => getComputedStyle(one).outlineStyle)).toBe("solid");
    }
    throw new Error("Tab does not lead there");
  }

  it("a player agrees", async () => {
    await open();
    for (const name of [TERMS, PRIVACY]) {
      await tabTo(box(name));
      await page.keyboard.press("Space");
    }
    await tabTo(button("Continue"));
    await page.keyboard.press("Enter");
    await page.getByText("Signed in as").waitFor();
  });

  it("a player declines", async () => {
    await open();
    await tabTo(button(NO));
    await page.keyboard.press("Enter");
    await page.waitForURL("**/sign-in?problem=deleted_not_here");
  });
});

it("each text opens in a new tab, and a click on it ticks nothing", async () => {
  await open();
  for (const [title, name] of [["Terms of Service", TERMS], ["Privacy Policy", PRIVACY]] as const) {
    const [opened] = await Promise.all([context.waitForEvent("page"), page.locator("label").getByRole("link", { name: title, exact: true }).click()]);
    await opened.getByRole("heading", { level: 1, name: title, exact: true }).waitFor();
    expect(await box(name).isChecked()).toBe(false);
  }
  await page.getByText("I have read the").click({ position: { x: 4, y: 8 } }); // the sentence itself ticks its box
  expect(await box(PRIVACY).isChecked()).toBe(true);
});

it.each([320, 390, 1280])("nothing is cut off or scrolls sideways at a width of %d, and both answers are as large", async (width) => {
  await sends();
  await open({ viewport: { width, height: 844 } });
  for (const path of ["/", "/?problem=no_tick_both", "/sign-in?problem=signed_out_before"]) {
    if (path.startsWith("/sign-in")) await context.clearCookies();
    await page.goto(SITE + path);
    const { sideways, out } = await page.evaluate(() => ({
      sideways: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      out: [...document.querySelectorAll(".lp-card *")].filter((one) => { const { left, right, width } = one.getBoundingClientRect(); return width > 0 && (left < 0 || right > innerWidth || one.scrollWidth > one.clientWidth + 1 && getComputedStyle(one).overflowX !== "visible"); }).map(({ outerHTML }) => outerHTML.slice(0, 80)),
    }));
    expect({ sideways, out }, path).toEqual({ sideways: 0, out: [] });
    if (path.startsWith("/sign-in")) continue;
    const [go, no] = await Promise.all(["Continue", NO].map((name) => button(name).evaluate((one) => ({ height: one.getBoundingClientRect().height, size: getComputedStyle(one).fontSize, colour: getComputedStyle(one).backgroundColor }))));
    expect(no).toEqual(go);
  }
});

it("the overlay's code that opened the page is dropped, and the player is told where to paste its address", async () => {
  await open();
  await page.goto(`${SITE}/#/overlay/${"a".repeat(43)}`);
  await page.getByText("LeafPeek's overlay wants to join this site. Do you share the game in another browser? Paste the address there that the overlay printed, under Overlay on the game. Otherwise answer here first, then paste it here, under Overlay on the game.", { exact: true }).waitFor();
  expect(await page.getByRole("button", { name: /overlay|address/i }).count()).toBe(0);
  expect(page.url()).toBe(`${SITE}/#/overlay`);
});

it("the page breaks no rule of its policy, and every request names the length of its body", async () => {
  await open();
  const wrong: string[] = [];
  page.on("console", (message) => { if (["error", "warning"].includes(message.type())) wrong.push(message.text()); }).on("pageerror", (error) => wrong.push(String(error)));
  await page.reload();
  await box(TERMS).check();
  await sendUnchecked();
  await page.waitForURL("**/?problem=no_tick_privacy");
  expect(wrong).toEqual([]);
  expect(front.asked.filter(({ method, headers }) => method === "POST" && headers["content-length"] === undefined)).toEqual([]);
});
