import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { NUMBER } from "../../shared/database.ts";
import { serverDatabase, type Database } from "../database.ts";
import { startPostgres } from "../postgres.ts";
import { runNext, type Program } from "../program.ts";
import { BROKEN, GOOD, holdsASecret } from "../settings.ts";

let database: Database;
beforeAll(async () => { database = await serverDatabase(); });
afterAll(() => database[Symbol.asyncDispose]());

const start = (address: string, changes: Record<string, string> = {}) => runNext({ ...GOOD, LEAFPEEK_DATABASE: address, ...changes });
const ADDRESS = /http:\/\/127\.0\.0\.1:\d+/;

/** Asks as soon as the program names its port, and gives the code it ends with. Next.js listens before its start is over, so a
 * request that comes in then must get no answer. */
async function endsUnanswered(program: Program): Promise<number | null> {
  const [address] = await program.line(ADDRESS);
  const answer = await fetch(`${address}/health`).then((response) => response.status, () => "none");
  expect(answer, program.output).toBe("none");
  return program.ended;
}

describe("Next.js ends at its start and answers nothing", () => {
  it.each(BROKEN)("when %s is wrong, case %#", async (name, changes) => {
    await using program = start(database.address, changes);
    expect(await endsUnanswered(program)).toBe(2);
    expect(program.output).toMatch(new RegExp(`^${name} `, "m"));
    expect(holdsASecret(program.output)).toBe(false);
  });

  it("when the database is one number behind", async () => {
    await using behind = await serverDatabase();
    await behind.ask("delete from migrations where number = $1", [NUMBER]);
    await using program = start(behind.address);
    expect(await endsUnanswered(program)).toBe(2);
    expect(program.output).toContain(`The database is at ${NUMBER - 1}, this program expects ${NUMBER}.`);
  });

});

it("Next.js starts with a database that is one number ahead, as while a new version goes online, and is well", async () => {
  await using ahead = await serverDatabase();
  await ahead.ask("insert into migrations (number) values ($1)", [NUMBER + 1]);
  await using program = start(ahead.address);
  const [site] = await program.line(ADDRESS);
  expect((await fetch(`${site}/health`)).status).toBe(200);
});

it.each([
  ["nothing answers at its address", () => "postgres://localhost:9/leafpeek", "ECONNREFUSED"],
  ["there is no such database", () => `${database.address}_not_there`, "3D000"],
])("Next.js starts without the database: the sign-in page opens and /health answers 503, when %s", async (_, address, code) => {
  await using program = start(address());
  const [site] = await program.line(ADDRESS);
  const page = await fetch(`${site}/sign-in`);
  expect([page.status, await page.text()]).toEqual([200, expect.stringContaining("Sign in with Discord")]);
  expect((await fetch(`${site}/health`)).status).toBe(503);
  expect(program.output).toMatch(new RegExp(`the database does not answer error=\\w+ code=${code}$`, "m"));
  expect(program.output).not.toContain("not_there");
});

it("/health deletes the pictures that were kept for 28 days, and no other, and says nothing of it", async () => {
  await using own = await serverDatabase();
  await own.ask("with p as (insert into players values (gen_random_uuid()) returning id), f as (insert into feedback (id, account, kind, words, details) select gen_random_uuid(), id, 'problem', age, '{}' from p, unnest(array['28 days', '27 days']) as age returning id, words) " +
    "insert into feedback_pictures (feedback, png, bytes, width, height, created_at) select id, 'x', 1, 1, 1, now() - words::interval from f");
  await using program = start(own.address);
  const [address] = await program.line(ADDRESS);
  const answer = await fetch(`${address}/health`);
  expect([answer.status, await answer.text()]).toEqual([200, "ok"]);
  expect(await own.ask("select words, exists (select from feedback_pictures where feedback = id) as picture from feedback order by words")).toEqual([{ words: "27 days", picture: true }, { words: "28 days", picture: false }]);
});

it("/health answers ok, and 503 once Postgres has stopped", async () => {
  const postgres = await startPostgres();
  try {
    await using own = await serverDatabase(postgres.address("postgres"));
    await using program = start(own.address);
    const [address] = await program.line(ADDRESS);
    const well = await fetch(`${address}/health`);
    expect([well.status, await well.text(), well.headers.get("cache-control")]).toEqual([200, "ok", "no-store"]);
    await postgres.stop();
    const away = await fetch(`${address}/health`);
    expect([away.status, await away.text(), away.headers.get("cache-control")]).toEqual([503, "", "no-store"]);
    expect(program.output).not.toMatch(/^\s+at /m); // no stack of an error
  } finally {
    await postgres.stop();
  }
}, 120_000); // it starts a Postgres of its own, which takes long on a busy computer
