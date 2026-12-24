// What the container runs (the spec's section 9): it works out the app's version, puts the reader's files into their volume, brings the database to
// this version's number, and then runs Next.js until it ends or the container is asked to stop. The port is 3000 unless another is given.
// The second argument is the volume's folder; without one, as in tests, no file of the reader is copied.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { migrate } from "../database/migrate.ts";
import { startSettings } from "../shared/development.ts";
import { log } from "../shared/log.ts";
import { latestIn } from "../shared/reader-files.ts";
import { orStop, StartProblem } from "../shared/start.ts";
import { versionOf } from "../shared/version.ts";
import { administratorKey } from "./key.ts";
import { withReader } from "./reader.ts";

const [port = "3000", volume] = process.argv.slice(2);

/** Milliseconds that Next.js has to stop. It waits for every request it is answering, and one can wait 15 seconds for the
 * sign-in program. compose.app.yaml gives the container 10 seconds. */
const STOP_LIMIT = 7000;

const folder = fileURLToPath(new URL("../", import.meta.url));
const reader = join(folder, "reader"); // the image's own version

// With it the app deletes an account whose player asks for that. Next.js needs the key alone, so its own environment does not hold the secret. That is no wall: both run as the same user.
const { LEAFPEEK_SECRET } = process.env;
if (LEAFPEEK_SECRET) process.env.SUPABASE_SECRET_KEY = administratorKey(LEAFPEEK_SECRET);
delete process.env.LEAFPEEK_SECRET;

await orStop(async () => {
  if (process.env.SUPABASE_SECRET_KEY === "made-by-container-start-ts") throw new StartProblem("LEAFPEEK_SECRET is missing, and without it no account can be deleted. compose.app.yaml hands it to this container.");
  const { database } = await startSettings(process.env);
  process.env.LEAFPEEK_VERSION = versionOf(join(folder, ".next"), reader); // Next.js gets this program's environment
  process.env.LEAFPEEK_READER_VERSION = latestIn(reader) ?? "";
  const change = () => migrate(database);
  await (volume ? withReader(reader, volume, change) : change());
});

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const program = spawn(process.execPath, [next, "start", "-p", port], { cwd: folder, stdio: "inherit" });

let late: NodeJS.Timeout | undefined; // set once this program was asked to stop
for (const signal of ["SIGINT", "SIGTERM"] as const) {
  process.on(signal, () => {
    if (late) return;
    program.kill("SIGTERM");
    late = setTimeout(() => {
      log("Next.js did not stop in time, and was ended by force");
      program.kill("SIGKILL");
    }, STOP_LIMIT);
  });
}
program.once("exit", (code) => {
  if (!late) log("Next.js has ended, so everything stops");
  clearTimeout(late);
  process.exitCode = late ? 0 : code ?? 1; // no code: a signal ended it
});
