// Runs a Postgres for a test and throws it away when its standard input ends. That happens when the test closes it, and also
// when the test's process is killed, so an interrupted run leaves no container, no program and no folder behind.
// Called with `initdb` or `docker`, by postgres.ts, which waits for the lines this writes.
import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer, type AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";

const IMAGE = "postgres:18.7"; // the version that the server's own Compose file will use
// The spec's section 7: Postgres's own log holds no rows and no statements. The last one only makes the tests quicker.
const SETTINGS = ["log_error_verbosity=terse", "log_min_error_statement=panic", "fsync=off"].flatMap((setting) => ["-c", setting]);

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
if (process.argv[2] === "initdb") {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  process.stdout.write(`folder ${folder}\n`);
  try {
    execFileSync("initdb", ["-D", folder, "-U", "leafpeek", "--auth=trust", "--encoding=UTF8", "--no-sync"], { stdio: ["ignore", "ignore", "inherit"] });
    const postgres = spawn("postgres", ["-D", folder, "-p", String(port), "-c", "listen_addresses=127.0.0.1", "-c", "unix_socket_directories=", ...SETTINGS],
      { stdio: ["ignore", "inherit", "inherit"], env: { ...process.env, LC_ALL: "C" } });
    await keep(postgres, () => {
      // Postgres's own way to stop, which works on Windows too. It ends when all of Postgres's programs have ended: Windows removes no file that one of them
      // holds open, and a signal ends only the first of them there.
      try {
        execFileSync("pg_ctl", ["stop", "-D", folder, "-m", "immediate"], { stdio: "ignore" });
      } catch {
        postgres.kill("SIGQUIT"); // it was still starting, or has ended by itself
      }
    });
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
} else {
  const name = `leafpeek-test-${randomBytes(6).toString("hex")}`;
  // Made first and then started, so that there is always a container to remove.
  execFileSync("docker", ["create", "--name", name, "-e", "POSTGRES_USER=leafpeek", "-e", "POSTGRES_HOST_AUTH_METHOD=trust",
    "-p", `127.0.0.1:${port}:5432`, IMAGE, ...SETTINGS], { stdio: ["ignore", "ignore", "inherit"] });
  const remove = () => execFileSync("docker", ["rm", "--force", "--volumes", name], { stdio: "ignore" });
  await keep(spawn("docker", ["start", "--attach", name], { stdio: ["ignore", "inherit", "inherit"] }), remove);
}
