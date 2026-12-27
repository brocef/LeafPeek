import { cpSync, mkdtempSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it, onTestFinished } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { checkNumber, NUMBER, openPool } from "../../shared/database.ts";
import { type Database, emptyDatabase, serverDatabase } from "../database.ts";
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

  it("leaves no table of an account or a session of ours, also where the first version had some", async () => {
    await using database = await emptyDatabase();
    const folder = folderWith();
    for (const name of readdirSync(folder)) if (name > "0002") rmSync(join(folder, name));
    await migrate(database.address, folder);
    await database.ask("insert into accounts (name, email) values ('A', '1@discord.invalid')");
    await migrate(database.address);
    expect(await database.ask(TABLES)).toEqual(["agreements", "feedback", "feedback_pictures", "feedback_telling", "migrations", "parties", "party_members", "party_requests", "party_requests_of_accounts", "players"].map((name) => ({ table_name: name })));
    expect(await database.ask("select proname from pg_proc where pronamespace = 'public'::regnamespace")).toEqual([{ proname: "party_without_members" }]);
  });

  it("the tables of parties are new and change no other, so the version before them goes on working", async () => {
    const NEW = "('parties', 'party_members', 'party_requests', 'party_requests_of_accounts')";
    const all = async (database: Database) => ({
      columns: await database.ask(`select table_name, column_name, data_type, column_default, is_nullable from information_schema.columns where table_schema = 'public' and table_name not in ${NEW} order by 1, 2`),
      rules: await database.ask(`select conrelid::regclass::text as of, conname, pg_get_constraintdef(oid) as rule from pg_constraint where connamespace = 'public'::regnamespace and conrelid::regclass::text not in ${NEW} order by 1, 2`),
      indexes: await database.ask(`select indexdef from pg_indexes where schemaname = 'public' and tablename not in ${NEW} order by 1`),
    });
    await using database = await emptyDatabase();
    const folder = folderWith();
    rmSync(join(folder, "0008-parties.sql"));
    await migrate(database.address, folder);
    const before = await all(database);
    expect(before.columns.length).toBeGreaterThan(20);
    await migrate(database.address);
    expect(await all(database)).toEqual(before);
    expect(await database.ask(`select relrowsecurity as closed, relacl as rights, (select count(*)::int from pg_policy where polrelid = oid) as policies from pg_class where relname in ${NEW}`)).toEqual(Array(4).fill({ closed: true, rights: null, policies: 0 }));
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

  it("may be ahead, as while a new version goes online, but not behind", async () => {
    await using database = await emptyDatabase();
    await expect(checked(database.address)).rejects.toThrow(`The database is at 0, this program expects ${NUMBER}.`);
    await migrate(database.address);
    await checked(database.address);
    await database.ask("insert into migrations (number) values ($1)", [NUMBER + 1]);
    await checked(database.address);
    await expect(migrate(database.address)).rejects.toThrow(`The database is at ${NUMBER + 1}, this program expects ${NUMBER}.`);
    await database.ask("delete from migrations where number >= $1", [NUMBER]);
    await expect(checked(database.address)).rejects.toThrow(`The database is at ${NUMBER - 1}, this program expects ${NUMBER}.`);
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
