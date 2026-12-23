// `npm run dev`, as a developer runs it: on http://localhost, with no https and nothing in front (the spec's section 11).
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { connect, type AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, inject, it, onTestFinished } from "vitest";
import { emptyDatabase, signInDatabase } from "../database.ts";
import { startDev } from "../dev.ts";
import { MadeUpDiscord } from "../discord.ts";
import { needsSigterm, runFile } from "../program.ts";
import { BESIDE, DEVELOPMENT_KEY } from "../settings.ts";
import { nameOn, Visitor } from "../visitor.ts";
import { fiveMinutes, hearsNews, startChromium } from "./chromium.ts";
import { Front } from "./front.ts";

it("migrates the database, and starts the app, in which a player signs in and out", async () => {
  await using database = await emptyDatabase();
  await using accounts = signInDatabase();
  const discord = new MadeUpDiscord(inject("auth"));
  const { DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET } = BESIDE;
  const { program, port, home } = await startDev({ LEAFPEEK_DATABASE: database.address, SUPABASE_URL: inject("auth"), SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET },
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
  await using front = new Front(undefined, discord); // only for Discord's page and the sign-in program's address
  const browser = await startChromium(["discord.com", "play.example"], await front.open(), front.key);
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
    await accounts.ask("delete from auth.sessions s using auth.identities i where i.user_id = s.user_id and i.provider_id = $1", [discord.player.id]);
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
    ".env.development.local": `LEAFPEEK_NAME_SIGN_IN=yes\nLEAFPEEK_DATABASE=\nSUPABASE_URL=${inject("auth")}\nDISCORD_CLIENT_ID=\nDISCORD_CLIENT_SECRET=\n`,
    ".env.development": `LEAFPEEK_DATABASE=${database.address}\nSUPABASE_URL=of-the-tracked-file\nSUPABASE_SECRET_KEY=${DEVELOPMENT_KEY}\n`,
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
    await using accounts = signInDatabase();
    expect(await accounts.ask("select email from auth.users where email like '%@name.invalid'")).toEqual([{ email: "alex@name.invalid" }]);
  } finally {
    await browser.close();
  }
}, 60_000);

it("with only its setting filled in, as the README says, it starts a database and a sign-in program of its own, and stops both at its end", async (test) => {
  needsSigterm(test);
  const taken = (port: number) => new Promise<boolean>((resolve) => {
    const socket = connect(port, "127.0.0.1").on("connect", () => { socket.destroy(); resolve(true); }).on("error", () => resolve(false));
  });
  test.skip(await taken(54329) || await taken(9999), "`npm run dev` runs on this computer already: it has the ports 54329 and 9999");
  const { DOCKER_HOST, DOCKER_CONFIG } = process.env;
  const name = `leafpeek-test-${randomBytes(6).toString("hex")}`; // else it would be the developer's own database
  const keeper = runFile("test/container/keep.ts", { DOCKER_HOST }, name, mkdtempSync(join(tmpdir(), "leafpeek-test-")));
  const running = () => execFileSync("docker", ["ps", "--filter", `label=com.docker.compose.project=${name}`, "--format", "{{.Names}}"], { encoding: "utf8" }).trim().split("\n").sort();
  try {
    const { program, home } = await startDev({ COMPOSE_PROJECT_NAME: name, ...(DOCKER_HOST && { DOCKER_HOST }), ...(DOCKER_CONFIG && { DOCKER_CONFIG }) }, {
      ".env.development.local": "LEAFPEEK_NAME_SIGN_IN=yes\n", ".env.development": readFileSync(new URL("../../.env.development", import.meta.url), "utf8"),
    });
    await using _program = program;
    expect(running()).toEqual([`${name}-auth-1`, `${name}-database-1`]);
    const visitor = new Visitor(home, home, fetch, true);
    await visitor.go("/sign-in/name", { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: "name=ann" });
    expect(nameOn(await visitor.go("/"))).toBe("ann");
    program.signal("SIGTERM");
    expect(await program.ended).toBe(0);
    expect(running()).toEqual([""]);
  } finally {
    await keeper.endInput();
  }
}, 120_000);
