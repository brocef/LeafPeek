// Once before the tests that use LeafPeek's real reader: has cargo compile it, which can take minutes, and asking it whether anything changed takes seconds more on a computer that is busy. Each file of tests gets a copy
// (real-reader.ts), so that none waits for that within its own limit.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { TestProject } from "vitest/node";
import { makeRealReader, whySkipped } from "./real-reader.ts";

declare module "vitest" {
  interface ProvidedContext {
    /** The folder with the reader, or nothing where it cannot be made. */
    reader: string | undefined;
  }
}

export default function setup(project: TestProject): (() => void) | undefined {
  if (whySkipped()) return void project.provide("reader", undefined);
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const remove = () => rmSync(folder, { recursive: true, force: true });
  try {
    makeRealReader(folder);
  } catch (error) {
    remove();
    throw error;
  }
  project.provide("reader", folder);
  return remove;
}
