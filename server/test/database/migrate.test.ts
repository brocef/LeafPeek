import { randomUUID } from "node:crypto";
import { cpSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, describe, expect, it, onTestFinished } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { checkNumber, NUMBER, openPool } from "../../shared/database.ts";
import { emptyDatabase, serverDatabase, type Database } from "../database.ts";
import { runFile } from "../program.ts";
import { BROKEN, GOOD, holdsASecret } from "../settings.ts";

const MIGRATIONS = fileURLToPath(new URL("../../database/migrations/", import.meta.url));
const TABLES = "select table_name from information_schema.tables where table_schema = 'public' order by 1";
const NUMBERS = "select number from migrations order by number";

/** A folder with the server's migrations and these after them. */
function folderWith(...files: string[]): string {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  onTestFinished(() => rmSync(folder, { recursive: true, force: true }));
  cpSync(MIGRATIONS, folder, { recursive: true });
  files.forEach((sql, index) => writeFileSync(join(folder, `${String(NUMBER + 1 + index).padStart(4, "0")}-new.sql`), sql));
  return folder;
}

const step = (address: string) => runFile("database/migrate.ts", { ...GOOD, LEAFPEEK_DATABASE: address });

describe("the migration step", () => {
  it("knows the number of its last file", () => {
    expect(Number(readdirSync(MIGRATIONS).sort().at(-1)!.slice(0, 4))).toBe(NUMBER);
  });

  it("applies each file once when two are started at the same time", async () => {
    await using database = await emptyDatabase();
    await using one = step(database.address);
    await using two = step(database.address);
    expect([await one.ended, await two.ended], one.output + two.output).toEqual([0, 0]);
    expect((one.output + two.output).match(/migration applied migration=\d+/g)).toEqual(Array.from({ length: NUMBER }, (_, index) => `migration applied migration=${index + 1}`));
    expect(await database.ask(NUMBERS)).toHaveLength(NUMBER);
  });

  it("leaves nothing of the first of two new files when the second fails", async () => {
    await using database = await serverDatabase();
    const before = await database.ask(TABLES);
    const folder = folderWith("create table new_one (a int);", "create table new_two (a int); select 1/0;");
    await expect(migrate(database.address, folder)).rejects.toMatchObject({ code: "22012" });
    expect(await database.ask(TABLES)).toEqual(before);
    expect(await database.ask(NUMBERS)).toHaveLength(NUMBER);
  });

  it("leaves an empty database empty when a later file fails", async () => {
    await using database = await emptyDatabase();
    await expect(migrate(database.address, folderWith("select 1/0;"))).rejects.toMatchObject({ code: "22012" });
    expect(await database.ask(TABLES)).toEqual([]);
  });

  it("changes nothing in a database that is ahead of it", async () => {
    await using database = await serverDatabase();
    await migrate(database.address, folderWith("create table new_one (a int);"));
    await using program = step(database.address);
    expect(await program.ended).toBe(2);
    expect(program.output).toContain(`The database is at ${NUMBER + 1}, this program expects ${NUMBER}.`);
  });

  it("deletes what expired more than a day ago", async () => {
    await using database = await serverDatabase();
    const [{ id }] = await database.ask("insert into accounts (name, email) values ('A', '1@discord.invalid') returning id");
    for (const [name, ago] of [["old", "25 hours"], ["new", "23 hours"]]) {
      await database.ask(`insert into sign_in_sessions (account_id, token, expires_at) values ($1, $2, now() - interval '${ago}')`, [id, name]);
      await database.ask(`insert into sign_in_attempts (identifier, value, expires_at) values ($1, '', now() - interval '${ago}')`, [name]);
    }
    await migrate(database.address);
    expect(await database.ask("select token from sign_in_sessions")).toEqual([{ token: "new" }]);
    expect(await database.ask("select identifier from sign_in_attempts")).toEqual([{ identifier: "new" }]);
  });

  it.each(BROKEN)("ends with code 2 and names %s, case %#", async (name, changes) => {
    await using program = runFile("database/migrate.ts", { ...GOOD, ...changes });
    expect(await program.ended).toBe(2);
    expect(program.output).toMatch(new RegExp(`^${name} `, "m"));
    expect(holdsASecret(program.output)).toBe(false);
  });
});

