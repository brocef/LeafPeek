// The pages' policy in Chromium, on a build: a visit breaks no rule of it, and what does not belong to the page is refused.
import type { Browser, Page } from "@playwright/test";
import { afterAll, beforeAll, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { Server } from "../server.ts";
import { hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES, NEIGHBOUR, SUPABASE } from "./front.ts";

const HOME = "https://play.example/";

let database: Database;
let server: Server;
let front: Front;
let browser: Browser;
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

/** A page that notes each rule that anything in it breaks, from its first line on. */
async function watched(): Promise<{ page: Page; broken: string[] }> {
  const page = await browser.newPage();
  page.setDefaultTimeout(10_000);
  const broken: string[] = [];
  await page.exposeFunction("noteBroken", (rule: string) => { broken.push(rule); });
  await page.addInitScript(() => {
    addEventListener("securitypolicyviolation", ({ effectiveDirective, blockedURI }) =>
      void (window as unknown as { noteBroken: (rule: string) => void }).noteBroken(`${effectiveDirective} ${blockedURI}`));
  });
  return { page, broken };
}

const heading = (page: Page, name: string) => page.getByRole("heading", { level: 1, name, exact: true }).waitFor();

async function signIn(page: Page): Promise<void> {
  await page.goto(HOME);
  await page.getByRole("button", { name: "Sign in with Discord" }).click();
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await heading(page, "Overview");
}

it("a visit to every page, and to one that does not exist, breaks no rule", async () => {
  const { page, broken } = await watched();
  await signIn(page);
  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await heading(page, "Settings");
  await page.getByRole("link", { name: server.discord.player.global_name, exact: true }).click();
  await heading(page, "Profile");
  await page.getByRole("link", { name: "Overlay on the game", exact: true }).click();
  await heading(page, "Overlay");

  const answer = await page.goto(`${HOME}nowhere`);
  expect(answer!.status()).toBe(404);
  await heading(page, "There is no such page");
  // Its scripts ran: Next.js's own leaves this behind.
  await page.waitForFunction(() => typeof (window as unknown as { next?: { version?: string } }).next?.version === "string");
  expect(broken).toEqual([]);
});

it("a player whom Discord asks nothing signs in by redirects alone, from the form over Discord and Supabase's own address", async () => {
  const { page, broken } = await watched();
  const met: string[] = [];
  page.on("request", (request) => { if (request.isNavigationRequest()) met.push(new URL(request.url()).host); });
  front.supabase = SUPABASE;
  try {
    await page.goto(HOME);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await heading(page, "Overview");
  } finally {
    front.supabase = undefined;
  }
  expect(met.filter((host, at) => host !== met[at - 1])).toEqual(["play.example", "discord.com", new URL(SUPABASE).host, "play.example"]);
  expect(broken).toEqual([]);
});

it("what does not belong to the page is refused: a script in it or of another site, a request there, a frame, and a worker out of text", async () => {
  const { page, broken } = await watched();
  await signIn(page);
  const elsewhere = `https://${NEIGHBOUR}/`;
  const tries: [string, (elsewhere: string) => void, string][] = [
    ["a script in the page", () => { document.body.append(Object.assign(document.createElement("script"), { textContent: "window.ran = true" })); }, "script-src-elem inline"],
    ["what an element does when it fails", () => { document.body.insertAdjacentHTML("beforeend", '<i onclick="window.ran = true"></i>'); document.querySelector<HTMLElement>("i[onclick]")!.click(); }, "script-src-attr inline"],
    ["a script of another site", (from) => { document.body.append(Object.assign(document.createElement("script"), { src: `${from}a.js` })); }, `script-src-elem ${elsewhere}a.js`],
    ["a request to another site", (to) => { void fetch(`${to}told`, { mode: "no-cors" }).catch(() => undefined); }, `connect-src ${elsewhere}told`],
    ["a WebSocket to another site", () => { try { new WebSocket("wss://neighbour.play.example/ws"); } catch { /* refused at once */ } }, `connect-src wss://${NEIGHBOUR}/ws`],
    ["a program on this computer at another port than the overlay's", () => { try { new WebSocket("ws://127.0.0.1:8774/"); } catch { /* refused at once */ } }, "connect-src ws://127.0.0.1:8774/"],
    ["the overlay's port by a plain request", () => { void fetch("http://127.0.0.1:8773/", { mode: "no-cors" }).catch(() => undefined); }, "connect-src http://127.0.0.1:8773/"],
    ["a picture of another site", (from) => { new Image().src = `${from}told.png`; }, `img-src ${elsewhere}told.png`],
    ["a frame", (from) => { document.body.append(Object.assign(document.createElement("iframe"), { src: from })); }, `frame-src ${elsewhere.slice(0, -1)}`],
    ["a worker out of text", () => { try { new Worker(URL.createObjectURL(new Blob(["1"]))); } catch { /* refused at once */ } }, "worker-src blob"],
  ];
  for (const [what, attempt, rule] of tries) {
    broken.length = 0;
    await page.evaluate(attempt, elsewhere);
    await expect.poll(() => broken, { message: what, timeout: 5000 }).toEqual([rule]);
  }
  expect(await page.evaluate(() => "ran" in window)).toBe(false);
});
