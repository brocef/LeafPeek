import { execFileSync } from "node:child_process";
import { expect, it } from "vitest";
import { emptyDatabase, serverDatabase } from "../database.ts";
import { startPostgres } from "../postgres.ts";

it("Postgres's own log holds no row and no statement", async () => {
  const postgres = await startPostgres();
  try {
    await using database = await emptyDatabase(postgres.address("postgres"));
    await database.ask("create table players (name text check (name = ''))");
    await expect(database.ask("insert into players values ('MARKER')")).rejects.toMatchObject({ detail: expect.stringContaining("MARKER") });
    await postgres.program.line(/violates check constraint/);
    expect(postgres.program.output).not.toContain("MARKER");
  } finally {
    await postgres.stop();
  }
}, 120_000); // it starts a Postgres of its own, which takes long on a busy computer

it("a Postgres of a test leaves no container behind, also when a program is still connected to it", async () => {
  const { address, program, stop } = await startPostgres();
  try {
    await using _connected = await serverDatabase(address("postgres"));
    const [, name] = await program.line(/^container (\S+)$/m);
    const list = () => execFileSync("docker", ["ps", "--all", "--filter", `name=${name}`, "--format", "{{.Names}}"], { encoding: "utf8" }).trim();
    expect(list()).toBe(name);
    await stop();
    expect(await program.ended, program.output).toBe(0);
    expect(list()).toBe("");
  } finally {
    await stop();
  }
}, 120_000); // it starts a Postgres of its own, which takes long on a busy computer
