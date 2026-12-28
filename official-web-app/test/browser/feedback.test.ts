// Reporting a problem and suggesting something in a real browser, with LeafPeek's real reader and the made picture, up to the row in the database and the list in the profile.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, inject, it } from "vitest";
import { READER } from "../../shared/which-reader.ts";
import { BODIES } from "../../scripts/site/firewall.ts";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { holdsFor } from "../firewall.ts";
import { makeRealReader, whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { Silent } from "../silent.ts";
import { set, standIn } from "./canvas.ts";
import { hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const LIMIT = 20_000; // for the reader, which loads Python first
const TO_IT = "Report a problem or suggest something";
const SENT = "Thank you. You can see in your profile what becomes of it.";
const NOT_SENT = "No answer came, so it may have been sent or not. What you wrote is still here. Send it again in a minute: the same words are kept only once.";
const PROBLEM = "What happened, and what did you expect?";
const IDEA = "What should LeafPeek be able to do?";

const skipped = whySkipped();
let folder: string;
let database: Database;
let accounts: Database;
let silent: Silent;
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;
let page: Page;

beforeAll(async () => {
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const version = skipped ? undefined : makeRealReader(folder, READER, inject("readerInRust"));
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  silent = await Silent.before(database.address);
  server = await Server.start(silent.address, version ? { LEAFPEEK_READER_VERSION: version } : {});
  front = new Front(Number(new URL(server.address).port), server.discord);
  front.reader = folder;
  browser = await startChromium(NAMES, await front.open(), front.key);
}, 90_000);
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await silent?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
  if (folder) rmSync(folder, { recursive: true, force: true });
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  context = await browser.newContext();
  context.setDefaultTimeout(LIMIT);
  await standIn(context);
  page = await context.newPage();
  await page.goto(HOME);
  await press("Sign in with Discord");
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await page.getByRole("heading", { level: 1, name: "Overview", exact: true }).waitFor();
  front.asked.length = 0;
});
afterEach(() => context.close());

const button = (name: string) => page.getByRole("button", { name, exact: true });
const press = (name: string) => button(name).click();
const says = (sentence: string | RegExp) => page.getByText(sentence, { exact: true }).waitFor();
const field = (label: string) => page.getByRole("textbox", { name: label, exact: true });
const toFeedback = () => page.getByRole("link", { name: TO_IT, exact: true }).click();
const toProfile = async () => { await page.evaluate(() => { location.hash = "#/profile"; }); await page.getByRole("heading", { level: 1, name: "Profile", exact: true }).waitFor(); };
/** The list in the profile, each entry as its text. */
async function whatISent(): Promise<string[]> {
  await toProfile();
  await press("Show it");
  const card = page.getByRole("region", { name: "What you sent", exact: true });
  await card.getByRole("listitem").first().waitFor();
  return card.getByRole("listitem").allInnerTexts();
}
const rows = async () => {
  const [{ id }] = await accounts.ask("select user_id as id from auth.identities where provider_id = $1", [server.discord.player.id]);
  return database.ask("select kind, words, details, state from feedback where account = $1 order by created_at", [id]);
};
/** What was sent to one address, as fields. */
const forms = (path: string) => front.asked.filter(({ what }) => what === `POST ${path}`).map(({ body }) => Object.fromEntries(new URLSearchParams(body)));

it("a player sends an idea without a share, keeps what they wrote on the way, and finds it in the profile", async () => {
  await toFeedback();
  expect(await button("Send").isEnabled()).toBe(false);
  await press("I have an idea");
  await field(IDEA).fill("A map of <b>Kerning City</b>\nwith \"quotes\"");
  await toProfile();
  expect(forms("/feedback/mine")).toEqual([]); // going to a page asks for nothing
  await toFeedback();
  expect(await field(IDEA).inputValue()).toContain("Kerning City");
  expect(await page.getByRole("region", { name: "What goes with it", exact: true }).count()).toBe(0);
  await press("Send");
  await says(SENT);
  expect(await field(IDEA).inputValue()).toBe("");
  expect(await rows()).toEqual([{ kind: "idea", words: "A map of <b>Kerning City</b>\nwith \"quotes\"", details: { format: 1, site: expect.any(String) }, state: "new" }]);
  const [idea, ...others] = await whatISent();
  expect([idea, others]).toEqual([expect.stringMatching(/ · Idea · Received\s+A map of <b>Kerning City<\/b>\nwith "quotes"$/), []]);
});

