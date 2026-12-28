// Makes the pictures of the site that the repository's README shows: `npm run pictures`, after `npm run build` (docs/development.md, "The README's pictures of the site"). It is no check of the
// app, so `test:full` leaves it out. The site is a build of this computer beside a made-up Discord, the player is a made-up one, and a canvas stands in for the game's window.
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, inject, it } from "vitest";
import { READER } from "../../shared/which-reader.ts";
import { set, standIn } from "../browser/canvas.ts";
import { hearsNews, startChromium } from "../browser/chromium.ts";
import { Front, NAMES } from "../browser/front.ts";
import { serverDatabase } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { makeRealReader, whySkipped } from "../real-reader.ts";
import { Server } from "../server.ts";

const HOME = "https://play.example/";
/** Two moments of a made-up game, 1280 × 720, with an invented seller, drawn from the repository's own pieces as canvas.ts's is: a shop is open, and in the second one EXP came in. */
const GAME = ["game-1.png", "game-2.png"].map((name) => `data:image/png;base64,${readFileSync(new URL(name, import.meta.url)).toString("base64")}`);
/** Where they go: LEAFPEEK_PICTURES names a folder to look at them first. */
const TO = process.env.LEAFPEEK_PICTURES || fileURLToPath(new URL("../../docs/pictures", import.meta.url));

it("makes the pictures", async () => {
  const lacking = whySkipped();
  if (lacking) throw new Error(lacking);
  mkdirSync(TO, { recursive: true });
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    const version = makeRealReader(join(folder, "reader"), READER, inject("readerInRust"));
    await using database = await serverDatabase();
    await using server = await Server.start(database.address, { LEAFPEEK_READER_VERSION: version });
    server.discord.player = newPlayer("Made-up player");
    await using front = new Front(Number(new URL(server.address).port), server.discord);
    const port = await front.open();
    front.reader = join(folder, "reader");
    const browser = await startChromium(NAMES, port, front.key);
    try {
      const context = await browser.newContext({ viewport: { width: 640, height: 400 }, deviceScaleFactor: 2, colorScheme: "dark" });
      context.setDefaultTimeout(30_000);
      await standIn(context, { pictures: GAME });
      const page = await context.newPage();
      const save = async (name: string) => {
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({ path: join(TO, `${name}.png`), animations: "disabled" });
      };

      await page.goto(HOME);
      const signIn = page.getByRole("button", { name: "Sign in with Discord", exact: true });
      await signIn.waitFor();
      await save("sign-in");

      await page.setViewportSize({ width: 1200, height: 1030 }); // the whole Overview
      await signIn.click();
      await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
      await page.getByRole("button", { name: "Share the game", exact: true }).click();
      const start = page.getByRole("button", { name: "Start", exact: true });
      await expect.poll(() => start.isEnabled(), { timeout: 30_000 }).toBe(true);
      await start.click();
      await page.getByRole("button", { name: "Start session", exact: true }).click();
      await page.getByRole("button", { name: "Pause", exact: true }).waitFor();
      await set(page, { picture: 1 });
      await page.getByRole("main").getByText("2,300", { exact: true }).waitFor(); // the EXP gained
      await page.getByRole("main").getByText("Mithril Ore").first().waitFor(); // from the shop in the picture
      await page.getByRole("navigation", { name: "LeafPeek", exact: true }).getByText(/^\d+ FPS$/).waitFor(); // the pictures read each second, under the version
      await page.evaluate(() => { scrollTo(0, 0); (document.activeElement as HTMLElement | null)?.blur(); });
      await save("reading");
    } finally {
      await browser.close();
    }
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}, 180_000);
