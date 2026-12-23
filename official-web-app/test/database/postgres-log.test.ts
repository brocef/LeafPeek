import { existsSync } from "node:fs";
import { expect, it } from "vitest";
import { serverDatabase } from "../database.ts";
import { startPostgres } from "../postgres.ts";

it("Postgres's own log holds no row and no statement", async () => {
  const postgres = await startPostgres();
  try {
    await using database = await serverDatabase(postgres.address("postgres"));
    await expect(database.ask("insert into accounts (name, email) values ('MARKER', 'MARKER')")).rejects.toMatchObject({ detail: expect.stringContaining("MARKER") });
    await postgres.program.line(/violates check constraint/);
    expect(postgres.program.output).not.toContain("MARKER");
  } finally {
    await postgres.stop();
  }
});

it("a Postgres of a test leaves no folder behind, also when a program is still connected to it", async () => {
  const { address, program, stop } = await startPostgres();
  try {
    await using _connected = await serverDatabase(address("postgres"));
    const [, folder] = program.output.match(/^folder (.+?)\r?$/m) ?? []; // none in Docker
    if (folder) expect(existsSync(folder)).toBe(true);
    await stop();
    expect(await program.ended, program.output).toBe(0);
    if (folder) expect(existsSync(folder)).toBe(false);
  } finally {
    await stop();
  }
});
