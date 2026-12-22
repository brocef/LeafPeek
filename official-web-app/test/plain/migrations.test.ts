// The migration files' numbers. The migration step applies what comes after the database's last number, so a file that is merged late
// with a number in between would never be applied, and no program would say so.
import { readdirSync } from "node:fs";
import { expect, it } from "vitest";
import { NUMBER } from "../../shared/database.ts";

it("the migration files are numbered 1, 2, 3 and so on, each number once, up to the one the programs expect", () => {
  const files = readdirSync(new URL("../../database/migrations/", import.meta.url)).sort();
  const numbers = files.map((name) => /^(\d{4})-.+\.sql$/.exec(name)?.[1] ?? name);
  expect(numbers).toEqual(Array.from({ length: NUMBER }, (_, index) => String(index + 1).padStart(4, "0")));
});
