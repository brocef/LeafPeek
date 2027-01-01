// Deleting the account, and what this browser keeps, with the buttons that the player presses. What is kept is put there by the test; share.test.ts does the same with the real reader.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { partOf } from "../../shared/part.ts";
import { Between } from "../between.ts";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";
import { ONLY_NOW } from "../visitor.ts";
import { expire, hearsNews, namesOfCookies, ourCookies, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const SIGN_IN = "https://play.example/sign-in";
const DONE = "Your account is deleted, and so is what LeafPeek kept in this browser.";
const NO_ANSWER = /^LeafPeek got no answer, and does not know whether your account is deleted\. Try again in a minute\. What it keeps in this browser is untouched\. Your account number is [0-9a-f-]{36}\.$/;
const PERHAPS = /^You are signed out\. We could not find out whether your account was deleted\. /;
const NOTHING = "LeafPeek keeps nothing in this browser now.";
const ELSEWHERE = "Another tab of LeafPeek still uses the data. Close it.";
/** Of somebody else who used this browser. */
const OTHER = partOf("discord:1");

const between = new Between();
let database: Database;
let accounts: Database; // the sign-in program's
let server: Server;
let front: Front;
let browser: Browser;
let context: BrowserContext;
let page: Page;
let part: string;

beforeAll(async () => {
  await between.open();
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address, { SUPABASE_URL: between.address, SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, LEAFPEEK_READER_VERSION: "v1" }); // no file of it: nothing is shared here
  front = new Front(Number(new URL(server.address).port), server.discord);
  browser = await startChromium(NAMES, await front.open(), front.key);
});
afterAll(async () => {
  await browser?.close();
  await front?.[Symbol.asyncDispose]();
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
  await between.close();
});
beforeEach(async () => {
  between.instead = () => undefined;
  server.discord.player = newPlayer();
  part = partOf(`discord:${server.discord.player.id}`);
  context = await browser.newContext();
  context.setDefaultTimeout(20_000);
  page = await context.newPage();
  await signIn();
  await keeps(part, 3_400_000);
  await keeps(OTHER, 2_000_000);
});
afterEach(() => context.close());

const button = (name: string, on = page) => on.getByRole("button", { name, exact: true });
const press = (name: string) => button(name).click();
const says = (sentence: string | RegExp, on = page) => on.getByText(sentence, { exact: true }).waitFor();
const profile = async () => { await page.goto(`${HOME}#/profile`); await page.getByRole("heading", { level: 1, name: "Profile", exact: true }).waitFor(); };

async function signIn(): Promise<void> {
  await page.goto(HOME);
  await press("Sign in with Discord");
  await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
  await page.getByRole("navigation").getByRole("link", { name: server.discord.player.global_name, exact: true }).waitFor();
}
/** Puts there what a reader keeps for one player: a file of this size and the list, in both copies, and the mark. */
const keeps = (part: string, size: number) => page.evaluate(async ([part, size]) => {
  const { storageBuckets } = navigator as unknown as { storageBuckets: { open(name: string): Promise<{ indexedDB: IDBFactory }> } };
  const bucket = await storageBuckets.open("leafpeek-second");
  for (const browsers of [indexedDB, bucket.indexedDB]) {
    const opening = browsers.open(`leafpeek:${part}`, 1);
    opening.onupgradeneeded = () => opening.result.createObjectStore("files");
    await new Promise((done, fail) => { opening.onsuccess = done; opening.onerror = fail; });
    const change = opening.result.transaction("files", "readwrite");
    change.objectStore("files").put(new Uint8Array(size), "a");
    change.objectStore("files").put({ format: 1, savedAt: 1, count: 1, files: new Map([["a", size]]) }, "/list");
    await new Promise((done) => { change.oncomplete = done; });
    opening.result.close();
  }
  localStorage.setItem(`leafpeek-kept-${part}`, "yes");
}, [part, size] as const);
/** The parts that this browser holds something of: by the databases, which must be the same in both storages, and by the marks. */
const kept = (on = page) => on.evaluate(async () => {
  const { storageBuckets } = navigator as unknown as { storageBuckets: { open(name: string): Promise<{ indexedDB: IDBFactory }> } };
  const bucket = await storageBuckets.open("leafpeek-second");
  const [one, two] = await Promise.all([indexedDB, bucket.indexedDB].map(async (browsers) => (await browsers.databases()).map(({ name }) => name!.replace("leafpeek:", "")).sort()));
  if (one.join() !== two.join()) throw new Error(`the first storage holds ${one.join()}, and the second ${two.join()}`);
  return [one, Object.keys(localStorage).map((name) => name.replace("leafpeek-kept-", "")).sort()];
});
/** Puts the overlay's key there, which belongs to the browser and to no player. */
const joinsOverlay = () => page.evaluate(() => localStorage.setItem("leafpeek-overlay", JSON.stringify({ key: "k".repeat(43), asks: true })));
const both = () => [part, OTHER].sort();
const isThere = async () => (await accounts.ask("select from auth.identities where provider_id = $1", [server.discord.player.id])).length === 1;
/** Another tab that has a part's data open and does not let them go. */
async function hangs(part: string): Promise<Page> {
  const other = await context.newPage();
  await other.goto(`${HOME}privacy`);
  await other.evaluate(async (part) => {
    const opening = indexedDB.open(`leafpeek:${part}`);
    await new Promise((done) => { opening.onsuccess = done; });
    (window as unknown as { held: IDBDatabase }).held = opening.result;
  }, part);
  return other;
}

