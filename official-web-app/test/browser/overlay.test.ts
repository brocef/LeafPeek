// The site beside LeafPeek's overlay on the same computer, on a build, in a real browser that asks before a page of the internet reaches this computer. The overlay is a made-up one (overlay-program.ts), and a
// canvas stands in for the game's window. The numbers of the criteria are those of the spec of "The overlay beside the web app on the same computer". What the browser's question looks like, no test shows.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Browser, BrowserContext, CDPSession, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { Between } from "../between.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { newSecret, OverlayProgram } from "../overlay-program.ts";
import { makeRealReader, whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { standIn } from "./canvas.ts";
import { hearsNews, startChromiumBesideOverlay } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const SITE = "https://play.example";
const HOME = `${SITE}/`;
const LIMIT = 20_000;
const LINE = ".venv/bin/leafpeek overlay --page https://play.example";
const ASKS = "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself.";
const JOINED = "Joined. The overlay is connected, LeafPeek 9.8.7.";
const BLOCKED = /^Your browser does not let this site reach the overlay\. Open the site's settings beside the address, /;
const CLOSED = "The overlay was not reached. Check that it runs, press Connect the overlay again, and choose Allow if your browser asks.";
const SIGN_IN_FIRST = "LeafPeek's overlay wants to join this site. Sign in first. Then open once more the address that the overlay printed.";
const WHEN_BACK = "LeafPeek's overlay wants to join this site. When the site works again, open once more the address that the overlay printed. After more than 10 minutes, close the overlay and start it again instead.";
const JOINED_ELSEWHERE = "Joined. Another tab or browser has the overlay now, so you can close this one.";
const NOT_JOINED = /^This browser and the overlay are not joined\. /;
const NOT_CONNECTED = "The overlay on the game is not connected.";

const skipped = whySkipped();
const between = new Between();
let folder: string;
let version: string;
let database: Database;
let server: Server;
let front: Front;
let program: OverlayProgram;
let browser: Browser;
let devtools: CDPSession;
let context: BrowserContext;
let page: Page;
/** Each rule of the pages' policy that a page of the test broke. */
let broken: string[];
/** Every address but the site's own that a page of the test asked. */
let elsewhere: string[];

beforeAll(async () => {
  if (skipped) return;
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  version = makeRealReader(folder);
  await between.open();
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_READER_VERSION: version, SUPABASE_URL: between.address });
  front = new Front(Number(new URL(server.address).port), server.discord);
  front.reader = folder;
  program = await new OverlayProgram(SITE).open();
  browser = await startChromiumBesideOverlay(NAMES, await front.open(), front.key, program.port);
  devtools = await browser.newBrowserCDPSession();
}, 90_000);
afterAll(async () => {
  await browser?.close();
  await program?.[Symbol.asyncDispose]();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await between.close();
  if (folder) rmSync(folder, { recursive: true, force: true });
});

beforeEach(async (test) => {
  test.skip(skipped !== null, skipped ?? "");
  server.discord.player = newPlayer();
  [program.secret, program.heard, broken, elsewhere] = [newSecret(), [], [], []];
  program.met.length = 0;
  front.asked.length = 0;
  await opens();
});
afterEach(async () => {
  program?.hangUp();
  await context?.close();
  expect(broken ?? []).toEqual([]);
});

async function opens(options?: Parameters<typeof standIn>[1]): Promise<void> {
  await context?.close();
  context = await browser.newContext();
  context.setDefaultTimeout(LIMIT);
  await context.exposeFunction("noteBroken", (rule: string) => { broken.push(rule); });
  await context.addInitScript(() => addEventListener("securitypolicyviolation", ({ effectiveDirective, blockedURI }) =>
    void (window as unknown as { noteBroken: (rule: string) => void }).noteBroken(`${effectiveDirective} ${blockedURI}`)));
  await standIn(context, options);
  page = await context.newPage();
  page.on("request", (request) => { if (!/^(https:\/\/(play\.example|discord\.com)\/|data:|blob:)/.test(request.url())) elsewhere.push(request.url()); });
  page.on("websocket", (socket) => elsewhere.push(socket.url()));
}

/** What the browser says when it is asked whether the site may reach this computer, as after the player's answer. `prompt` is before one; by itself a context of Playwright's says "denied". */
async function answers(setting: "granted" | "denied" | "prompt"): Promise<void> {
  const { targetInfo: { browserContextId } } = await (await context.newCDPSession(page)).send("Target.getTargetInfo");
  await devtools.send("Browser.setPermission", { origin: SITE, permission: { name: "loopback-network" }, setting, browserContextId });
}

const text = (sentence: string | RegExp) => page.getByText(sentence, { exact: true });
async function says(sentence: string | RegExp): Promise<void> {
  await text(sentence).waitFor().catch(async (error: Error) => {
    throw new Error(`${error.message}\n${page.url()} shows:\n${await page.locator("body").innerText()}`);
  });
}
const button = (name: string) => page.getByRole("button", { name, exact: true });
const press = (name: string) => button(name).click();
const heading = (name: string) => page.getByRole("heading", { level: 1, name, exact: true }).waitFor();

