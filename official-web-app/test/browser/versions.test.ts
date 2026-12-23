// An open page while the site is brought to another version, and back again.
import { expect, it } from "vitest";
import { serverDatabase } from "../database.ts";
import { Server } from "../server.ts";
import { startSession } from "../session.ts";
import { connected, startChromium } from "./chromium.ts";
import { Front, NAMES } from "./front.ts";

const HOME = "https://play.example/";
const SOCKET = "wss://play.example/ws";
const OLD = { LEAFPEEK_VERSION: "aaaaaaaaaaaa" };
const NEW = { LEAFPEEK_VERSION: "bbbbbbbbbbbb" };

it("every page says that a new version is ready, and none is loaded anew; it goes after a reload, or when the old version is back", async () => {
  await using database = await serverDatabase();
  await using old = await Server.start(database.address, OLD);
  let session = await startSession(database.address, OLD);
  await using front = new Front({ next: Number(new URL(old.address).port), session: session.port }, old.discord);
  const browser = await startChromium(NAMES, await front.open(), front.key);
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(10_000);
    const sentence = page.getByRole("main").getByText("A new version of LeafPeek is ready. Reload when it suits you.", { exact: true });
    const change = async (version: Record<string, string>) => {
      await session.program.stop();
      await connected(page, SOCKET, async () => {
        session = await startSession(database.address, version);
        front.ports.session = session.port;
      }, 35_000);
    };
    const isSame = () => page.evaluate(() => document.documentElement.dataset.same);

    await page.goto(HOME);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await connected(page, SOCKET, () => page.getByRole("link", { name: "Authorize" }).click());
    await page.getByRole("heading", { level: 1, name: "Overview" }).waitFor();
    await page.evaluate(() => { document.documentElement.dataset.same = "yes"; }); // gone when the browser loads a page anew
    expect(await sentence.count()).toBe(0);

    await change(NEW);
    for (const [hash, heading] of [["#/", "Overview"], ["#/settings", "Settings"], ["#/settings/core", "Settings"], ["#/plugin/x", "Plugins"], ["#/profile", "Profile"]] as const) {
      await page.evaluate((to) => { location.hash = to; }, hash);
      await page.getByRole("heading", { level: 1, name: heading }).waitFor();
      await sentence.waitFor();
    }

    await change(OLD); // as when an update is taken back
    await sentence.waitFor({ state: "detached" });
    await change(NEW);
    await sentence.waitFor();
    expect(await isSame()).toBe("yes");

    await using next = await Server.start(database.address, NEW);
    front.ports.next = Number(new URL(next.address).port);
    const greeted = page.waitForEvent("websocket").then((socket) => socket.waitForEvent("framereceived"));
    await page.reload();
    expect(JSON.parse(String((await greeted).payload))).toMatchObject({ type: "welcome", version: NEW.LEAFPEEK_VERSION });
    await page.getByRole("heading", { level: 1, name: "Profile" }).waitFor();
    expect(await sentence.count()).toBe(0);
  } finally {
    await browser.close();
    await session.program.stop();
  }
}, 90_000);
