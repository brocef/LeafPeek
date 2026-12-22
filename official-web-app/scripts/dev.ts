// For a developer: `npm run dev` brings a local Postgres to this version's number, and starts both programs, Next.js
// at http://localhost:3000 and the session program at port 3001. Two other ports may be given as arguments, and
// another folder that holds the settings files.
//
// Settings come from the environment, else from .env.development.local, else from .env.development (settings.ts).
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { migrate } from "../database/migrate.ts";
import { openRun, startSettings } from "../shared/development.ts";
import { orStop, StartProblem } from "../shared/start.ts";
import { makeLocalFiles, readFiles, refuseOldFiles } from "./settings.ts";

const here = fileURLToPath(new URL("../", import.meta.url));
const [port = "3000", sessionPort = "3001", folder = here] = process.argv.slice(2);

await orStop(() => {
  refuseOldFiles(folder);
  makeLocalFiles(["development"], folder);
  readFiles(folder, process.env);
});
process.env.LEAFPEEK_ADDRESS = `http://localhost:${port}`;
process.env.LEAFPEEK_SESSION_ADDRESS = `ws://localhost:${sessionPort}/ws`;
process.env.NEXT_TELEMETRY_DISABLED = "1";

await orStop(async () => {
  // Written over whatever a settings file holds: only this run can answer for itself.
  process.env.LEAFPEEK_DEVELOPMENT_RUN = await openRun();
  const { database } = await startSettings(process.env).catch((error) => {
    if (error instanceof StartProblem) error.message += "\nThe settings of `npm run dev` belong in official-web-app/.env.development.local.";
    throw error;
  });
  await migrate(database);
  // Next.js reads the files too, and again at each change of them. What the environment has, also as empty, it leaves alone; so a
  // change counts for both programs at the next start, and not for one of them at once.
  for (const name of ["LEAFPEEK_NAME_SIGN_IN", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET"]) process.env[name] ??= "";
});

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const programs = [[next, "dev", "-H", "localhost", "-p", port], ["--watch", "session/main.ts", sessionPort, "localhost"]]
  .map((args) => spawn(process.execPath, args, { cwd: here, stdio: "inherit" }));

// When one of them ends, or this program is asked to stop, both are stopped, and this program ends after them.
let code = 0;
const stop = () => programs.forEach((program) => program.kill("SIGTERM"));
for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, stop);
for (const program of programs) {
  program.once("exit", (ended) => {
    code ||= ended ?? 0;
    stop();
  });
}
process.once("beforeExit", () => process.exit(code));