async function allowsDiscord(): Promise<void> {
  await press("Sign in with Discord");
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await heading("Overview");
}
async function signIn(): Promise<void> {
  await page.goto(HOME);
  await allowsDiscord();
}
async function shares(): Promise<void> {
  await press("Share the game");
  await expect.poll(() => button("Start").isEnabled(), { timeout: LIMIT }).toBe(true);
  await press("Start");
}
/** Nothing of the code is in the address, in what the page remembers of it, or in anything that the site was asked. */
async function hidesTheCode(code: string, at = `${HOME}#/overlay`): Promise<void> {
  expect(await page.evaluate(() => [location.href, JSON.stringify(history.state), JSON.stringify({ ...localStorage }), document.documentElement.outerHTML].filter((one, index) => index === 0 || one.includes("overlay/")))).toEqual([at]);
  expect(front.asked.filter(({ whole }) => whole.includes(code))).toEqual([]);
}

it("joins at the player's press, and from then on connects by itself when the page reads, also after it was loaded again (criterion 13)", async () => {
  await signIn();
  await answers("prompt");
  await page.getByRole("link", { name: "Overlay on the game", exact: true }).click();
  await says(`${LINE} --join`);
  expect(await button("Connect the overlay").count()).toBe(0);
  // The whole line is seen, `--join` is not broken in two, and a press marks the line to copy it.
  await page.locator(".site-line").click();
  expect(await page.locator(".site-line").evaluate((line) => {
    const texts = document.createTreeWalker(line, NodeFilter.SHOW_TEXT), word = document.createRange();
    while (!texts.nextNode()!.textContent!.includes("--join"));
    const text = texts.currentNode, at = text.textContent!.indexOf("--join");
    word.setStart(text, at);
    word.setEnd(text, at + "--join".length);
    return [line.scrollWidth - line.clientWidth, word.getClientRects().length, getSelection()!.toString().trim()];
  })).toEqual([0, 1, `${LINE} --join`]);

  const code = program.secret;
  await page.goto("about:blank");
  await page.goto(program.address);
  await says(ASKS);
  await hidesTheCode(code);
  expect(program.met).toEqual([]);
  await press("Connect the overlay"); // the browser's question is closed without an answer, as this browser without a window does by itself
  await says(CLOSED);
  expect(program.heard).toEqual([]);

  await answers("granted");
  await press("Connect the overlay");
  await says(JOINED);
  await says(LINE);
  expect(program.met.at(-1)).toBe("127.0.0.1:8773 https://play.example");
  expect(program.secret).not.toBe(code);
  expect(program.kinds()).toEqual(["hello", "proof", "nothing"]);

  for (const time of ["first", "second"]) {
    program.heard = [];
    await page.goto(HOME);
    await page.reload();
    await heading("Overview");
    await shares();
    await program.until((heard) => heard.filter(({ type }) => type === "view").length > 0 && heard.at(-1)!.type === "same");
    expect(program.heard[0], time).toMatchObject({ type: "hello", by: "key" });
  }
  const { view } = program.heard.find(({ type }) => type === "view")! as unknown as { view: Record<string, unknown> };
  expect(view).toMatchObject({ picture: [2560, 1440], scale: 2, share: { surface: "window" } });
  expect(Object.keys(view)).not.toContain("values");
  // What the player presses on the game arrives at the reader.
  const started = () => page.evaluate(() => window.stand.view!.plugins.find(({ name }) => name === "debugger")!.on);
  expect(await started()).toBe(false);
  program.says({ type: "send", message: { type: "setting", owner: "debugger", name: "started", value: true } });
  await expect.poll(started, { timeout: LIMIT }).toBe(true);
  program.heard = [];
  await press("Stop sharing");
  await program.until((heard) => heard.some(({ type }) => type === "nothing"));

  expect(new Set(elsewhere)).toEqual(new Set(["ws://127.0.0.1:8773/"]));
  const allowed = new RegExp(`^(GET /(\\?.*)?|GET /favicon\\.ico|GET /_next/static/\\S+|GET /reader/${version.replaceAll(".", "\\.")}/\\S+|POST /news|POST /session/renew|POST /party|\\S+ /sign-in\\S*|GET /auth/v1/callback\\S+)$`);
  expect(front.asked.map(({ what }) => what).filter((what) => !allowed.test(what))).toEqual([]);
}, 120_000);

it("takes a code from the address that is pasted into the open page (criterion 20)", async () => {
  await signIn();
  await answers("granted");
  const code = program.secret;
  await page.evaluate((address) => { location.href = address; }, program.address);
  await says(ASKS);
  await hidesTheCode(code);
  await press("Connect the overlay");
  await says(JOINED);
  await page.reload();
  await says(LINE);
  await hidesTheCode(code);
});