it("the longest words that a player can send are saved, and the official site's firewall lets their form through", async () => {
  await toFeedback();
  await press("I have an idea");
  const words = "\u{1F341}".repeat(2000); // each has 12 bytes in a form, the most that a letter can have
  await field(IDEA).fill(words);
  await press("Send");
  await says(SENT);
  expect(await rows()).toMatchObject([{ kind: "idea", words }]);
  await whatISent();
  const asked = front.asked.filter(({ path }) => path.startsWith("/feedback"));
  expect(asked.map(({ what }) => what)).toEqual(["POST /feedback", "POST /feedback/mine"]);
  expect(Number(asked[0]!.headers["content-length"])).toBeGreaterThan(24_000);
  expect(front.asked.filter((one) => holdsFor(BODIES, one)).map(({ what }) => what)).toEqual([]);
});

it.skipIf(skipped)("a player who reads the game sends a problem with exactly what the page shows, without a name of the picture, and the share runs on", async () => {
  await press("Share the game");
  await expect.poll(() => button("Start").isEnabled(), { timeout: LIMIT }).toBe(true);
  await press("Start");
  const view = () => page.evaluate(() => JSON.stringify(window.stand.view));
  await expect.poll(view, { timeout: LIMIT }).toContain("Quarmby7"); // the shop's seller was read, so it could go along
  expect(await view()).toContain("Made wares 4 Sale");
  await toFeedback();
  await field(PROBLEM).fill("The map is wrong");
  const shown = JSON.parse(await page.getByRole("region", { name: "What goes with it", exact: true }).innerText());
  expect(shown).toMatchObject({ format: 1, stage: "reading", picture: [2560, 1440], values: { level: { value: 41 }, job: { value: "Bandit" } }, plugins: expect.any(Array), look: { width: 2560 } });
  expect(shown).not.toHaveProperty("ai_may_read"); // this is a copy of the app, whose form names no assistant
  await press("Send");
  await says(SENT);
  const [{ details, ...form }, ...more] = forms("/feedback") as [Record<string, string>];
  expect([form, more]).toEqual([{ account: expect.any(String), id: expect.any(String), kind: "problem", words: "The map is wrong" }, []]);
  expect(JSON.parse(details!)).toEqual(shown);
  expect(await rows()).toEqual([{ kind: "problem", words: "The map is wrong", details: shown, state: "new" }]);
  expect(front.asked.filter(({ whole }) => /The\+map\+is\+wrong|The map is wrong|status_bar/.test(whole))).toHaveLength(1);
  for (const { whole } of front.asked) expect(decodeURIComponent(whole.replace(/%(?![0-9A-F]{2})/g, "%25").replaceAll("+", " "))).not.toMatch(/Quarmby|Made wares/i);
  expect(await page.evaluate(() => window.stand.running())).toBe(1);
  expect((await whatISent())[0]).toMatch(/ · Problem · Received\s+The map is wrong$/);
}, 120_000);

