// What the container runs, without a container: the migration step, then both programs, which end together (the spec's section 9).
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { versionOf } from "../../shared/version.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { MadeUpDiscord, nothing } from "../discord.ts";
import { runFile, type Program } from "../program.ts";
import { open } from "../session.ts";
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
  const { NODE_OPTIONS, ...variables } = discord.variables;
  const endWithTest = `--import=${new URL("../end-with-test.mjs", import.meta.url)}`;
  return runFile("container/start.ts", { ...GOOD, LEAFPEEK_DATABASE: database.address, ...variables, NODE_OPTIONS: `${NODE_OPTIONS} ${endWithTest}`, ...changes },
    "0", "0");
}

type Both = { next: string; port: number };

/** Waits until both programs are there. */
async function started(program: Program): Promise<Both> {
  const [, port] = await program.line(/the session program has started port=(\d+)/);
  await program.line(/Next\.js has started/);
  const [, next] = await program.line(/http:\/\/(?:localhost|\[::1\]|0\.0\.0\.0):(\d+)/);
  return { next: `http://localhost:${next}`, port: Number(port) };
}

/** The two programs that it runs: their process numbers. */
function children(program: Program): Record<"next" | "session", number> {
  const lines = execFileSync("ps", ["-A", "-o", "pid=,ppid=,command="], { encoding: "utf8" }).split("\n").map((line) => line.trim().split(/\s+/))
    .filter(([, parent]) => Number(parent) === program.pid);
  const find = (named: RegExp) => Number(lines.find((line) => named.test(line.slice(2).join(" ")))![0]);
  return { next: find(/next/), session: find(/session\/main\.ts/) };
}

function isThere(pid: number): boolean {
  try {
    return process.kill(pid, 0);
  } catch {
    return false;
  }
}

it("brings an empty database to this version's number, and starts both programs", async () => {
  await using program = start();
  const { next } = await started(program);
  expect(program.output).toContain("migration applied migration=1");
  expect((await fetch(`${next}/health`)).status).toBe(200);
});

it("tells both programs the version of the build, whatever the environment says", async () => {
  await using program = start({ LEAFPEEK_VERSION: "of-somebody" });
  const { next, port } = await started(program);
  const version = versionOf(fileURLToPath(new URL("../../.next", import.meta.url)));
  const visitor = new Visitor(next);
  await visitor.signIn(discord);
  expect((await visitor.go("/")).html).toContain(`\\"version\\":\\"${version}\\"`);
  expect(JSON.parse(await (await open(port, visitor)).first)).toMatchObject({ type: "welcome", version });
});

it("starts nothing when a setting is wrong", async () => {
  await using program = start({ DISCORD_CLIENT_ID: "letters" });
  expect(await program.ended).toBe(2);
  expect(program.output).toMatch(/^DISCORD_CLIENT_ID must be 17 to 20 digits/m);
  expect(program.output).not.toContain("has started");
});

describe("when one program ends, the other is stopped", () => {
  it.each([
    ["next", "SIGTERM", 143, "session"],
    ["next", "SIGKILL", 1, "session"],
    ["session", "SIGTERM", 0, "next"],
    ["session", "SIGKILL", 1, "next"],
  ] as const)("%s by %s: the code is %d", async (which, signal, code, other) => {
    await using program = start();
    await started(program);
    const pids = children(program);
    process.kill(pids[which], signal);
    expect(await program.ended).toBe(code);
    expect(isThere(pids[other])).toBe(false);
    expect(program.output).toContain(`${which === "next" ? "Next.js" : "the session program"} has ended, so everything stops`);
  });
});

it("a stop reaches both programs, and an open WebSocket is told", async () => {
  await using program = start();
  const { next, port } = await started(program);
  const pids = children(program);
  const visitor = new Visitor(next);
  await visitor.signIn(discord);
  const page = await open(port, visitor);
  program.signal("SIGTERM");
  expect((await page.closed).code).toBe(1001);
  expect(await program.ended).toBe(0);
  expect([isThere(pids.next), isThere(pids.session)]).toEqual([false, false]);
  expect(program.output).not.toContain("by force");
});

it("a sign-in that waits for Discord does not hold up a stop", async () => {
  await using program = start();
  const { next } = await started(program);
  const pids = children(program);
  const visitor = new Visitor(next);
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
    expect(isThere(pids.next)).toBe(false);
    expect(program.output).toContain("Next.js did not stop in time, and was ended by force");
  } finally {
    discord.token = undefined;
  }
});
