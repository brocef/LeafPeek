// How `npm run dev` makes the reader's files (scripts/reader.ts), with made-up programs in the place of Python and of the tool for the reader in Rust: none of them downloads or compiles anything.
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { makeReader } from "../../scripts/reader.ts";
import { latestIn } from "../../shared/reader-files.ts";
import { FACTS } from "../../shared/which-reader.ts";
import { makeVersion } from "../reader.ts";

const TOOL = fileURLToPath(new URL("../../../tools/build_reader.py", import.meta.url));

let home: string;
let folder: string; // where the versions belong
let said: string;
beforeEach(() => {
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  folder = join(home, "reader");
  said = "";
  vi.spyOn(process.stderr, "write").mockImplementation((text) => { said += text; return true; });
});
afterEach(() => {
  vi.restoreAllMocks();
  rmSync(home, { recursive: true, force: true });
});

/** A program that notes how it was called. Asked for its version it ends as told; asked to make the files it makes `made`, or fails without one. */
function python(name: string, isNewEnough: boolean, made?: string): string[] {
  const path = join(home, `${name}.mjs`);
  writeFileSync(path, `
    import { appendFileSync, mkdirSync } from "node:fs";
    const [first, ...more] = process.argv.slice(2);
    appendFileSync(${JSON.stringify(join(home, "calls"))}, JSON.stringify([${JSON.stringify(name)}, first, ...(first === "-c" ? [] : more)]) + "\\n");
    if (first === "-c") process.exit(${isNewEnough ? 0 : 1});
    ${made ? `mkdirSync(more.at(-1) + "/${made}", { recursive: true });` : "process.exit(1);"}`);
  return [process.execPath, path];
}
const calls = () => (existsSync(join(home, "calls")) ? readFileSync(join(home, "calls"), "utf8").trim().split("\n").map((line) => JSON.parse(line)) : []);
const NOT_THERE = ["leafpeek-no-such-program"];

it("the first Python that is there and new enough runs the repository's own tool, and nothing is said", () => {
  makeReader(folder, [NOT_THERE, python("old", false), python("good", true, "v1"), python("later", true, "v2")], "python");
  expect(calls()).toEqual([["old", "-c"], ["good", "-c"], ["good", TOOL, "--to", folder]]);
  expect(existsSync(TOOL)).toBe(true);
  expect(latestIn(folder)).toBe("v1");
  expect(said).toBe("");
});

it("the reader in Rust is made by its own tool in this very Node, without any Python, and it is said that this can take long", () => {
  const told = vi.spyOn(process.stdout, "write").mockImplementation(() => true);
  python("build-reader", true, "v1"); // written in JavaScript, as the real one is
  makeReader(folder, [NOT_THERE], "rust", home);
  expect(calls()).toEqual([["build-reader", "--to", folder]]);
  expect(told).toHaveBeenCalledExactlyOnceWith(expect.stringContaining("This can take some minutes."));
  expect(latestIn(folder)).toBe("v1");
  expect(said).toBe("");
  expect(existsSync(fileURLToPath(new URL(`../../../tools/${FACTS.rust.tool}`, import.meta.url)))).toBe(true);
});

it("when the tool of the reader in Rust fails, no Python is asked, and it says that the app has no reader", () => {
  vi.spyOn(process.stdout, "write").mockImplementation(() => true);
  python("build-reader", true);
  makeReader(folder, [python("good", true, "v1")], "rust", home);
  expect(calls()).toEqual([["build-reader", "--to", folder]]);
  expect(said).toContain("the reason stands above");
  expect(said).toContain("starts without one");
});

it("without a Python that is new enough it says what is missing, and that the app has no reader", () => {
  makeReader(folder, [NOT_THERE, python("old", false)], "python");
  expect(calls()).toEqual([["old", "-c"]]);
  expect(said).toContain("needs Python 3.13 or newer");
  expect(said).toContain("starts without one");
});

it("when the tool fails, the version that was made before stays, and its name is said", () => {
  makeVersion(folder, "0.1.0-abc", { "worker.js": "x" });
  makeReader(folder, [python("good", true)], "python");
  expect(said).toContain("the reason stands above");
  expect(said).toContain("the one that was made before, 0.1.0-abc.");
  expect(latestIn(folder)).toBe("0.1.0-abc");
});
