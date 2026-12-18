// @vitest-environment node
// Every module of src/ loads in Node's own environment, with no window and no document: nothing runs in a browser on import.
import { readdirSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const SOURCE = join(import.meta.dirname, "..", "src");

function modules(folder: string): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const path = join(folder, entry.name);
    if (entry.isDirectory()) return modules(path);
    return /\.tsx?$/.test(entry.name) && !entry.name.endsWith(".d.ts") ? [path] : [];
  });
}

describe("importing the library", () => {
  const found = modules(SOURCE);

  it("finds the source modules", () => {
    expect(found.length).toBeGreaterThan(0);
  });

  it("runs with no window and no document", () => {
    expect(typeof window).toBe("undefined");
    expect(typeof document).toBe("undefined");
  });

  for (const path of found) {
    it(`imports ${relative(SOURCE, path)}`, async () => {
      await expect(import(path)).resolves.toBeDefined();
    });
  }
});