describe("the database's number", () => {
  const checked = async (address: string) => {
    const pool = openPool(address, 5000);
    return checkNumber(pool).finally(() => pool.end());
  };

  it("is checked: empty, right and ahead", async () => {
    await using database = await emptyDatabase();
    await expect(checked(database.address)).rejects.toThrow(`The database is at 0, this program expects ${NUMBER}.`);
    await migrate(database.address);
    await checked(database.address);
    await database.ask("insert into migrations (number) values ($1)", [NUMBER + 1]);
    await expect(checked(database.address)).rejects.toThrow(`The database is at ${NUMBER + 1}, this program expects ${NUMBER}.`);
  });

  it("each question has the pool's limit, in the program and in Postgres", async () => {
    await using database = await emptyDatabase();
    const pool = openPool(database.address, 250);
    try {
      expect((await pool.query("show statement_timeout")).rows).toEqual([{ statement_timeout: "250ms" }]);
      expect(pool.options.query_timeout).toBe(250);
      await expect(pool.query("select pg_sleep(60)")).rejects.toThrow(/timeout/i);
    } finally {
      await pool.end();
    }
  });
});

describe("the tables", () => {
  let database: Database;
  let account: string;
  const DAYS = "select extract(epoch from expires_at - created_at) / 86400 as days from sign_in_sessions where token = $1";

  beforeAll(async () => {
    database = await serverDatabase();
    [{ id: account }] = await database.ask("insert into accounts (name, picture, email) values ('A', 'https://cdn.example/a.png', '1@discord.invalid') returning id");
    await database.ask("insert into discord_identities (account_id, provider, discord_id) values ($1, 'discord', '1')", [account]);
  });
  afterAll(() => database[Symbol.asyncDispose]());

  const session = async (createdAt: string, expiresAt: string) => {
    const token = randomUUID();
    await database.ask(`insert into sign_in_sessions (account_id, token, created_at, expires_at) values ($1, $2, ${createdAt}, ${expiresAt})`, [account, token]);
    return token;
  };

  it.each([
    ["discord_identities", "access_token", "'x'"], ["discord_identities", "refresh_token", "'x'"], ["discord_identities", "id_token", "'x'"],
    ["discord_identities", "access_token_expires_at", "now()"], ["discord_identities", "refresh_token_expires_at", "now()"],
    ["discord_identities", "scope", "'x'"], ["discord_identities", "password", "'x'"],
    ["sign_in_sessions", "ip_address", "'x'"], ["sign_in_sessions", "user_agent", "'x'"],
    ["accounts", "email", "'somebody@play.example'"],
  ])("%s refuses a value in %s", async (table, column, value) => {
    await session("now()", "now() + interval '1 day'");
    await expect(database.ask(`update ${table} set ${column} = ${value}`)).rejects.toMatchObject({ code: "23514" });
  });

  it("hold one row for each Discord id", async () => {
    await expect(database.ask("insert into discord_identities (account_id, provider, discord_id) values ($1, 'discord', '1')", [account]))
      .rejects.toMatchObject({ code: "23505" });
  });

  it("end a session 90 days after it was made at the latest", async () => {
    const token = await session("now() - interval '2112 hours'", "now()");
    const set = (what: string) => database.ask(`update sign_in_sessions set ${what} where token = $1`, [token]);
    const days = async () => Number((await database.ask(DAYS, [token]))[0].days);
    await set("expires_at = now() + interval '24 hours'");
    expect(await days()).toBeCloseTo(89, 3);
    await set("expires_at = now() + interval '7 days'");
    expect(await days()).toBe(90);
    await set("created_at = now(), expires_at = now() + interval '7 days'");
    expect(await days()).toBe(90);
    expect(await database.ask("select created_at < now() - interval '87 days' as old from sign_in_sessions where token = $1", [token])).toEqual([{ old: true }]);
  });

  it("take no session that lasts longer from the start, or that says it is made later", async () => {
    const long = await session("now()", "now() + interval '400 days'");
    expect(Number((await database.ask(DAYS, [long]))[0].days)).toBe(90);
    const later = await session("now() + interval '300 days'", "now() + interval '400 days'");
    expect(await database.ask("select expires_at <= now() + interval '2160 hours' as held from sign_in_sessions where token = $1", [later])).toEqual([{ held: true }]);
  });

  it("lose every row about a player with the account's row", async () => {
    await using own = await serverDatabase();
    const [{ id }] = await own.ask("insert into accounts (name, email) values ('B', '2@discord.invalid') returning id");
    await own.ask("insert into discord_identities (account_id, provider, discord_id) values ($1, 'discord', '2')", [id]);
    await own.ask("insert into sign_in_sessions (account_id, token, expires_at) values ($1, 't', now() + interval '1 day')", [id]);
    await own.ask("delete from accounts");
    expect(await own.ask("select id from discord_identities union all select id from sign_in_sessions")).toEqual([]);
  });
});
