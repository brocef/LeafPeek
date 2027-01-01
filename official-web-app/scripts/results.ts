// Development mode of `npm run dev`: builds the program that saves reports and captures (rust/keeper/ of the repository), and says where it saves them.
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { fileURLToPath } from "node:url";
import type { Run } from "../shared/results.ts";

/** What the server is told of this run, once the program is built and has said its two folders. When it cannot be built the app starts all the same, and the plugin's panel says why nothing is saved.
 * @param data the folder in which LeafPeek keeps its data; without one the program finds it as LeafPeek does
 * @param own the folder of the task files; without one it is the clone's
 * @param tool what builds the program, and prints as JSON where it lies, where the task files lie, and the branch. It may take minutes, and says what it does
 * @param limit milliseconds in which the finished program has to say its folders */
export function openResults(data: string | undefined, own?: string, tool = fileURLToPath(new URL("../../tools/build-keeper.mjs", import.meta.url)), limit = 20_000): Run {
  const secret = randomBytes(32).toString("hex"), none = (why: string): Run => ({ secret, keeper: why, data: "" });
  process.stdout.write("Building the program that saves reports and captures.\n");
  const built = spawnSync(process.execPath, [tool], { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
  if (built.status !== 0) {
    process.stderr.write("It could not be built; the reason stands above. The app starts, but no report and no capture can be saved.\n");
    return none("the program that saves could not be built. The start of `npm run dev` said why.");
  }
  const { program, tasks: ofClone, branch } = JSON.parse(built.stdout) as { program: string; tasks: string; branch: string }, tasks = own ?? ofClone;
  // With no request to do it says its folders and ends
  const said = spawnSync(program, [tasks, ...(data === undefined ? [] : [data])], { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"], timeout: limit, killSignal: "SIGKILL" });
  let folders: { task_files: string; data: string };
  try {
    if (said.error) throw said.error;
    folders = JSON.parse(said.stdout);
  } catch {
    process.stderr.write("It did not start; the reason stands above. The app starts, but no report and no capture can be saved.\n");
    return none("the program that saves does not start. The start of `npm run dev` said why.");
  }
  process.stdout.write(`Development mode. The tasks: ${folders.task_files}${branch && !own ? `, of the branch ${branch}` : ""}. Reports and captures are saved in ${folders.data}. Without it: npm run dev -- --plain\n`);
  return { secret, keeper: [program, folders.task_files, folders.data], data: folders.data };
}