describe("the account", () => {
  it("goes with this player's data, the overlay's key and the cookies, and the sign-in page says so", async () => {
    await joinsOverlay();
    await profile();
    const [{ id }] = await accounts.ask("select user_id as id from auth.identities where provider_id = $1", [server.discord.player.id]);
    await says(id); // the account number, for whoever writes to us
    expect(await page.getByRole("link", { name: "Privacy Policy", exact: true }).getAttribute("href")).toBe("/privacy");
    await press("Delete my account");
    await press("Delete everything");
    await page.waitForURL(`${SIGN_IN}?problem=deleted`);
    await says(DONE);
    expect(await page.getByRole("alert").filter({ hasText: /\S/ }).count()).toBe(0); // it is no warning
    expect([await kept(), await isThere(), await namesOfCookies(context)]).toEqual([[[OTHER], [OTHER]], false, ONLY_NOW]);
  });

  it("stays with everything when the player keeps it, presses Escape or leaves", async () => {
    await profile();
    await press("Delete my account");
    await expect.poll(() => button("Keep my account").evaluate((one) => one === document.activeElement)).toBe(true);
    await press("Keep my account");
    await press("Delete my account");
    await page.keyboard.press("Escape");
    await press("Delete my account");
    await page.evaluate(() => { location.hash = "#/settings"; });
    await page.getByRole("heading", { level: 1, name: "Settings", exact: true }).waitFor();
    await profile();
    await button("Delete my account").waitFor(); // and no question
    expect([await kept(), await isThere()]).toEqual([[both(), both()], true]);
  });

  it("is untouched while the sign-in is away, and so is this browser; a second press then deletes both", async () => {
    await profile();
    await press("Delete my account");
    between.instead = () => ({ status: 503, body: "{}" });
    const before = await ourCookies(context);
    await press("Delete everything");
    await says(NO_ANSWER);
    expect([await kept(), await isThere(), await ourCookies(context)]).toEqual([[both(), both()], true, before]);
    between.instead = () => undefined;
    await press("Delete everything");
    await page.waitForURL(`${SIGN_IN}?problem=deleted`);
    expect([await kept(), await isThere()]).toEqual([[[OTHER], [OTHER]], false]);
  });

  describe("when it was deleted and the answer was lost,", () => {
    beforeEach(async () => {
      await profile();
      await press("Delete my account");
      between.instead = async (path) => {
        if (!path.includes("/admin/users/")) return undefined;
        await accounts.ask("delete from auth.users u using auth.identities i where i.user_id = u.id and i.provider_id = $1", [server.discord.player.id]);
        return { status: 503, body: "{}" };
      };
      await press("Delete everything");
      await says(NO_ANSWER);
      expect(await isThere()).toBe(false);
      between.instead = () => undefined;
    });

    it("the page stays, whatever the news would say, and a second press ends it", async () => {
      await page.evaluate(() => dispatchEvent(new Event("online"))); // a page that follows the news would ask now, and leave
      await press("Delete everything");
      await page.waitForURL(`${SIGN_IN}?problem=deleted`);
      expect(await kept()).toEqual([[OTHER], [OTHER]]);
    });

    it.each(["the pass has run out before the second press", "the player leaves it at that"])("and %s, the sign-in page says that nobody knows, and nothing here is touched", async (how) => {
      if (how.startsWith("the pass")) {
        await expire(context);
        await press("Delete everything");
      } else {
        await expire(context);
        expect(await button("Keep my account").count()).toBe(0); // nobody can promise that now
        await press("Not now"); // the page follows the news again
        await page.evaluate(() => dispatchEvent(new Event("online"))).catch(() => undefined); // it may have gone to the sign-in page by itself already
      }
      // The answer to the press and the news can both send the page there, one a moment after the other. `waitForURL` fails when the second cuts off the first
      await expect.poll(() => page.url(), { timeout: 30_000 }).toBe(`${SIGN_IN}?problem=perhaps_deleted`);
      await says(PERHAPS);
      expect(await kept()).toEqual([both(), both()]);
    });
  });

  it("goes also when another tab holds on to the data: the page says so after 10 seconds, and is done when that one is closed", async () => {
    const other = await hangs(part);
    await profile();
    await press("Delete my account");
    await press("Delete everything");
    await says(`Your account is deleted. ${ELSEWHERE}`);
    expect(await isThere()).toBe(false);
    await other.close();
    await page.waitForURL(`${SIGN_IN}?problem=deleted`);
    expect(await kept()).toEqual([[OTHER], [OTHER]]);
  }, 60_000);

  it("leaves the data to the privacy page when the player closes the tab after the answer", async () => {
    const other = await hangs(part); // so that there is a time after it
    await profile();
    await press("Delete my account");
    const gone = page.waitForResponse("**/delete-account");
    await press("Delete everything");
    expect((await gone).status()).toBe(204);
    await page.close();
    await other.reload(); // signed out, and lets the data go
    await says(/^LeafPeek keeps data of 2 players in this browser, /, other); // the mark is there in any case; the data may have gone with the other tab's hold
    await button("Delete all of it", other).click();
    await button("Delete all of it", other).click();
    await says("It is deleted. LeafPeek keeps nothing in this browser now.", other);
    expect(await kept(other)).toEqual([[], []]);
  });
});

