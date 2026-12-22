// `npm run dev`, as a developer runs it: both programs on http://localhost, with no https and nothing in front (the spec's section 11).
import { once } from "node:events";
import { createServer, type AddressInfo } from "node:net";
import { expect, it } from "vitest";
import { emptyDatabase } from "../database.ts";
import { MadeUpDiscord } from "../discord.ts";
import { runFile } from "../program.ts";
import { GOOD } from "../settings.ts";
import { connected, startChromium } from "./chromium.ts";
import { Front } from "./front.ts";

async function freePorts(): Promise<[string, string]> {
  const servers = [createServer(), createServer()].map((server) => server.listen(0, "localhost"));
  await Promise.all(servers.map((server) => once(server, "listening")));
  const ports = servers.map((server) => String((server.address() as AddressInfo).port));
  await Promise.all(servers.map((server) => { server.close(); return once(server, "close"); }));
  return ports as [string, string];
}

it("migrates the database, and starts both programs, in which a player signs in and out", async () => {
  await using database = await emptyDatabase();
  await using discord = await MadeUpDiscord.open();
  const ports = await freePorts();
  const { LEAFPEEK_ADDRESS: _, ...settings } = GOOD;
  const { NODE_OPTIONS, ...variables } = discord.variables;
  const end = `--import=${new URL("../end-with-test.mjs", import.meta.url)}`;
  await using program = runFile("scripts/dev.ts", { ...settings, LEAFPEEK_DATABASE: database.address, ...variables, NODE_OPTIONS: `${NODE_OPTIONS} ${end}` }, ...ports);
  await program.line(/the session program has started/);
  await program.line(/Next\.js has started/);

  const home = `http://localhost:${ports[0]}`;
  await using front = new Front({}, discord, home); // only for Discord's page
  const browser = await startChromium(["discord.com"], await front.open());
  try {
    const page = await browser.newPage({ ignoreHTTPSErrors: true });
    await page.goto(`${home}/`);
    await page.getByRole("button", { name: "Sign in with Discord" }).click();
    await connected(page, `ws://localhost:${ports[1]}/ws`, () => page.getByRole("link", { name: "Authorize" }).click());
    await page.getByText(`Signed in as ${discord.player.global_name}`).waitFor();
    await database.ask("delete from sign_in_sessions");
    await page.waitForURL(`${home}/sign-in`);
  } finally {
    await browser.close();
  }
  await program.stop();
  expect(await program.ended).toBe(0);
  for (const port of ports) await expect(fetch(`http://localhost:${port}/health`)).rejects.toThrow();
}, 60_000);