describe.skipIf(skipped)("a picture with a problem", () => {
  /** Shares the made game, and opens the page for problems with words in it. */
  async function readsTheGame(): Promise<void> {
    await press("Share the game");
    await expect.poll(() => button("Start").isEnabled(), { timeout: LIMIT }).toBe(true);
    await press("Start");
    await expect.poll(() => page.evaluate(() => JSON.stringify(window.stand.view)), { timeout: LIMIT }).toContain("Quarmby7");
    await toFeedback();
    await field(PROBLEM).fill("The third row is wrong");
  }
  const canvas = () => page.locator("canvas");
  async function take(seconds = 0): Promise<void> {
    await press("Add a picture");
    await page.getByLabel("Seconds until it is taken", { exact: true }).fill(String(seconds));
    await press("Take the picture");
  }
  /** What the page shows, as pixels with red, green, blue and alpha. */
  const shown = async () => Buffer.from(await canvas().evaluate((one: HTMLCanvasElement) => {
    const { data } = one.getContext("2d")!.getImageData(0, 0, one.width, one.height);
    let text = "";
    for (let at = 0; at < data.length; at += 30_000) text += String.fromCharCode(...data.subarray(at, at + 30_000));
    return btoa(text);
  }), "base64");
  /** The pixels of a PNG file, as the browser reads it. */
  const inFile = async (file: Buffer) => Buffer.from(await page.evaluate(async (file) => {
    const picture = await createImageBitmap(new Blob([Uint8Array.from(atob(file), (one) => one.charCodeAt(0))], { type: "image/png" })), one = new OffscreenCanvas(picture.width, picture.height), pen = one.getContext("2d")!;
    pen.drawImage(picture, 0, 0);
    const { data } = pen.getImageData(0, 0, one.width, one.height);
    let text = "";
    for (let at = 0; at < data.length; at += 30_000) text += String.fromCharCode(...data.subarray(at, at + 30_000));
    return btoa(text);
  }, file.toString("base64")), "base64");
  /** Draws with the mouse, in parts of the canvas's width and height. */
  async function draw([x1, y1]: [number, number], [x2, y2]: [number, number]): Promise<void> {
    await canvas().scrollIntoViewIfNeeded();
    const { x, y, width, height } = (await canvas().boundingBox())!;
    await page.mouse.move(x + x1 * width, y + y1 * height);
    await page.mouse.down();
    await page.mouse.move(x + x2 * width, y + y2 * height, { steps: 3 });
    await page.mouse.up();
  }
  const pictures = () => database.ask("select png, width, height from feedback_pictures join feedback on feedback = id where words = 'The third row is wrong' and account = $1", [page_account()]);
  let page_account: () => string;
  beforeEach(() => { page_account = () => forms("/feedback").at(-1)!.account!; });
  /** Whether a request held a PNG: its first bytes, or its type. */
  const withPictures = () => front.asked.filter(({ bytes, whole }) => bytes.includes("PNG\r\n") || bytes.includes("IHDR") || /image\/png/.test(whole.slice(0, 5000)) && bytes.length > 0).map(({ what }) => what);

  it("is sent pixel for pixel as the page shows it, with a frame and a cover, is told of in the profile, and is deleted there", async () => {
    await readsTheGame();
    await take();
    await canvas().waitFor();
    const covered = await shown();
    const share = covered.reduce((sum, value, at) => sum + (at % 4 === 0 && value === 120 && covered[at + 1] === 120 && covered[at + 2] === 120 ? 1 : 0), 0) / (covered.length / 4);
    expect([share > 0.5, share < 0.98]).toEqual([true, true]); // most of it is covered, and not all
    await press("Show one more part");
    expect(await button("Send").isEnabled()).toBe(false);
    await draw([0.05, 0.05], [0.4, 0.4]);
    const framed = await shown();
    expect(framed.equals(covered)).toBe(false);
    await press("Show one more part");
    await page.getByText("Draw another in the place of the part that is there, or keep that one, before you send.").waitFor();
    expect(await button("Send").isEnabled()).toBe(false);
    await press("Keep the part that is there");
    expect((await shown()).equals(framed)).toBe(true);
    await draw([0.1, 0.1], [0.2, 0.2]);
    const sent = await shown();
    expect(sent.equals(framed)).toBe(false);
    expect(withPictures()).toEqual([]);
    await press("Send");
    await says(SENT);
    expect(withPictures()).toEqual(["POST /feedback/picture"]);
    const { bytes, path } = front.asked.find(({ what }) => what === "POST /feedback/picture")!;
    expect([path, (await inFile(bytes)).equals(sent)]).toEqual(["/feedback/picture", true]);
    const [{ png, ...size }, ...more] = await pictures();
    expect([size, more, (await inFile(png)).equals(sent)]).toEqual([{ width: 2560, height: 1440 }, [], true]);
    expect(front.asked.filter((one) => holdsFor(BODIES, one)).map(({ what }) => what)).toEqual([]);
    expect(await canvas().count()).toBe(0);
    expect((await whatISent())[0]).toMatch(/ · Problem · Received · with a picture\s+The third row is wrong/);
    await page.getByText("A report has one picture. Once that is deleted or left out, this report takes no other.").waitFor();
    await press("Delete the picture");
    await expect.poll(() => page.getByText("with a picture").count()).toBe(0);
    expect([await pictures(), (await rows()).length]).toEqual([[], 1]);
  }, 120_000);

  it("is gone on another page and after a reload, and leaves the browser in no way unless it is sent; the words stay, and so do delay and sound", async () => {
    await readsTheGame();
    await take();
    await canvas().waitFor();
    await toProfile();
    await toFeedback();
    expect([await canvas().count(), await field(PROBLEM).inputValue()]).toEqual([0, "The third row is wrong"]);
    await press("Add a picture");
    await page.getByLabel("Seconds until it is taken", { exact: true }).fill("3");
    await page.getByLabel("Play a sound when it is taken", { exact: true }).uncheck();
    for (const label of ["Seconds until it is taken", "Play a sound when it is taken"]) await page.getByLabel(label, { exact: true }).press("Enter");
    expect(front.asked.filter(({ what }) => what === "POST /feedback")).toEqual([]);
    await press("Take the picture");
    await page.getByRole("timer").waitFor();
    await press("Cancel");
    await press("Take the picture");
    await canvas().waitFor();
    await press("Leave the picture out");
    await says(/^The picture is left out\./);
    expect(withPictures()).toEqual([]);
    for (const { bytes } of front.asked) expect(bytes.length).toBeLessThan(10_000);
    await page.reload();
    await toFeedback();
    await press("Add a picture");
    expect([await page.getByLabel("Seconds until it is taken", { exact: true }).inputValue(), await page.getByLabel("Play a sound when it is taken", { exact: true }).isChecked()]).toEqual(["3", false]);
    await press("Take the picture");
    await says("To add a picture, share the game first. You can send the report without one.");
  }, 120_000);

  it("is gone when the page is covered after a sleep, since another account can be signed in by then", async () => {
    await readsTheGame();
    await take();
    await canvas().waitFor();
    const turn = (state: string) => page.evaluate((state) => {
      Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, state);
    await page.clock.install();
    await turn("hidden");
    await page.clock.setSystemTime(Date.now() + 8 * 60 * 60 * 1000); // no timer of the page runs, as when the computer slept
    expect(await canvas().count()).toBe(1);
    await turn("visible");
    await expect.poll(() => canvas().count()).toBe(0);
    await button("Add a picture").waitFor();
    expect([await field(PROBLEM).inputValue(), withPictures()]).toEqual(["The third row is wrong", []]);
  }, 120_000);

  it("is not taken of a whole screen or a tab, nor when the share ends during the countdown, and the page says why", async () => {
    /** Shares it so, and waits until LeafPeek has seen the game. Before Start another window can be chosen. */
    const shares = async (surface: "monitor" | "browser" | "window" | undefined, name: string) => {
      await set(page, { surface });
      await page.evaluate(() => { location.hash = "#/"; });
      await press(name);
      await expect.poll(() => button("Start").isEnabled(), { timeout: LIMIT }).toBe(true);
    };
    for (const [index, surface] of (["monitor", "browser", undefined] as const).entries()) {
      await shares(surface, index === 0 ? "Share the game" : "Choose another window");
      await toFeedback();
      await take();
      await says(/^A picture can be added only when you share the game's window alone\./);
      expect(await canvas().count()).toBe(0);
    }
    await shares("window", "Choose another window");
    await toFeedback();
    await take(30);
    await page.getByRole("timer").waitFor();
    await page.evaluate(() => window.stand.endShare());
    await says("Sharing has ended, so no picture was taken.");
  }, 120_000);
});

it("while the database is away the words stay and the list says so, and after its return it is saved once", async () => {
  await toFeedback();
  await field(PROBLEM).fill("It broke");
  await silent.stop();
  try {
    await press("Send");
    await says(NOT_SENT);
    expect(await field(PROBLEM).inputValue()).toBe("It broke");
    await toProfile();
    await press("Show it");
    await says("It could not be loaded. Try again in a minute.");
  } finally {
    await silent.start();
  }
  await toFeedback();
  await expect.poll(async () => { await press("Send"); await Promise.race([says(SENT), says(NOT_SENT)]); return page.getByText(SENT, { exact: true }).count(); }, { timeout: LIMIT }).toBe(1);
  expect(await rows()).toMatchObject([{ words: "It broke" }]);
  const ids = new Set(forms("/feedback").map(({ id }) => id));
  expect(ids.size).toBe(1);
}, 60_000);
