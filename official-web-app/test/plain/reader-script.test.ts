// How `npm run dev` makes the reader's files (scripts/reader.ts), with a made-up tool, which compiles nothing.
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { makeReader } from "../../scripts/reader.ts";
import { latestIn } from "../../shared/reader-files.ts";
import { makeVersion } from "../reader.ts";

let home: string;
let folder: string; // where the versions belong
let said: string;
let told: string;
beforeEach(() => {
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  folder = join(home, "reader");
  said = told = "";
  vi.spyOn(process.stderr, "write").mockImplementation((text) => { said += text; return true; });
  vi.spyOn(process.stdout, "write").mockImplementation((text) => { told += text; return true; });
});
afterEach(() => {
  vi.restoreAllMocks();
  rmSync(home, { recursive: true, force: true });
});

/** A tool that notes how it was called, and then makes this version, or fails without one. */
function tool(made?: string): string {
  const path = join(home, "tool.mjs");
  writeFileSync(path, `
    import { mkdirSync, writeFileSync } from "node:fs";
    const given = process.argv.slice(2);
    writeFileSync(${JSON.stringify(join(home, "call"))}, JSON.stringify(given));
    ${made ? `mkdirSync(given.at(-1) + "/${made}", { recursive: true });` : "process.exit(1);"}`);
  return path;
}
const call = () => JSON.parse(readFileSync(join(home, "call"), "utf8"));

it("the tool is told the folder, and it is said that this can take long", () => {
  makeReader(folder, false, tool("v1"));
  expect(call()).toEqual(["--to", folder]);
  expect(told).toContain("This can take some minutes.");
  expect(latestIn(folder)).toBe("v1");
  expect(said).toBe("");
});

it("the repository has the tool that is run without another", () => {
  const [, path] = readFileSync(new URL("../../scripts/reader.ts", import.meta.url), "utf8").match(/new URL\("([^"]+)", import\.meta\.url\)/)!;
  expect(existsSync(new URL(path!, new URL("../../scripts/reader.ts", import.meta.url)))).toBe(true);
});

it("one for development is asked for by its option", () => {
  makeReader(folder, true, tool("0.1.0-development-0123456789ab"));
  expect(call()).toEqual(["--development", "--to", folder]);
  expect(told).toContain("with the Development plugin");
  expect([latestIn(folder, true), latestIn(folder)]).toEqual(["0.1.0-development-0123456789ab", undefined]);
});

it("when the tool fails, it says that the app has no reader", () => {
  makeReader(folder, false, tool());
  expect(said).toContain("the reason stands above");
  expect(said).toContain("starts without one");
});

it.each([[false, "0.1.0-development-0123456789ab"], [true, "0.1.0-0123456789ab"]])("when the tool fails and only a reader of the other kind is there, the app starts without one (development: %s)", (development, other) => {
  makeVersion(folder, other, { "worker.js": "x" });
  makeReader(folder, development, tool());
  expect(said).toContain("starts without one");
  expect(latestIn(folder, development)).toBeUndefined();
});

it("when the tool fails, the version that was made before stays, and its name is said", () => {
  makeVersion(folder, "0.1.0-abc", { "worker.js": "x" });
  makeReader(folder, false, tool());
  expect(said).toContain("the reason stands above");
  expect(said).toContain("the one that was made before, 0.1.0-abc.");
  expect(latestIn(folder)).toBe("0.1.0-abc");
});
