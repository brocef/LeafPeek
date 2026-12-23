// LeafPeek's real reader for the tests, made out of this clone by tools/build_reader.py. It needs 20 MB of downloads, which no test fetches.
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { makeReader } from "../scripts/reader.ts";
import { latestIn } from "../shared/reader-files.ts";

const LIST = new URL("../../tools/reader-packages.json", import.meta.url);
/** The folder that somebody named, for whom a missing download is then a mistake. */
const NAMED = process.env.LEAFPEEK_READER_DOWNLOADS;

/** Why the real reader cannot be made here, with what to do; null when every download is there and whole. */
function lacking(): string | null {
  const folder = NAMED || join(homedir(), ".cache", "leafpeek-reader-files"); // as in tools/build_reader.py
  const { downloads } = JSON.parse(readFileSync(LIST, "utf8")) as { downloads: { address: string; sha256: string }[] };
  const whole = downloads.every(({ address, sha256 }) => {
    const file = join(folder, address.split("/").at(-1)!);
    return existsSync(file) && createHash("sha256").update(readFileSync(file)).digest("hex") === sha256;
  });
  return whole ? null : `the reader's downloads are not in ${folder}. To fetch them once (20 MB): python tools/build_reader.py --download-only`;
}

/** Why the tests with the real reader are skipped, or null. Where LEAFPEEK_READER_DOWNLOADS is set they fail in place of that. */
export function whySkipped(): string | null {
  const why = lacking();
  if (why && NAMED) throw new Error(why);
  return why;
}

/** Makes the reader's files in this folder, and gives their version. */
export function makeRealReader(folder: string): string {
  makeReader(folder);
  const version = latestIn(folder);
  if (!version) throw new Error("The reader could not be made. The reason stands above.");
  return version;
}
