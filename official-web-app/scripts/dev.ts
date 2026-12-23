// For a developer: `npm run dev` brings a local Postgres to this version's number, and starts Next.js at
// http://localhost:3000. Another port may be given as an argument, and another folder that holds the settings files
// and the reader's files. In this folder it makes the reader's files first (reader.ts); in another one it takes those that are there.
//
// Settings come from the environment, else from .env.development.local, else from .env.development (settings.ts).
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { migrate } from "../database/migrate.ts";
import { openRun, startSettings } from "../shared/development.ts";
import { latestIn } from "../shared/reader-files.ts";
import { orStop, StartProblem } from "../shared/start.ts";
import { makeReader } from "./reader.ts";
import { makeLocalFiles, readFiles, refuseOldFiles } from "./settings.ts";

const here = fileURLToPath(new URL("../", import.meta.url));
const [port = "3000", folder = here] = process.argv.slice(2);

await orStop(() => {
  refuseOldFiles(folder);
  makeLocalFiles(["development"], folder);
  readFiles(folder, process.env);
});
process.env.LEAFPEEK_ADDRESS = `http://localhost:${port}`;
const reader = resolve(folder, "reader");
process.env.LEAFPEEK_READER = reader;
process.env.NEXT_TELEMETRY_DISABLED = "1";

await orStop(async () => {
  // Written over whatever a settings file holds: only this run can answer for itself.
  process.env.LEAFPEEK_DEVELOPMENT_RUN = await openRun();
  const { database } = await startSettings(process.env).catch((error) => {
    if (error instanceof StartProblem) error.message += "\nThe settings of `npm run dev` belong in official-web-app/.env.development.local.";
    throw error;
  });
  await migrate(database);
});

if (folder === here) makeReader(reader);
process.env.LEAFPEEK_READER_VERSION = latestIn(reader) ?? "";

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const program = spawn(process.execPath, [next, "dev", "-H", "localhost", "-p", port], { cwd: here, stdio: "inherit" });

// When this program is asked to stop, Next.js is stopped, and this program ends after it.
for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, () => program.kill("SIGTERM"));
program.once("exit", (code) => { process.exitCode = code ?? 0; });
