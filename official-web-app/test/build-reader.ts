// Once before the tests that use LeafPeek's real reader: has cargo compile the one in Rust, which can take minutes the first time. Afterwards each file of tests makes its own copy in a few seconds, within its limit.
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { READER } from "../shared/which-reader.ts";
import { makeRealReader, whySkipped } from "./real-reader.ts";

export default function setup(): void {
  if (READER !== "rust" || whySkipped()) return;
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    makeRealReader(folder);
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}
