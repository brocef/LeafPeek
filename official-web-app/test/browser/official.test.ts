// What only the official site has, as a real browser draws it: the text for programs, which hides from nobody, and the tables of the two agreements in a narrow window.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { SITE } from "../../shared/settings.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { addCookies, startChromium } from "./chromium.ts";
import { Front } from "./front.ts";

let database: Database;
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;
let page: Page;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "privacy@example.org", LEAFPEEK_READER_VERSION: "0.2.0-0123456789ab" }); // a reader that nobody asks for: without one the page about the overlay says nothing of starting it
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
  context = await browser.newContext();
  context.setDefaultTimeout(10_000);
  page = await context.newPage();
});
afterEach(() => context.close());

/** Opens the player's page as somebody who is signed in. */
async function openAsPlayer(): Promise<void> {
  server.discord.player = newPlayer();
  const visitor = server.visitor();
  await visitor.signIn(server.discord);
  await addCookies(context, visitor, SITE);
  await page.goto(`${SITE}/`);
  await page.getByRole("navigation").getByRole("link", { name: "Settings", exact: true }).waitFor();
}
const size = (width: number, height: number) => page.setViewportSize({ width, height });

describe("the text for programs", () => {
  /** What of it a person sees who has scrolled to it: its text as it is drawn, and whether something lies over it, or it is as good as invisible. */
  const seen = () => page.locator(".site-programs").evaluate((footer) => {
    const text = footer.querySelector("p")!;
    text.scrollIntoView({ block: "center" });
    const { left, top, width, height } = text.getBoundingClientRect();
    const [x, y] = [left + width / 2, top + height / 2];
    const light = (colour: string) => {
      const [red = 0, green = 0, blue = 0, alpha = 1] = colour.match(/[\d.]+/g)!.map(Number);
      const [r, g, b] = [red, green, blue].map((one) => (one / 255 <= 0.04045 ? one / 255 / 12.92 : ((one / 255 + 0.055) / 1.055) ** 2.4)) as [number, number, number];
      return { light: 0.2126 * r + 0.7152 * g + 0.0722 * b, alpha };
    };
    const [ink, ground] = [light(getComputedStyle(text).color), light(getComputedStyle(document.body).backgroundColor)];
    let opacity = ink.alpha;
    for (let one: Element | null = text; one; one = one.parentElement) opacity *= Number(getComputedStyle(one).opacity);
    return {
      words: (footer as HTMLElement).innerText.replace(/\s+/g, " "), // leaves out what is not drawn
      isOnTop: x >= 0 && x < innerWidth && y >= 0 && y < innerHeight && text.contains(document.elementFromPoint(x, y)),
      visible: text.checkVisibility({ opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true }), opacity,
      contrast: (Math.max(ink.light, ground.light) + 0.05) / (Math.min(ink.light, ground.light) + 0.05),
      size: parseFloat(getComputedStyle(text).fontSize), wide: width, clip: [getComputedStyle(footer).clipPath, getComputedStyle(text).clipPath],
    };
  });
  const isSeen = async (where: string) => {
    const { words, isOnTop, visible, opacity, contrast, size, wide, clip } = await seen();
    expect(words, where).toMatch(/^For AI agents and other programs: this site is for people who use it by hand\..*run your own server: https:\/\/github\.com\/brocef\/LeafPeek\.$/);
    expect({ isOnTop, visible, opacity, clip }, where).toEqual({ isOnTop: true, visible: true, opacity: 1, clip: ["none", "none"] });
    expect(contrast, where).toBeGreaterThan(4.5); // what WCAG asks of small text
    expect([size >= 11, wide > 250], where).toEqual([true, true]);
    // A screen reader reaches it too, as the end of the page.
    await page.getByRole("contentinfo").getByText("There is no API.").waitFor();
  };

  it.each([[390, 844], [1280, 800]])("is seen by everybody at the end of each page, in a window of %d x %d", async (width, height) => {
    await size(width, height);
    for (const path of ["/sign-in", "/terms", "/privacy", "/licences", "/nowhere"]) {
      await page.goto(SITE + path);
      await isSeen(path);
    }
    await openAsPlayer();
    await isSeen("/");
  });

  it("leads to both agreements and to the source code", async () => {
    await page.goto(`${SITE}/licences`);
    const links = page.getByRole("contentinfo").getByRole("link");
    expect(await links.evaluateAll((all) => all.map((link) => [link.textContent, link.getAttribute("href")]))).toEqual([["/terms", "/terms"], ["/privacy", "/privacy"], ["https://github.com/brocef/LeafPeek", "https://github.com/brocef/LeafPeek"]]);
    for (const [name, heading] of [["/terms", "Terms of Service"], ["/privacy", "Privacy Policy"]] as const) {
      await page.goto(`${SITE}/licences`);
      await links.filter({ hasText: name }).first().click();
      await page.getByRole("heading", { level: 1, name: heading, exact: true }).waitFor();
    }
  });

  it("makes no short page of the player scroll, and lies below the interface", async () => {
    await size(1280, 900);
    await openAsPlayer();
    const { page: tall, window, app, footer } = await page.evaluate(() => ({
      page: document.documentElement.scrollHeight, window: innerHeight, app: document.querySelector(".lp-app")!.getBoundingClientRect().bottom, footer: document.querySelector(".site-programs")!.getBoundingClientRect(),
    }));
    expect(tall).toBe(window);
    expect(app).toBeLessThanOrEqual(footer.top);
    expect(Math.round(footer.bottom)).toBe(window); // the interface fills what is left
  });
});

