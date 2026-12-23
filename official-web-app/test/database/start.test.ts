// What the container runs, without a container: the migration step, then Next.js, with which it ends (the spec's section 9).
import { once } from "node:events";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, expect, inject, it } from "vitest";
import { latestIn } from "../../shared/reader-files.ts";
import { versionOf } from "../../shared/version.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { MadeUpDiscord } from "../discord.ts";
import { needsSigterm, runTied, type Program } from "../program.ts";
import { GOOD } from "../settings.ts";
import { Visitor } from "../visitor.ts";

let database: Database;
beforeAll(async () => { database = await emptyDatabase(); });
afterAll(async () => { await database?.[Symbol.asyncDispose](); });

function start(changes: Record<string, string> = {}): Program {
  return runTied("container/start.ts", { ...GOOD, LEAFPEEK_DATABASE: database.address, SUPABASE_URL: inject("auth"), ...changes }, "0");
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
  await visitor.signIn(new MadeUpDiscord(inject("auth")));
  const { html } = await visitor.go("/");
  expect(html).toContain(`\\"version\\":\\"${version}\\"`);
  expect(html).toContain(`\\"reader\\":${JSON.stringify(latestIn(reader) ?? null).replaceAll('"', '\\"')}`);
  expect((await visitor.go("/news", { method: "POST" })).news?.version).toBe(version);
});

it("starts nothing when a setting is wrong", async () => {
  await using program = start({ SUPABASE_URL: "letters" });
  expect(await program.ended).toBe(2);
  expect(program.output).toMatch(/^SUPABASE_URL must be your project's address/m);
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

it("a request that waits for the sign-in program does not hold up a stop", async (test) => {
  needsSigterm(test);
  const silent = createServer().listen(0, "127.0.0.1");
  await once(silent, "listening");
  try {
    await using program = start({ SUPABASE_URL: `http://localhost:${(silent.address() as AddressInfo).port}` });
    const address = await started(program);
    const next = await nextOf(program);
    const visitor = new Visitor(address);
    visitor.session = { access_token: "a.b.c", refresh_token: "none", expires_at: Date.now(), user: { id: "nobody" } };
    const asked = once(silent, "request");
    const answer = visitor.go("/news", { method: "POST" }).then(() => "answered", () => "cut");
    await asked;
    const began = performance.now();
    program.signal("SIGTERM");
    expect(await program.ended).toBe(0);
    expect(performance.now() - began).toBeLessThan(9_000); // Docker's own limit is 10 seconds, and the database stops after this
    expect(await answer).toBe("cut");
    expect(isThere(next)).toBe(false);
  } finally {
    silent.close().closeAllConnections();
  }
});
