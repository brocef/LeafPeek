// The code with which version 0.4.0 kept a player's data in the browser, for tests of what it left there. It comes from the tag, so it is not kept in the repository a second time.
import { execFileSync } from "node:child_process";
import { stripTypeScriptTypes } from "node:module";
import { TREE } from "../../tools/program-parts.mjs";

const TAG = "v0.4.0", NAMES = ["broke", "hold", "keeping", "pair", "silent", "store"];
const git = (...words) => execFileSync("git", words, { cwd: TREE, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });

/** Why a test with it is skipped, or false. */
export function noVersion04() {
  try {
    git("rev-parse", "--verify", `${TAG}^{commit}`);
    return false;
  } catch {
    return `the tag ${TAG} is not in this copy of the repository: git fetch origin tag ${TAG}`;
  }
}

/** Its scripts, by the address that they get. */
export const version04 = () => Object.fromEntries(NAMES.map((name) => {
  const source = git("show", `${TAG}:web/library/src/reader/${name}.ts`);
  return [`old/${name}.js`, stripTypeScriptTypes(source, { mode: "transform" })]; // its constructors declare fields, which mere stripping refuses
}));
