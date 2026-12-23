// What the container runs (the spec's section 9): it works out the app's version, puts the reader's files into their volume, brings the database to
// this version's number, and then runs Next.js and the session program until one of them ends or the container is asked to stop. The ports are
// 3000 and 3001 unless others are given. The third argument is the volume's folder; without one, as in tests, no file of the reader is copied.
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { migrate } from "../database/migrate.ts";
import { startSettings } from "../shared/development.ts";
import { log } from "../shared/log.ts";
import { orStop } from "../shared/start.ts";
import { versionOf } from "../shared/version.ts";
import { withReader } from "./reader.ts";

const [port = "3000", sessionPort = "3001", volume] = process.argv.slice(2);

/** Milliseconds a program has to stop. Next.js waits for every request it is answering, and a sign-in can wait 15 seconds for
 * Discord. compose.app.yaml gives the container 10 seconds. */
const STOP_LIMIT = 7000;

const folder = fileURLToPath(new URL("../", import.meta.url));
const reader = join(folder, "reader"); // the image's own version

await orStop(async () => {
  const { database } = await startSettings(process.env);
  process.env.LEAFPEEK_VERSION = versionOf(join(folder, ".next"), reader); // both programs get this program's environment
  const change = () => migrate(database);
  await (volume ? withReader(reader, volume, change) : change());
});

const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
const programs = [{ name: "Next.js", args: [next, "start", "-p", port] }, { name: "the session program", args: ["session/main.ts", sessionPort] }]
  .map(({ name, args }) => ({ name, program: spawn(process.execPath, args, { cwd: folder, stdio: "inherit" }) }));

/** What this program ends with: 0 when it was asked to stop, else the code of the program that ended first. */
let code: number | undefined;

function stop(because: number): void {
  if (code !== undefined) return;
  code = because;
  for (const { name, program } of programs) {
    if (program.exitCode !== null || program.signalCode !== null) continue;
    program.kill("SIGTERM");
    const late = setTimeout(() => {
      log(`${name} did not stop in time, and was ended by force`);
      program.kill("SIGKILL");
    }, STOP_LIMIT);
    program.once("exit", () => clearTimeout(late));
  }
}

for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, () => stop(0));
for (const { name, program } of programs) {
  program.once("exit", (ended) => {
    if (code === undefined) log(`${name} has ended, so everything stops`);
    stop(ended ?? 1); // no code: a signal ended it
  });
}
process.once("beforeExit", () => process.exit(code)); // both have ended
