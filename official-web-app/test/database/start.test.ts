// What the container runs, without a container: the migration step, then Next.js, with which it ends (the spec's section 9).
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, expect, it } from "vitest";
import { latestIn } from "../../shared/reader-files.ts";
import { versionOf } from "../../shared/version.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { MadeUpDiscord, nothing } from "../discord.ts";
import { needsSigterm, runTied, type Program } from "../program.ts";
import { GOOD } from "../settings.ts";
import { Visitor } from "../visitor.ts";

let database: Database;
let discord: MadeUpDiscord;
beforeAll(async () => {
  database = await emptyDatabase();
  discord = await MadeUpDiscord.open();
});
afterAll(async () => {
  await discord?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});

function start(changes: Record<string, string> = {}): Program {
  return runTied("container/start.ts", { ...GOOD, LEAFPEEK_DATABASE: database.address, ...discord.variables, ...changes }, "0");
}

/** Waits until Next.js is there; gives its address. */
async function started(program: Program): Promise<string> {
  await program.line(/Next\.js has started/);
  const [, port] = await program.line(/http:\/\/(?:localhost|\[::1\]|0\.0\.0\.0):(\d+)/);
  return `http://localhost:${port}`;
}

/** The process number of the Next.js that it runs. */
const nextOf = (program: Program): Promise<number> => program.started(/[\\/]bin[\\/]next$/);

function isThere(pid: number): boolean {
  try {
    return process.kill(pid, 0);
  } catch {
    return false;
  }
}

it("brings an empty database to this version's number, and starts Next.js", async () => {
  await using program = start();
  const next = await started(program);
  expect(program.output).toContain("migration applied migration=1");
  expect((await fetch(`${next}/health`)).status).toBe(200);
});

it("tells Next.js the versions of the build and of the reader, whatever the environment says", async () => {
  await using program = start({ LEAFPEEK_VERSION: "of-somebody", LEAFPEEK_READER_VERSION: "of-somebody" });
  const next = await started(program);
  const [build, reader] = [".next", "reader"].map((folder) => fileURLToPath(new URL(`../../${folder}`, import.meta.url))) as [string, string];
  const version = versionOf(build, reader);
  const visitor = new Visitor(next);
  await visitor.signIn(discord);
  const { html } = await visitor.go("/");
  expect(html).toContain(`\\"version\\":\\"${version}\\"`);
  expect(html).toContain(`\\"reader\\":${JSON.stringify(latestIn(reader) ?? null).replaceAll('"', '\\"')}`);
  expect((await visitor.go("/news", { method: "POST" })).news?.version).toBe(version);
});

it("starts nothing when a setting is wrong", async () => {
  await using program = start({ DISCORD_CLIENT_ID: "letters" });
  expect(await program.ended).toBe(2);
  expect(program.output).toMatch(/^DISCORD_CLIENT_ID must be 17 to 20 digits/m);
  expect(program.output).not.toContain("has started");
});

it.for([["SIGTERM", 143], ["SIGKILL", 1]] as const)("when Next.js ends by %s, this ends too, with code %d", async ([signal, code], test) => {
  if (signal === "SIGTERM") needsSigterm(test);
  await using program = start();
  await started(program);
  process.kill(await nextOf(program), signal);
  expect(await program.ended).toBe(code);
  expect(program.output).toContain("Next.js has ended, so everything stops");
});

it("a stop reaches Next.js", async (test) => {
  needsSigterm(test);
  await using program = start();
  await started(program);
  const next = await nextOf(program);
  program.signal("SIGTERM");
  expect(await program.ended).toBe(0);
  expect(isThere(next)).toBe(false);
  expect(program.output).not.toMatch(/by force|has ended/);
});

it("a sign-in that waits for Discord does not hold up a stop", async (test) => {
  needsSigterm(test);
  await using program = start();
  const address = await started(program);
  const next = await nextOf(program);
  const visitor = new Visitor(address);
  const back = discord.agree(await visitor.start());
  discord.token = nothing;
  try {
    const asked = discord.next("/api/oauth2/token");
    const answer = visitor.go(back).then(() => "answered", () => "cut");
    await asked;
    const began = performance.now();
    program.signal("SIGTERM");
    expect(await program.ended).toBe(0);
    expect(performance.now() - began).toBeLessThan(9_000); // Docker's own limit is 10 seconds, and the database stops after this
    expect(await answer).toBe("cut");
    expect(isThere(next)).toBe(false);
    expect(program.output).toContain("Next.js did not stop in time, and was ended by force");
  } finally {
    discord.token = undefined;
  }
});