it("the data of this player alone, with the overlay's key, go also while the sign-in is away, and the account stays", async () => {
  await joinsOverlay();
  await profile();
  between.instead = () => ({ status: 503, body: "{}" });
  await press("Delete my data in this browser, and sign out");
  await says(/^This deletes what LeafPeek keeps for you in this browser \(3 MB\): /);
  await says("If you use the overlay on the game, you join it to this browser anew afterwards.");
  await press("Delete my data here");
  await page.waitForURL(`${SIGN_IN}**`);
  expect([await kept(), await isThere(), await namesOfCookies(context)]).toEqual([[[OTHER], [OTHER]], true, ONLY_NOW]);
});

describe("the privacy page", () => {
  it("says how much there is of all players, and deletes all of it, also signed out and a mark without data", async () => {
    await page.evaluate(() => localStorage.setItem("leafpeek-kept-gone", "yes"));
    await context.clearCookies();
    await page.goto(`${HOME}privacy`);
    await says("LeafPeek keeps data of 3 players in this browser, 5 MB in all.");
    await press("Delete all of it");
    await press("Keep it");
    await press("Delete all of it");
    await page.keyboard.press("Escape");
    expect((await kept())[0]).toEqual(both());
    await press("Delete all of it");
    await press("Delete all of it");
    await says("It is deleted. LeafPeek keeps nothing in this browser now.");
    expect([await kept(), await isThere()]).toEqual([[[], []], true]);
    await page.reload();
    await says(NOTHING);
  });

  it("takes the overlay's key along, also where no player's data are left, and an open page lets go of it", async () => {
    await joinsOverlay();
    const other = await context.newPage();
    await other.goto(`${HOME}#/overlay`);
    await says(/leafpeek-overlay --page https:\/\/play\.example$/, other);
    await page.goto(`${HOME}privacy`);
    await says("LeafPeek keeps the key of the overlay on the game in this browser.");
    await press("Delete all of it");
    await press("Delete all of it");
    await says("It is deleted. LeafPeek keeps nothing in this browser now.");
    await says(/leafpeek-overlay --page https:\/\/play\.example --join$/, other);
    await joinsOverlay();
    await page.reload();
    await says("LeafPeek keeps the key of the overlay on the game in this browser.");
    await press("Delete all of it");
    await press("Delete all of it");
    await says("It is deleted. LeafPeek keeps nothing in this browser now.");
    expect(await kept()).toEqual([[], []]);
  });

  it("waits for a tab that holds on to the data, and says so", async () => {
    const other = await hangs(OTHER);
    await page.goto(`${HOME}privacy`);
    await press("Delete all of it");
    await press("Delete all of it");
    await says(ELSEWHERE);
    await keeps(partOf("discord:2"), 1000); // meanwhile another player begins, in a tab of their own
    await other.close();
    await says("LeafPeek keeps data of 1 player in this browser, less than 1 MB.");
    await press("Delete all of it");
    await press("Delete all of it");
    await says("It is deleted. LeafPeek keeps nothing in this browser now.");
    expect(await kept()).toEqual([[], []]);
  }, 60_000);
});
