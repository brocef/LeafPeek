// Makes the reader's files for `npm run dev` out of LeafPeek as it stands in this clone, with the repository's own tools/build_reader.py. That
// takes a moment. The first time takes some minutes: cargo compiles the reader in Rust. (The one in Python downloads 20 MB, and says so.)
import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { latestIn } from "../shared/reader-files.ts";
import { FACTS, READER, type Which } from "../shared/which-reader.ts";

const ROOT = fileURLToPath(new URL("../../", import.meta.url));

/** How a Python may be called here: a program, and what stands behind its name. That of the repository comes first. */
const PYTHONS: string[][] = process.platform === "win32"
  ? [[join(ROOT, ".venv", "Scripts", "python.exe")], ["python3.14"], ["python3.13"], ["python3"], ["py", "-3"]]
  : [[join(ROOT, ".venv", "bin", "python")], ["python3.14"], ["python3.13"], ["python3"]];

const IS_NEW_ENOUGH = "import sys; sys.exit(sys.version_info < (3, 13))";

/** Whether a program ran and ended well. One that is not there ends badly too. */
const wentWell = ([program, ...first]: string[], more: string[], stdio: "ignore" | "inherit") => spawnSync(program!, [...first, ...more], { stdio }).status === 0;

/** How to call the first Python here that is new enough. */
export const findPython = (pythons = PYTHONS): string[] | undefined => pythons.find((one) => wentWell(one, ["-c", IS_NEW_ENOUGH], "ignore"));

/** Puts the reader's files into this folder. When that fails it says why, and what was made there before stays: the app can start all the same.
 * @param pythons the ways to call a Python, of which the first that is new enough is taken. The tool is written in it, whichever reader it makes */
export function makeReader(folder: string, pythons = PYTHONS, which: Which = READER): void {
  const python = findPython(pythons);
  if (python && which === "rust") process.stdout.write("Building LeafPeek's reader. The first time this takes some minutes.\n");
  if (python && wentWell(python, [join(ROOT, "tools", "build_reader.py"), ...FACTS[which].options, "--to", folder], "inherit")) return;
  const why = python ? "LeafPeek's reader could not be made; the reason stands above."
    : "LeafPeek's reader could not be made: that needs Python 3.13 or newer, and none was found in .venv or on the PATH.";
  const old = latestIn(folder);
  process.stderr.write(`${why}\n${old ? `The app starts with the one that was made before, ${old}.` : "The app starts without one, so no game can be shared."}\n`);
}
