// For a developer: `npm run dev` starts Postgres and Supabase's sign-in program in Docker (compose.dev.yaml), brings the database to this version's
// number, and starts Next.js at http://localhost:3000. At its end it stops all three. Another port may be given as an argument, and another folder that
// holds the settings files and the reader's files. In this folder it makes the reader's files first (reader.ts); in another one it takes those that are there.
//
// It is development mode: LeafPeek has the Development plugin, whose reports and captures are saved on this computer (results.ts). With `--plain` it is not, and LeafPeek is as players get it. With another folder for
// the settings, development mode needs a third argument, the folder in which LeafPeek keeps its data. So no test can write into the developer's own. A fourth
// one is the folder of the task files, which are else the clone's.
//
// Settings come from the environment, else from .env.development.local, else from .env.development (settings.ts).
import { spawn, spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { migrate } from "../database/migrate.ts";
import { openRun, startSettings } from "../shared/development.ts";
import { latestIn } from "../shared/reader-files.ts";
import { RUN } from "../shared/results.ts";
import { discordSettings } from "../shared/settings.ts";
import { orStop, StartProblem } from "../shared/start.ts";
import { makeReader } from "./reader.ts";
import { openResults } from "./results.ts";
import { makeLocalFiles, readFiles, refuseOldFiles } from "./settings.ts";

const here = fileURLToPath(new URL("../", import.meta.url));
const { values: { plain }, positionals: [port = "3000", folder = here, data, tasks] } = parseArgs({ allowPositionals: true, options: { plain: { type: "boolean", default: false } } });
const develops = !plain && (folder === here || data !== undefined);

await orStop(() => {
  refuseOldFiles(folder);
  makeLocalFiles(["development"], folder);
  readFiles(folder, process.env);
});
process.env.LEAFPEEK_ADDRESS = `http://localhost:${port}`;
const reader = resolve(folder, "reader");
process.env.LEAFPEEK_READER = reader;
process.env.NEXT_TELEMETRY_DISABLED = "1";

/** The sign-in program of compose.dev.yaml. Whoever names another in their settings has one of their own, and a database beside it. */
const OURS = "http://localhost:9999";
const docker = (...args: string[]) => spawnSync("docker", args, { cwd: here, stdio: ["ignore", "inherit", "inherit"] }).status === 0;

function startSupabase(): void {
  if (spawnSync("docker", ["version"], { stdio: "ignore" }).status !== 0) {
    throw new StartProblem("`npm run dev` needs Docker for Postgres and the sign-in program. Install Docker Desktop and start it: https://docs.docker.com/get-started/get-docker/");
  }
  const compose = ["compose", "-f", "compose.dev.yaml"];
  process.once("exit", () => docker(...compose, "stop"));
  if (!docker(...compose, "up", "-d", "--wait")) throw new StartProblem("Docker could not start Postgres and the sign-in program. Its own words above say why.");
}

await orStop(async () => {
  // Written over whatever a settings file holds: only this run can answer for itself.
  process.env.LEAFPEEK_DEVELOPMENT_RUN = await openRun();
  const { database } = await startSettings(process.env, discordSettings).catch((error) => {
    if (error instanceof StartProblem) error.message += "\nThe settings of `npm run dev` belong in official-web-app/.env.development.local. LEAFPEEK_NAME_SIGN_IN=yes there is enough: you then sign in by typing any name.";
    throw error;
  });
  if (process.env.SUPABASE_URL === OURS) startSupabase();
  await migrate(database);
});

if (folder === here) makeReader(reader, develops);
process.env.LEAFPEEK_READER_VERSION = latestIn(reader, develops) ?? "";
delete process.env[RUN]; // only this run can say it
if (develops) process.env[RUN] = JSON.stringify(openResults(data === undefined ? undefined : resolve(data), tasks === undefined ? undefined : resolve(tasks)));
else process.stdout.write(`Without development mode${plain ? "" : ": with another folder for the settings it needs one for LeafPeek's data too, as the third argument"}.\n`);

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const program = spawn(process.execPath, [next, "dev", "-H", "localhost", "-p", port], { cwd: here, stdio: "inherit" });

// When this program is asked to stop, Next.js is stopped, and this program ends after it.
for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, () => program.kill("SIGTERM"));
program.once("exit", (code) => { process.exitCode = code ?? 0; });
