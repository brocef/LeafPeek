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

  it("when the database is one number ahead", async () => {
    await using ahead = await serverDatabase();
    await ahead.ask("insert into migrations (number) values ($1)", [NUMBER + 1]);
    await using program = start(ahead.address);
    expect(await endsUnanswered(program)).toBe(2);
    expect(program.output).toContain(`The database is at ${NUMBER + 1}, this program expects ${NUMBER}.`);
  });

  it("when there is no such database", async () => {
    await using program = start(`${database.address}_not_there`);
    expect(await endsUnanswered(program)).toBe(1);
    expect(program.output).toContain("the start failed error=error code=3D000");
    expect(program.output).not.toContain("not_there");
  });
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
});
