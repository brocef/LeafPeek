// Makes the reader's files for `npm run dev` out of LeafPeek as it stands in this clone, with the repository's own tool, tools/build-reader.mjs. That can take some minutes, since cargo compiles the reader.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { latestIn } from "../shared/reader-files.ts";

/** Puts the reader's files into this folder. When that fails it says why, and what was made there before stays: the app can start all the same, but never with a reader of the other kind.
 * @param development whether it is the one with the Development plugin, or the one that players get
 * @param tool the program that makes them */
export function makeReader(folder: string, development: boolean, tool = fileURLToPath(new URL("../../tools/build-reader.mjs", import.meta.url))): void {
  process.stdout.write(`Building LeafPeek's reader${development ? " with the Development plugin" : ""}. This can take some minutes.\n`);
  if (spawnSync(process.execPath, [tool, ...(development ? ["--development"] : []), "--to", folder], { stdio: "inherit" }).status === 0) return;
  const old = latestIn(folder, development);
  process.stderr.write(`LeafPeek's reader could not be made; the reason stands above.\n${old ? `The app starts with the one that was made before, ${old}.` : "The app starts without one, so no game can be shared."}\n`);
}
