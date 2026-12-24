// The commands with which the official site at Vercel and Supabase is run (docs/official-site.md). Nobody else needs them.
import { orStop, StartProblem } from "../shared/start.ts";
import { deploy } from "./site/deploy.ts";
import { databaseIn } from "./site/database.ts";
import { feedback, USAGE } from "./site/feedback.ts";
import { prepare } from "./site/prepare.ts";
import { APP, readFile } from "./site/tools.ts";
import { makePlayers } from "./site/user.ts";

const [command, ...more] = process.argv.slice(2);

await orStop(() => {
  if (command === "prepare" && (more.length === 0 || (more.length === 1 && more[0] === "--new-password"))) return prepare({ renew: more.length === 1 });
  if (command === "players" && more.length === 0) return void process.stdout.write(makePlayers);
  if (command === "deploy" && more.length === 0) return deploy();
  if (command === "feedback") return feedback(more, databaseIn(readFile(APP)), (text) => { process.stdout.write(`${text}\n`); });
  throw new StartProblem("Use one of these:\n  npm run site -- prepare                  the settings, once\n  npm run site -- prepare --new-password   another password for the database\n  npm run site -- players                  the text that makes the table of players, for the SQL Editor\n  npm run site -- deploy                   a new version\n" + USAGE);
});
