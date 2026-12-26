// The two agreements have one title each, wherever a player or a program reads it.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const OLD = /terms of use|privacy\s+(notice|page)/i;

it("they are called Terms of Service and Privacy Policy in every file that is drawn, sent or logged", () => {
  const files = ["app", "shared", "scripts", "docs"].flatMap((folder) => readdirSync(join(APP, folder), { recursive: true, encoding: "utf8" }).filter((name) => /\.(tsx?|mjs|md)$/.test(name)).map((name) => join(folder, name)));
  expect(files.length).toBeGreaterThan(100);
  expect(files.filter((file) => OLD.test(readFileSync(join(APP, file), "utf8")))).toEqual([]);
  // A link or a heading that says "Privacy" alone would be a third title.
  expect(files.filter((file) => /\.tsx?$/.test(file) && />Privacy<|title(=|: )"Privacy[" ]/.test(readFileSync(join(APP, file), "utf8").replaceAll("Privacy Policy", "")))).toEqual([]);
});
