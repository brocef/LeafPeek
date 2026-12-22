// For a developer: `npm run dev` brings a local Postgres to this version's number, and starts both programs, Next.js
// at http://localhost:3000 and the session program at port 3001. Two other ports may be given as arguments.
//
// Settings come from the environment, and those that are not there from .env in this folder, which Git ignores.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { migrate } from "../database/migrate.ts";
import { openRun, startSettings } from "../shared/development.ts";
import { orStop } from "../shared/start.ts";

const [port = "3000", sessionPort = "3001"] = process.argv.slice(2);
const here = fileURLToPath(new URL("../", import.meta.url));

if (existsSync(`${here}.env`)) process.loadEnvFile(`${here}.env`);
process.env.LEAFPEEK_DATABASE ||= "postgres://localhost/leafpeek";
process.env.LEAFPEEK_ADDRESS = `http://localhost:${port}`;
process.env.LEAFPEEK_SESSION_ADDRESS = `ws://localhost:${sessionPort}/ws`;
process.env.NEXT_TELEMETRY_DISABLED = "1";

await orStop(async () => {
  // Written over whatever .env holds: only this run can answer for itself.
  process.env.LEAFPEEK_DEVELOPMENT_RUN = await openRun();
  await migrate((await startSettings(process.env)).database);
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
