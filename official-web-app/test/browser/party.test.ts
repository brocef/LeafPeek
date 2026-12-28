// A party of two players in real browsers, with LeafPeek's real reader: from the press to the numbers of the other, and each way out. Both play with the game at its normal size, where no map and no inventory
// reads, so they type their numbers.
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, inject, it } from "vitest";
import { READER } from "../../shared/which-reader.ts";
import { BODIES } from "../../scripts/site/firewall.ts";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { holdsFor } from "../firewall.ts";
import { makeRealReader, whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";
import { standIn } from "./canvas.ts";
import { hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const LIMIT = 30_000; // for the reader, which loads Python first, and for a question every 15 seconds
const WHAT_THEY_SEE = "Your party sees this name and how many of the quest's items you hold, until you leave or the party ends.";
const NORMAL_SIZE = /^The game draws its interface at normal size\. From a browser, LeafPeek then reads only the status bar/;

const skipped = whySkipped();
let folder: string;
let database: Database;
let server: Server;
let front: Front;
let browser: Browser;
let contexts: BrowserContext[];
/** The picture of canvas.ts without its minimap, so that no map reads, as in a real browser with the game at its normal size. */
let picture: string;
/** What any page wrote into its console, the reader's lines too. */
let lines: string[];

beforeAll(async () => {
  if (skipped) return;
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const version = makeRealReader(folder, READER, inject("readerInRust"));
  database = await serverDatabase();
  server = await Server.start(database.address, { LEAFPEEK_READER_VERSION: version });
  front = new Front(Number(new URL(server.address).port), server.discord);
  front.reader = folder;
  browser = await startChromium(NAMES, await front.open(), front.key);
  const page = await browser.newPage();
  picture = await page.evaluate(async (address) => {
    const game = new Image();
    game.src = address;
    await game.decode();
    const canvas = Object.assign(document.createElement("canvas"), { width: game.width, height: game.height }), pen = canvas.getContext("2d")!;
    pen.drawImage(game, 0, 0);
    pen.fillRect(0, 0, 320, 240);
    return canvas.toDataURL();
  }, `data:image/png;base64,${readFileSync(new URL("game.png", import.meta.url)).toString("base64")}`);
  await page.close();
}, 90_000);
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  if (folder) rmSync(folder, { recursive: true, force: true });
});
beforeEach(async (test) => {
  test.skip(skipped !== null, skipped ?? "");
  [contexts, lines] = [[], []];
  await database.ask("truncate parties, party_requests, party_requests_of_accounts cascade");
  front.asked.length = 0;
});
afterEach(async () => { for (const context of contexts ?? []) await context.close(); });

const press = (page: Page, name: string) => page.getByRole("button", { name, exact: true }).click();
const says = (page: Page, sentence: string | RegExp) => page.getByText(sentence, { exact: true }).first().waitFor();
const field = (page: Page, label: string) => page.getByRole("textbox", { name: label, exact: true });
const goTo = (page: Page, hash: string) => page.evaluate((to) => { location.hash = to; }, hash);
const strip = (page: Page) => page.getByRole("region", { name: "Your party", exact: true });
/** The members as Party Quester draws them on its page: each row as its cells. */
const table = (page: Page) => page.getByRole("table").first().getByRole("row").evaluateAll((rows) => rows.map((row) => [...row.querySelectorAll("th, td")].map((cell) => (cell as HTMLElement).innerText.trim())));
/** A number comes after at most two questions, one of each page, so after up to 30 seconds and the time that both take. */
const seen = (page: Page) => expect.poll(() => table(page).catch(() => []), { timeout: 2 * LIMIT });
const members = async () => (await database.ask("select name from party_members order by joined_at")).map(({ name }) => name);