it("what only looks like a code is taken out too, and nothing waits for a press", async () => {
  await signIn();
  await page.goto("about:blank");
  await page.goto(`${HOME}#/overlay/not-a-code`);
  await says(`${LINE} --join`);
  expect([page.url(), await button("Connect the overlay").count()]).toEqual([`${HOME}#/overlay`, 0]);
});

it("whoever is not signed in is told to sign in first and to open the address once more", async () => {
  const code = program.secret;
  await answers("granted");
  await page.goto(program.address);
  await says(SIGN_IN_FIRST);
  await hidesTheCode(code, `${SITE}/sign-in#/overlay`);
  await allowsDiscord();
  expect(page.url()).toBe(HOME);
  expect([program.met, await page.evaluate((code) => JSON.stringify([{ ...localStorage }, { ...sessionStorage }]).includes(code), code)]).toEqual([[], false]);
  await page.goto(program.address);
  await press("Connect the overlay");
  await says(JOINED);
});

it("whoever opens the overlay's address while the site cannot say who is signed in is told when to open it once more", async () => {
  await signIn();
  await page.goto("about:blank");
  between.instead = () => ({ status: 503, body: "{}" });
  try {
    await page.goto(program.address);
    await says(WHEN_BACK);
    await hidesTheCode(program.secret);
  } finally {
    between.instead = () => undefined;
  }
});

it("beside a tab that reads the game, the one in which the player joins hands the overlay over, and says that it is done", async () => {
  await signIn();
  await answers("granted");
  await shares();
  const reads = page;
  page = await context.newPage();
  await page.goto(program.address);
  await press("Connect the overlay");
  await says(JOINED_ELSEWHERE);
  expect(await button("Connect the overlay").count()).toBe(0);
  await program.until((heard) => heard.at(-1)!.type === "same"); // of the tab that reads
  // The player wants no overlay any more: the other tab lets go of it too.
  await press("Forget the overlay");
  await says(NOT_JOINED);
  await says(`${LINE} --join`);
  await program.until((heard) => heard.at(-1)!.type === "nothing");
  expect(await page.evaluate(() => localStorage.getItem("leafpeek-overlay"))).toBeNull();
  await reads.getByRole("link", { name: "Overlay on the game", exact: true }).click();
  await reads.getByText(NOT_JOINED).waitFor();
}, 60_000);

it("the keyboard keeps its place at the button while the two connect, and is at the part's title once they have joined", async () => {
  await signIn();
  await answers("prompt");
  await page.evaluate((address) => { location.href = address; }, program.address);
  await button("Connect the overlay").focus();
  await page.keyboard.press("Enter");
  await says(CLOSED);
  const at = () => page.evaluate(() => document.activeElement!.textContent);
  expect(await at()).toBe("Connect the overlay");
  await answers("granted");
  await page.keyboard.press("Enter");
  await says(JOINED);
  expect(await at()).toBe("This browser");
});

it("whoever has clicked elsewhere since the press keeps their place in the page", async () => {
  await signIn();
  await answers("prompt");
  await page.evaluate((address) => { location.href = address; }, program.address);
  await press("Connect the overlay");
  await says(CLOSED);
  await page.locator(".site-line").first().click();
  await page.evaluate((address) => { location.href = address; }, `${SITE}/#/overlay/${newSecret()}`); // another code, which draws the part anew
  await says(ASKS);
  expect(await page.evaluate(() => document.activeElement === document.body)).toBe(true);
});

it("whoever pressed Block is told where it is changed, and the next press works once it was", async () => {
  await signIn();
  await answers("denied");
  await page.evaluate((address) => { location.href = address; }, program.address);
  await press("Connect the overlay");
  await says(BLOCKED);
  expect(program.heard).toEqual([]);
  await answers("granted");
  await press("Connect the overlay");
  await says(JOINED);
});

describe("beside another program at the overlay's port, or an overlay that has lost the key,", () => {
  it("the page says no more than its greeting, and the strip leads to what helps", async () => {
    await signIn();
    await answers("granted");
    await page.evaluate((address) => { location.href = address; }, program.address);
    await press("Connect the overlay");
    await says(JOINED);
    [program.secret, program.heard] = [newSecret(), []];
    await page.goto(HOME);
    await page.reload();
    await heading("Overview");
    await shares();
    await says(NOT_CONNECTED);
    expect(new Set(program.kinds())).toEqual(new Set(["hello"]));
    await page.getByRole("link", { name: "What to do", exact: true }).click();
    await says(`${LINE} --join`);
    expect(await text(NOT_CONNECTED).count()).toBe(0);
  }, 60_000);
});

it("a browser that cannot share the game has no button, and leaves the overlay alone (criterion 22)", async () => {
  await opens({ without: "getDisplayMedia" });
  await signIn();
  await answers("granted");
  await page.goto("about:blank");
  await page.goto(program.address);
  await says("The overlay works together with Chrome and Edge. If it has opened this page, open the address that it printed in one of them.");
  expect([page.url(), await button("Connect the overlay").count(), program.met]).toEqual([`${HOME}#/overlay`, 0, []]);
});
