// An open page while the site is brought to another version, and back again.
import { expect, it } from "vitest";
import { readNews } from "../../shared/news.ts";
import { serverDatabase } from "../database.ts";
import { Server } from "../server.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const OLD = { LEAFPEEK_VERSION: "aaaaaaaaaaaa" };
const NEW = { LEAFPEEK_VERSION: "bbbbbbbbbbbb" };

it("every page says that a new version is ready, and none is loaded anew; it goes after a reload, or when the old version is back", async () => {
  await using database = await serverDatabase();
  await using old = await Server.start(database.address, OLD);
  await using later = await Server.start(database.address, NEW);
  const portOf = ({ address }: Server) => Number(new URL(address).port);
  await using front = new Front(portOf(old), old.discord);
  const browser = await startChromium(NAMES, await front.open(), front.key);
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(10_000);
    await page.clock.install();
    const sentence = page.getByRole("main").getByText("A new version of LeafPeek is ready. Reload when it suits you.", { exact: true });
    const change = async (server: Server) => {
      front.port = portOf(server);
      await fiveMinutes(page);
    };
    const isSame = () => page.evaluate(() => document.documentElement.dataset.same);

    await page.goto(HOME);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await page.getByRole("link", { name: "Authorize" }).click();
    await page.getByRole("heading", { level: 1, name: "Overview" }).waitFor();
    await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
    expect(await sentence.count()).toBe(0);

    await change(later);
    for (const [hash, heading] of [["#/", "Overview"], ["#/settings", "Settings"], ["#/settings/core", "Settings"], ["#/plugin/x", "Plugins"], ["#/profile", "Profile"]] as const) {
      await page.evaluate((to) => { location.hash = to; }, hash);
      await page.getByRole("heading", { level: 1, name: heading }).waitFor();
      await sentence.waitFor();
    }

    await change(old); // as when an update is taken back
    await sentence.waitFor({ state: "detached" });
    await change(later);
    await sentence.waitFor();
    expect(await isSame()).toBe("yes");

    expect(readNews(await hearsNews(page, () => page.reload()).then(async (answer) => ({ headers: new Headers(await answer.allHeaders()) })))?.version).toBe(NEW.LEAFPEEK_VERSION);
    await page.getByRole("heading", { level: 1, name: "Profile" }).waitFor();
    expect(await sentence.count()).toBe(0);
  } finally {
    await browser.close();
  }
}, 90_000);
