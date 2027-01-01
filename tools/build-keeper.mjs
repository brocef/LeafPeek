// Builds leafpeek-keeper, the program that saves what a page in the browser collects for developers (rust/keeper/), and prints as JSON where it lies, where this clone has its task files, and its branch. The local site calls this at its start. The program is never given out.
//
//     node tools/build-keeper.mjs
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { Stop, TREE, asked } from "./program-parts.mjs";

/** Where cargo put it. */
export function buildKeeper(tree = TREE, ask = asked) {
  const said = ask(tree, "cargo", "build", "--release", "--locked", "--quiet", "--message-format=json", "-p", "leafpeek-keeper");
  const made = said.split("\n").filter((line) => line.startsWith("{")).map((line) => JSON.parse(line)).filter(({ executable, target }) => executable && target?.name === "leafpeek-keeper").at(-1)?.executable;
  if (!made || !existsSync(made)) throw new Stop("cargo did not say where it put leafpeek-keeper.");
  return made;
}

/** The branch of this clone; empty where Git does not say. */
const branch = () => spawnSync("git", ["branch", "--show-current"], { cwd: TREE, encoding: "utf8" }).stdout?.trim() ?? "";

if (import.meta.main) {
  try {
    process.stdout.write(`${JSON.stringify({ program: buildKeeper(), tasks: join(TREE, "tasks"), branch: branch() })}\n`);
  } catch (error) {
    if (!(error instanceof Stop)) throw error;
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
  }
}
