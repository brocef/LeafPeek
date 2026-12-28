// Once before the tests that use LeafPeek's real reader: has cargo compile the one in Rust, which can take minutes, and asking it whether anything changed takes seconds more on a computer that is busy. Each file of tests gets a copy
// (real-reader.ts), so that none waits for that within its own limit.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { TestProject } from "vitest/node";
import { makeRealReader, whySkipped } from "./real-reader.ts";

declare module "vitest" {
  interface ProvidedContext {
    /** The folder with the reader in Rust, or nothing where it cannot be made. */
    readerInRust: string | undefined;
  }
}

export default function setup(project: TestProject): (() => void) | undefined {
  if (whySkipped("rust")) return void project.provide("readerInRust", undefined);
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const remove = () => rmSync(folder, { recursive: true, force: true });
  try {
    makeRealReader(folder, "rust");
  } catch (error) {
    remove();
    throw error;
  }
  project.provide("readerInRust", folder);
  return remove;
}
