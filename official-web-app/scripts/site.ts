// The commands with which the official site at Vercel and Supabase is run (docs/official-site.md). Nobody else needs them.
import { orStop, StartProblem } from "../shared/start.ts";
import { deploy } from "./site/deploy.ts";
import { prepare } from "./site/prepare.ts";

const [command, ...more] = process.argv.slice(2);

await orStop(() => {
  if (command === "prepare" && (more.length === 0 || (more.length === 1 && more[0] === "--new-password"))) return prepare({ renew: more.length === 1 });
  if (command === "deploy" && (more.length === 0 || (more.length === 2 && more[0] === "--from" && more[1]))) return deploy({ from: more[1] });
  throw new StartProblem("Use one of these:\n  npm run site -- prepare                  the settings, once\n  npm run site -- prepare --new-password   another password for the database\n  npm run site -- deploy                   a new version, from main\n  npm run site -- deploy --from <branch>   the same, from another branch");
});
