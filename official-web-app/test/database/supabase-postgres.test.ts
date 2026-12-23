// The app on Supabase's own Postgres: as the user that the owner makes in the SQL Editor, who can do no more than the app needs, and with
// tables that Supabase's web access cannot reach.
import { cpSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import pg from "pg";
import { afterAll, beforeAll, expect, it, onTestFinished } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { checkNumber, NUMBER, openPool } from "../../shared/database.ts";
import { whatIsOpen } from "../../scripts/site/closed.ts";
import { changePassword, makeUser, newPassword, USER } from "../../scripts/site/user.ts";
import { startPostgres, type Postgres } from "../postgres.ts";

const password = newPassword();
let postgres: Postgres;
let owner: string; // the address of the user as whom the SQL Editor works
let ours: string;

beforeAll(async () => {
  postgres = await startPostgres("supabase");
  owner = postgres.address("postgres");
  ours = as(password);
  await ask(owner, makeUser(password));
  await migrate(ours);
}, 120_000);
afterAll(() => postgres?.stop());

const as = (secret: string) => Object.assign(new URL(owner), { username: USER, password: secret }).href;

async function ask(address: string, question: string): Promise<any[]> {
  const client = new pg.Client({ connectionString: address });
  await client.connect();
  return client.query(question).then(({ rows }) => rows).finally(() => client.end());
}

/** Runs these after the app's own migrations. Afterwards the database is as it was. */
async function migrateWith(...files: string[]): Promise<void> {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  onTestFinished(async () => {
    rmSync(folder, { recursive: true, force: true });
    await ask(ours, `drop table if exists made_up; delete from migrations where number > ${NUMBER}`);
  });
  cpSync(fileURLToPath(new URL("../../database/migrations/", import.meta.url)), folder, { recursive: true });
  files.forEach((sql, index) => writeFileSync(join(folder, `${String(NUMBER + 1 + index).padStart(4, "0")}-new.sql`), sql));
  await migrate(ours, folder);
}

it("the app finds the database at its number", async () => {
  const pool = openPool(ours, 5000);
  await checkNumber(pool).finally(() => pool.end());
});

it("a migration may take longer than the user's limit", async () => {
  expect(await ask(ours, "show statement_timeout")).toEqual([{ statement_timeout: "5s" }]);
  await migrateWith("select pg_sleep(6);");
});

it.each(["select * from auth.users", "create role another", "create schema another", "set role postgres", "set role service_role"])("the user may not: %s", async (question) => {
  await expect(ask(ours, question)).rejects.toMatchObject({ code: "42501" });
});

it("the text holds no password, and one that is run again says that the user is there", async () => {
  expect(password).toMatch(/^[0-9a-f]{64}$/);
  expect(makeUser(password) + changePassword(password)).not.toContain(password);
  await expect(ask(owner, makeUser(newPassword()))).rejects.toMatchObject({ code: "42710" });
  expect(await ask(ours, "select 1 as one")).toEqual([{ one: 1 }]);
});

it("another password takes the place of the first", async () => {
  const another = newPassword();
  await ask(owner, changePassword(another));
  try {
    expect(await ask(as(another), "select 1 as one")).toEqual([{ one: 1 }]);
    await expect(ask(ours, "select 1")).rejects.toMatchObject({ code: "28P01" });
  } finally {
    await ask(owner, changePassword(password));
  }
});

it("after all migrations nothing is open", async () => {
  expect(await whatIsOpen(ours)).toEqual([]);
});

it("a migration that forgets to close its table is found", async () => {
  await migrateWith("create table made_up (a int);");
  expect(await whatIsOpen(ours)).toEqual(["The table made_up has no row level security."]);
});

it("a right on a single column is found", async () => {
  await migrateWith("create table made_up (a int, b int); alter table made_up enable row level security; grant select (a) on made_up to anon;");
  expect(await whatIsOpen(ours)).toEqual(["anon has the right SELECT on made_up."]);
});

it("a table that somebody makes in Supabase's pages is found, with the rights that Supabase gives", async () => {
  await ask(owner, "create table by_hand (a int)");
  onTestFinished(async () => { await ask(owner, "drop table by_hand"); });
  const open = await whatIsOpen(ours);
  expect(open).toContain("The table by_hand has no row level security.");
  for (const role of ["anon", "authenticated", "service_role"]) expect(open).toContain(`${role} has the right SELECT on by_hand.`);
});