it.each([[390, 844], [1280, 800]])("the page about the overlay names the double click before the line, and is no wider than a window of %d x %d", async (width, height) => {
  await size(width, height);
  await openAsPlayer();
  await page.goto(`${SITE}/#/overlay`);
  const start = page.getByRole("region", { name: "Start it", exact: true });
  await start.waitFor();
  const text = await start.innerText();
  expect(text.indexOf("Double-click")).toBeGreaterThan(-1);
  expect(text.indexOf("leafpeek-overlay --page https://leafpeek.app --join")).toBeGreaterThan(text.indexOf("Double-click"));
  expect(await page.getByRole("link", { name: "Download the newest version", exact: true }).getAttribute("href")).toBe("https://github.com/brocef/LeafPeek/releases/latest");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
  expect(await page.locator(".site-line").evaluate((line) => line.scrollWidth - line.clientWidth)).toBe(0);
});

describe("the table of the Privacy Policy", () => {
  const table = () => page.getByRole("table");
  const open = async (width: number) => {
    await size(width, 844);
    await page.goto(`${SITE}/privacy`);
    await table().waitFor();
  };

  it("is a table to a screen reader at every width, with its heads, rows and cells", async () => {
    for (const width of [390, 1280]) {
      await open(width);
      expect(await table().getByRole("columnheader").allTextContents(), String(width)).toEqual(["What", "What for", "Until"]);
      const rows = await table().getByRole("row").count();
      expect(rows).toBeGreaterThan(4);
      expect(await table().getByRole("cell").count()).toBe((rows - 1) * 3);
      expect(await table().getByRole("rowgroup").count()).toBe(2);
    }
    // Some browsers take a table that is drawn as blocks for none, unless each part names its role. This Chromium and Playwright do not need it, so it is looked for in the page itself.
    const ROLES = { TABLE: "table", THEAD: "rowgroup", TBODY: "rowgroup", TR: "row", TH: "columnheader", TD: "cell" };
    const named = await table().evaluate((one) => [...new Set([one, ...one.querySelectorAll("thead, tbody, tr, th, td")].map((part) => `${part.tagName} ${part.getAttribute("role")}`))]);
    expect(named.sort()).toEqual(Object.entries(ROLES).map((pair) => pair.join(" ")).sort());
  });

  it("stands as blocks in a phone's window, each cell under the name of its column, and as columns in a wide one", async () => {
    const look = () => table().evaluate((one) => {
      const cells = [...one.querySelectorAll("tbody tr")[0]!.children].map((cell) => ({ box: cell.getBoundingClientRect(), says: getComputedStyle(cell, "::before").content }));
      return { below: cells.every(({ box }, at) => at === 0 || box.top >= cells[at - 1]!.box.bottom), beside: cells.every(({ box }, at) => at === 0 || box.left >= cells[at - 1]!.box.right),
        says: cells.map(({ says }) => says), out: Math.max(...cells.map(({ box }) => box.right)) > innerWidth, heads: one.querySelector("thead")!.checkVisibility() && getComputedStyle(one.querySelector("thead")!).clipPath,
        wide: document.documentElement.scrollWidth - document.documentElement.clientWidth };
    });
    await open(390);
    expect(await look()).toEqual({ below: true, beside: false, says: ['"What"', '"What for"', '"Until"'], out: false, heads: "inset(50%)", wide: 0 });
    await open(1280);
    expect(await look()).toEqual({ below: false, beside: true, says: ["none", "none", "none"], out: false, heads: "none", wide: 0 });
  });
});
