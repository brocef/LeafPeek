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
