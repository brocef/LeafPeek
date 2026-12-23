// `npm run dev`, as a developer runs it: on http://localhost, with no https and nothing in front (the spec's section 11).
import { once } from "node:events";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { expect, it, onTestFinished } from "vitest";
import { emptyDatabase } from "../database.ts";
import { startDev } from "../dev.ts";
import { MadeUpDiscord } from "../discord.ts";
import { GOOD } from "../settings.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front } from "./front.ts";

it("migrates the database, and starts the app, in which a player signs in and out", async () => {
  await using database = await emptyDatabase();
  await using discord = await MadeUpDiscord.open();
  const { LEAFPEEK_ADDRESS: _, ...settings } = GOOD;
  const { program, port, home } = await startDev({ ...settings, LEAFPEEK_DATABASE: database.address, ...discord.variables },
    { "reader/v1/worker.js": "postMessage('it runs')" });
  await using _program = program;
  // Without its setting the route for names is not there: with the route there, the answer would be 500 or a session.
  expect((await fetch(`${home}/sign-in/name`, { method: "POST", headers: { origin: home }, body: new URLSearchParams({ name: "mallory" }), redirect: "manual" })).status).toBe(404);
  // The reader's files, from the folder `reader` beside the settings files, by the rules of shared/reader-files.ts.
  const file = await fetch(`${home}/reader/v1/worker.js`);
  expect(file.status).toBe(200);
  expect(await file.text()).toBe("postMessage('it runs')");
  expect(Object.fromEntries(file.headers)).toMatchObject({ "cache-control": "no-cache", "content-type": "text/javascript; charset=utf-8", "x-content-type-options": "nosniff",
    "content-security-policy": `default-src 'none'; script-src localhost:${port}/reader/v1/ 'wasm-unsafe-eval'; connect-src localhost:${port}/reader/v1/` });
  expect((await fetch(`${home}/reader/v1/worker.js`, { headers: { "if-none-match": file.headers.get("etag")! } })).status).toBe(304);
  for (const path of ["/reader/v1/nothing.js", "/reader/v1/", "/reader/v1/w%6frker.js"]) {
    const none = await fetch(`${home}${path}`);
    expect([none.status, none.headers.get("cache-control"), (await none.text()).length], path).toEqual([404, "no-store", 0]);
  }
  await using front = new Front(undefined, discord, home); // only for Discord's page
  const browser = await startChromium(["discord.com"], await front.open(), front.key);
  try {
    const page = await browser.newPage();
    await page.clock.install();
    await page.goto(`${home}/`);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await hearsNews(page, () => page.getByRole("link", { name: "Authorize" }).click());
    await page.getByRole("link", { name: discord.player.global_name, exact: true }).waitFor();
    // The page learns the version of the files that are there. In a folder that was given nothing else is made.
    expect(await page.content()).toContain('\\"reader\\":\\"v1\\"');
    expect(program.output).not.toMatch(/download|reader could not be made|files, \d+ MB/);
    expect(await page.evaluate(() => new Promise((resolve) => { new Worker("/reader/v1/worker.js").onmessage = ({ data }) => resolve(data); }))).toBe("it runs");
    await database.ask("delete from sign_in_sessions");
    await fiveMinutes(page);
    await page.waitForURL(`${home}/sign-in`);
  } finally {
    await browser.close();
  }
  await program.stop();
  expect(await program.ended).toBe(process.platform === "win32" ? null : 0); // Windows has no SIGTERM: a stop there ends it by force
  // In development React begins what a page does twice, so the first question of each page is given up at once. That is no error.
  expect(program.output).not.toMatch(/aborted|uncaught/i);
  // Next.js prints every request here, but not the one with Discord's code.
  expect(program.output).toContain("POST /sign-in/start");
  expect([...discord.secrets].filter((secret) => program.output.includes(secret))).toEqual([]);
  await expect(fetch(`http://localhost:${port}/health`)).rejects.toThrow();
}, 60_000);

it("with its setting on in this computer's own file, one signs in by typing a name, with no Discord", async () => {
  await using database = await emptyDatabase();
  const { program, home } = await startDev({}, {
    ".env.development.local": `LEAFPEEK_SECRET=${GOOD.LEAFPEEK_SECRET}\nLEAFPEEK_NAME_SIGN_IN=yes\nLEAFPEEK_DATABASE=\nDISCORD_CLIENT_ID=\nDISCORD_CLIENT_SECRET=\n`,
    ".env.development": `LEAFPEEK_DATABASE=${database.address}\nLEAFPEEK_SECRET=of-the-tracked-file\n`,
  });
  await using _program = program;
  const browser = await startChromium([], 9); // no name but localhost leads anywhere
  try {
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.goto(`${home}/`);
    await page.getByText("Only for local use, on your own computer.").waitFor();
    expect(await page.locator("main").getByRole("button").allTextContents()).toEqual(["Sign in with this name"]);
    await page.getByLabel("Name").fill("Alex");
    await hearsNews(page, () => page.getByRole("button", { name: "Sign in with this name" }).click());
    await page.getByRole("link", { name: "alex", exact: true }).click();
    await page.getByText("A name, for local use", { exact: true }).waitFor();

    // A page of another origin, with the form that it would send.
    const elsewhere = createServer((_, to) => to.writeHead(200, { "content-type": "text/html" }).end("<!doctype html>")).listen(0, "localhost");
    onTestFinished(() => void elsewhere.close().closeAllConnections());
    await once(elsewhere, "listening");
    const other = await context.newPage();
    await other.goto(`http://localhost:${(elsewhere.address() as AddressInfo).port}/`);
    await other.setContent(`<form method="post" action="${home}/sign-in/name"><input name="name" value="mallory"><button>Win a prize</button></form>`);
    const [answer] = await Promise.all([other.waitForResponse("**/sign-in/name"), other.getByRole("button").click()]);
    expect(answer.status()).toBe(403);

    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await page.waitForURL(`${home}/sign-in`);
    expect((await database.ask("select name from accounts"))).toEqual([{ name: "alex" }]);
  } finally {
    await browser.close();
  }
}, 60_000);