/** Somebody new who reads the game, on Party Quester's page. */
async function player(): Promise<Page> {
  server.discord.player = newPlayer();
  const context = await browser.newContext();
  contexts.push(context);
  context.setDefaultTimeout(LIMIT);
  await standIn(context, { shows: "normal", pictures: [picture] });
  const page = await context.newPage();
  page.on("console", (message) => lines.push(message.text()));
  await page.goto(HOME);
  await press(page, "Sign in with Discord");
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await press(page, "Share the game");
  await expect.poll(() => page.getByRole("button", { name: "Start", exact: true }).isEnabled(), { timeout: LIMIT }).toBe(true);
  await press(page, "Start");
  await goTo(page, "#/plugin/party_quester");
  await says(page, WHAT_THEY_SEE);
  return page;
}
async function holds(page: Page, item: string, count: string): Promise<void> {
  const typed = page.getByPlaceholder(`How many you hold: ${item}`);
  await typed.fill(count);
  await typed.press("Enter");
  await says(page, new RegExp(`^${item}: ${count}, typed`));
}
/** Makes a party, and gives its code as it is shown. */
async function make(page: Page, name: string): Promise<string> {
  await field(page, "Your name for the party").fill(name);
  await press(page, "Make a party");
  const code = page.getByText(/^[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$/);
  await code.waitFor();
  return code.innerText();
}
async function joinIt(page: Page, code: string, name: string): Promise<void> {
  await field(page, "Your name for the party").fill(name);
  await field(page, "The party's code").fill(code);
  await press(page, "Join");
}

it("two players see each other's name and numbers on Party Quester's page, and the site, its logs and the browser keep nothing else of it", async () => {
  const [ann, ben] = [await player(), await player()];
  await says(ann, NORMAL_SIZE);
  for (const item of ["Glowing Dust", "Coupon", "Pass"]) await ann.getByPlaceholder(`How many you hold: ${item}`).waitFor();
  await holds(ann, "Glowing Dust", "12");
  await holds(ben, "Glowing Dust", "9");
  const before = front.asked.filter(({ path }) => path.startsWith("/party"));
  expect(before.map(({ what, body }) => [what, body])).toEqual(Array(2).fill(["POST /party", expect.stringMatching(/^account=[0-9a-f-]{36}$/)]));

  const code = await make(ann, "MARKER Ann");
  await joinIt(ben, code.toLowerCase(), "MARKER <b>B\u202Een</b>");
  await seen(ben).toEqual([["Member", "Glowing Dust", "Coupon", "Pass"], ["MARKER Ann", expect.stringMatching(/^12, typed /), "no number yet", "no number yet"], ["MARKER <b>Ben</b>", expect.stringMatching(/^9, typed /), "no number yet", "no number yet"]]);
  await seen(ann).toMatchObject([{}, ["MARKER Ann", expect.stringMatching(/^12, typed /), {}, {}], ["MARKER <b>Ben</b>", expect.stringMatching(/^9, typed /), {}, {}]]);
  await says(ann, /^Total Glowing Dust: 21/);
  await says(ann, /as each player's LeafPeek says/);
  await strip(ann).getByText(/^In a party of 2\. It ends in \d+ minutes\.$/).waitFor();

  await ben.getByRole("button", { name: "I have none", exact: true }).first().click(); // of the dust
  await seen(ann).toMatchObject([{}, {}, ["MARKER <b>Ben</b>", expect.stringMatching(/^0, typed /), {}, {}]]);

  const asked = front.asked.filter(({ path }) => path.startsWith("/party"));
  const fields = new Set(asked.flatMap(({ body }) => [...new URLSearchParams(body).keys()]));
  expect([...fields].sort()).toEqual(["account", "code", "counts", "name"]);
  expect(front.asked.filter(({ path, headers }) => `${path} ${headers.referer}`.includes(code.slice(0, 4)))).toEqual([]);
  expect(asked.filter((one) => holdsFor(BODIES, one))).toEqual([]);
  expect(server.leaks()).toEqual([]);
  expect(lines.filter((line) => line.includes("MARKER") || line.includes(code.slice(0, 4)))).toEqual([]);

  // Nothing of it is in what the browser keeps, once LeafPeek has saved.
  await goTo(ben, "#/profile");
  await press(ben, "Sign out");
  await ben.getByRole("button", { name: "Sign in with Discord", exact: true }).waitFor();
  expect(await members()).toEqual(["MARKER Ann"]);
  const kept = await ben.evaluate(async () => {
    const found: string[] = [JSON.stringify({ ...localStorage }), JSON.stringify({ ...sessionStorage }), document.cookie];
    for (const { name } of await indexedDB.databases()) {
      const db = await new Promise<IDBDatabase>((settle) => { const open = indexedDB.open(name!); open.onsuccess = () => settle(open.result); });
      for (const store of db.objectStoreNames) {
        const all = await new Promise<unknown[]>((settle) => { const got = db.transaction(store).objectStore(store).getAll(); got.onsuccess = () => settle(got.result); });
        const text = (one: unknown): string => one instanceof Uint8Array || one instanceof ArrayBuffer ? new TextDecoder("latin1").decode(one) : one !== null && typeof one === "object" ? Object.values(one).map(text).join("\n") : String(one);
        found.push(...all.map(text));
      }
      db.close();
    }
    return found.join("\n");
  });
  expect(kept.length).toBeGreaterThan(100);
  expect(kept).not.toMatch(/MARKER/);
  expect(kept).not.toContain(code.replace("-", ""));
}, 180_000);

describe("the ways out", () => {
  it("Leave stands on every page, and takes the player and the party away at once", async () => {
    const page = await player();
    await make(page, "Ann");
    expect(await members()).toEqual(["Ann"]);
    for (const hash of ["#/", "#/settings", "#/profile"]) {
      await goTo(page, hash);
      await strip(page).getByRole("button", { name: "Leave the party", exact: true }).waitFor();
    }
    await press(page, "Leave the party");
    await strip(page).waitFor({ state: "hidden" });
    expect([await members(), (await database.ask("select from parties")).length]).toEqual([[], 0]);
  }, 90_000);

  it("Stop sharing leaves, and a share that ends by itself does not", async () => {
    const page = await player();
    await make(page, "Ann");
    await page.evaluate(() => window.stand.endShare());
    await strip(page).getByText("Your party gets no new numbers. Share again within 15 minutes, or you are taken out").waitFor();
    expect(await members()).toEqual(["Ann"]);
    await press(page, "Share again");
    await press(page, "Stop sharing");
    await expect.poll(members, { timeout: LIMIT }).toEqual([]);
    await strip(page).waitFor({ state: "hidden" });
  }, 90_000);

  /** Loads the page anew, which offers at once to leave, and shares the game as far as the check. */
  async function reloaded(page: Page): Promise<void> {
    await page.reload();
    await strip(page).getByText("You were in a party when this page was loaded. Share the game to see it, or leave it.", { exact: true }).waitFor();
    await strip(page).getByRole("button", { name: "Leave the party", exact: true }).waitFor();
    await press(page, "Share the game");
    await expect.poll(() => page.getByRole("button", { name: "Start", exact: true }).isEnabled(), { timeout: LIMIT }).toBe(true);
  }

  it("after a reload one can leave at once, and \"Stop sharing\" leaves before Start too", async () => {
    const page = await player();
    await make(page, "Ann");
    await reloaded(page);
    expect(await members()).toEqual(["Ann"]);
    await press(page, "Stop sharing");
    await expect.poll(members, { timeout: LIMIT }).toEqual([]);
    await strip(page).waitFor({ state: "hidden" });
    await press(page, "Share the game");
    await expect.poll(() => page.getByRole("button", { name: "Start", exact: true }).isEnabled(), { timeout: LIMIT }).toBe(true);
    await press(page, "Start");
    await make(page, "Ann");
    await page.reload();
    await strip(page).getByRole("button", { name: "Leave the party", exact: true }).click();
    await expect.poll(members, { timeout: LIMIT }).toEqual([]);
    await strip(page).waitFor({ state: "hidden" });
  }, 120_000);

  it("a page that is loaded anew finds the party at Start, without its code; the maker closes joining, and nobody gets in any more", async () => {
    const page = await player();
    const code = await make(page, "Ann");
    await reloaded(page);
    await press(page, "Start");
    await says(page, "This page does not know the party's code, and nobody else is in the party. If you have not told the code to anybody, leave the party and make a new one.");
    await press(page, "Close joining");
    await says(page, "Joining is closed.");
    const other = await player();
    await joinIt(other, code, "Ben");
    await says(other, "No party can be joined with this code. Check it, or ask for a new one");
    expect(await members()).toEqual(["Ann"]);
  }, 120_000);
});

it("with the budget used up the page says so to whoever wants a party, who can put it away, and the rest of the site goes on", async () => {
  await database.ask("insert into party_requests (day, requests) values ((now() at time zone 'utc')::date, 100000)");
  const page = await player();
  const asked = () => front.asked.filter(({ path }) => path.startsWith("/party")).length;
  await expect.poll(asked, { timeout: LIMIT }).toBe(1); // at Start, of which nothing is told
  await field(page, "Your name for the party").fill("Ann");
  await press(page, "Make a party");
  await strip(page).getByText(/^Party sharing has used up what this free site can give in 30 days\. Your own count goes on\./).waitFor();
  // Party Quester's page says it too, in a section above the fields. When that comes or goes, the library makes the fields below it anew, and what is just being typed there is lost
  const section = page.getByRole("button", { name: "Your party" });
  await section.waitFor();
  await press(page, "OK");
  await strip(page).waitFor({ state: "hidden" });
  await section.waitFor({ state: "hidden" });
  await holds(page, "Pass", "3");
  expect(asked()).toBe(2);
  await page.getByRole("link", { name: "Report a problem or suggest something", exact: true }).click();
  await press(page, "I have an idea");
  await field(page, "What should LeafPeek be able to do?").fill("more room");
  await press(page, "Send");
  await says(page, "Thank you. You can see in your profile what becomes of it.");
  await hearsNews(page, () => page.reload());
}, 90_000);
