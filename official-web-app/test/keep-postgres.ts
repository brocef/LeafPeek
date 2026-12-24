// Runs a Postgres for a test and throws it away when its standard input ends. That happens when the test closes it, and also
// when the test's process is killed, so an interrupted run leaves no container behind. postgres.ts
// calls it, and waits for the lines this writes. The argument is one of KINDS.
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { createServer, type AddressInfo } from "node:net";

/** What Docker is given: settings of the container, the image, and the command where it is not the image's own. */
const KINDS = {
  plain: { settings: ["-e", "POSTGRES_USER=leafpeek", "-e", "POSTGRES_HOST_AUTH_METHOD=trust"], image: ["postgres:18.7"] }, // as in the Dockerfile
  talkative: { settings: ["-e", "POSTGRES_USER=leafpeek", "-e", "POSTGRES_HOST_AUTH_METHOD=trust"], image: ["postgres:18.7"] }, // the same, with the log that Postgres writes by itself, as at Supabase
  supabase: { settings: ["-e", "POSTGRES_PASSWORD=only-for-development"], image: ["public.ecr.aws/supabase/postgres:17.6.1.167", "postgres", "-D", "/etc/postgresql"] },
};
const kind = (process.argv[2] ?? "plain") as keyof typeof KINDS;
const { settings, image } = KINDS[kind];
// The spec's section 7: Postgres's own log holds no rows and no statements. The last one only makes the tests quicker.
const SETTINGS = [...(kind === "talkative" ? [] : ["log_error_verbosity=terse", "log_min_error_statement=panic"]), "fsync=off"].flatMap((setting) => ["-c", setting]);

async function freePort(): Promise<number> {
  const server = createServer().listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  server.close();
  await once(server, "close");
  return port;
}

const over = once(process.stdin.resume(), "end");
for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, () => undefined); // the input's end is the one way to stop it

/** Waits for the test to be done, or for Postgres to end by itself, and then stops it. */
async function keep(postgres: ChildProcess, stop: () => void): Promise<void> {
  const ended = once(postgres, "close");
  await Promise.race([over, ended]);
  stop();
  await ended;
}

const port = await freePort();
process.stdout.write(`port ${port}\n`);
const name = `leafpeek-test-${randomBytes(6).toString("hex")}`;
process.stdout.write(`container ${name}\n`);
// Made first and then started, so that there is always a container to remove.
execFileSync("docker", ["create", "--name", name, ...settings, "-p", `127.0.0.1:${port}:5432`, ...image, ...SETTINGS], { stdio: ["ignore", "ignore", "inherit"] });
const remove = () => execFileSync("docker", ["rm", "--force", "--volumes", name], { stdio: "ignore" });
await keep(spawn("docker", ["start", "--attach", name], { stdio: ["ignore", "inherit", "inherit"] }), remove);
