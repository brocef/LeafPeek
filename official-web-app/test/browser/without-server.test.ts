// An open page while the site cannot be reached: every page opens, nothing is asked but the news, and all is well by itself once the site is
// back. Next.js and the way to Postgres are stopped, and started again.
import type { Page } from "@playwright/test";
import { expect, it } from "vitest";
import { serverDatabase } from "../database.ts";
import { Server } from "../server.ts";
import { Silent } from "../silent.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
/** Names of pages and plugins, which no request may hold. */
const SECRET = /settings|plugin|profile|overview|made_up_name|#\//i;

it("every page opens for the first time, by click, Back and Forward, and the page needs no reload when the site is back", async () => {
  await using database = await serverDatabase();
  await using silent = await Silent.before(database.address);
  await using server = await Server.start(silent.address);
  await using front = new Front(Number(new URL(server.address).port), server.discord);
  const browser = await startChromium(NAMES, await front.open(), front.key);
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(10_000);
    await page.clock.install();
    const name = server.discord.player.global_name;
    const nav = page.getByRole("navigation");
    const press = (text: string) => () => nav.getByRole("link", { name: text, exact: true }).click();
    const goTo = (hash: string) => () => page.evaluate((to) => { location.hash = to; }, hash); // no link leads there while no game is shared
    const shows = (heading: string) => page.getByRole("heading", { level: 1, name: heading, exact: true }).waitFor();
    const at = () => new URL(page.url()).hash;

    await page.goto(HOME);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await page.getByRole("link", { name: "Authorize" }).click();
    await shows("Overview");
    await press("Overview")();
    await expect.poll(at).toBe("#/");
    await hearsNews(page, () => page.reload()); // so the entry before this one was made by another load of the page
    await shows("Overview");
    await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew

    await Promise.all([server.next.stop(), silent.stop()]);
    front.asked.length = 0;
    await fiveMinutes(page);

    const steps: [string, string, () => Promise<unknown>][] = [
      ["#/settings", "Settings", press("Settings")],
      ["#/profile", "Profile", press(name)],
      ["#/settings/core", "Settings", goTo("#/settings/core")],
      ["#/plugin/made_up_name", "Plugins", goTo("#/plugin/made_up_name")],
    ];
    const isAt = async (hash: string, heading: string) => {
      await expect.poll(at).toBe(hash);
      await shows(heading);
      await nav.getByText(name, { exact: true }).waitFor();
    };
    for (const [hash, heading, go] of steps) {
      await go();
      await isAt(hash, heading);
    }
    for (const [hash, heading] of [...steps.slice(0, -1).reverse(), ["#/", "Overview"], ["", "Overview"]] as const) {
      await page.goBack();
      await isAt(hash, heading);
    }
    for (const [hash, heading] of [["#/", "Overview"], ...steps] as const) {
      await page.goForward();
      await isAt(hash, heading);
    }
    // Five at once, as when somebody presses quickly.
    await page.evaluate(() => { for (let press = 0; press < 5; press += 1) history.back(); });
    await isAt("", "Overview");
    await page.evaluate(() => { for (let press = 0; press < 5; press += 1) history.forward(); });
    await isAt("#/plugin/made_up_name", "Plugins");
    await expect.poll(() => front.asked.length).toBeGreaterThan(0); // it tries again all the while
    const asked = () => [...new Set(front.asked.map(({ what }) => what))];
    expect(asked()).toEqual(["POST /news"]);

    await silent.start();
    await using back = await Server.start(silent.address);
    front.port = Number(new URL(back.address).port);
    await hearsNews(page, () => page.clock.fastForward("01:00")); // the longest wait between two tries
    expect(await page.evaluate(() => document.documentElement.dataset.same)).toBe("yes");
    await isAt("#/plugin/made_up_name", "Plugins");
    expect(asked()).toEqual(["POST /news"]);
    expect(front.asked.filter(({ whole }) => SECRET.test(whole))).toEqual([]);
  } finally {
    await browser.close();
  }
}, 90_000);
