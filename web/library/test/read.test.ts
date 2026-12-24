// The lenient reader gives exactly the `read` of each case in tests/ui_parts/display.json, read from where it is.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { read } from "../src/read/read.js";

const FILE = join(import.meta.dirname, "..", "..", "..", "tests", "ui_parts", "display.json");
const cases: { name: string; plugin: unknown; read: object }[] = JSON.parse(readFileSync(FILE, "utf-8")).cases;

describe("display.json", () => {
  it("has cases", () => {
    expect(cases.length).toBeGreaterThan(0);
  });

  for (const c of cases) {
    it(c.name, () => {
      expect(read(c.plugin)).toStrictEqual({ web_panel: null, overview: null, ...c.read });
    });
  }
});
