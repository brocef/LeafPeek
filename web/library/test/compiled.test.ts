// @vitest-environment node
// What `npm run build` writes: a .js and a .d.ts for every source module, "use client" kept as the first line where the source
// has it, and every file the package's exports name.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const LIBRARY = join(import.meta.dirname, "..");
const SOURCE = join(LIBRARY, "src");
const COMPILED = join(LIBRARY, "dist");
const CLIENT = /^"use client";?\s*$/;

function modules(folder: string): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const path = join(folder, entry.name);
    if (entry.isDirectory()) return modules(path);
    return /\.tsx?$/.test(entry.name) && !entry.name.endsWith(".d.ts") ? [path] : [];
  });
}

function firstLine(path: string): string {
  return readFileSync(path, "utf-8").split("\n", 1)[0];
}

function exportedFiles(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (value && typeof value === "object") return Object.values(value).flatMap(exportedFiles);
  return [];
}

describe("the compiled library", () => {
  it("has been built", () => {
    expect(existsSync(COMPILED), "run npm run build in web/library first").toBe(true);
  });

  for (const source of modules(SOURCE)) {
    const name = relative(SOURCE, source).replace(/\.tsx?$/, "");
    it(`compiles ${name} to a .js and a .d.ts, keeping "use client" where the source has it`, () => {
      const compiled = join(COMPILED, `${name}.js`);
      expect(existsSync(compiled), `${compiled} is missing: run npm run build in web/library first`).toBe(true);
      expect(existsSync(join(COMPILED, `${name}.d.ts`))).toBe(true);
      expect(CLIENT.test(firstLine(compiled))).toBe(CLIENT.test(firstLine(source)));
    });
  }

  it("has every file its exports name", () => {
    const exported = JSON.parse(readFileSync(join(LIBRARY, "package.json"), "utf-8")).exports;
    const files = exportedFiles(exported);
    expect(files.length).toBeGreaterThan(0);
    for (const file of files) expect(existsSync(join(LIBRARY, file)), file).toBe(true);
  });
});
