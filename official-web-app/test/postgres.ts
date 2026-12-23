// A Postgres that only the tests use: made in a temporary folder or in Docker, on a free port, and thrown away (keep-postgres.ts).
import { spawnSync } from "node:child_process";
import { runFile, type Program } from "./program.ts";

const NEEDED = "These tests need Postgres 17 or newer, with initdb, postgres and pg_ctl on the PATH (on a Mac: brew install postgresql@17), or Docker running. Neither was found.";

export type Postgres = {
  /** The address of one of its databases. */
  address: (database: string) => string;
  /** Its output is Postgres's own log. */
  program: Program;
  stop: () => Promise<void>;
};

const works = (command: string, ...args: string[]) => spawnSync(command, args, { encoding: "utf8" });

function hasPostgres(): boolean {
  const version = works("initdb", "--version").stdout?.match(/(\d+)/);
  return Number(version?.[1]) >= 17 && ["postgres", "pg_ctl"].every((program) => works(program, "--version").status === 0);
}

export async function startPostgres(): Promise<Postgres> {
  const way = hasPostgres() ? "initdb" : works("docker", "version").status === 0 ? "docker" : undefined;
  if (!way) throw new Error(NEEDED);
  const program = runFile("test/keep-postgres.ts", { DOCKER_HOST: process.env.DOCKER_HOST }, way);
  const stop = () => program.endInput();
  try {
    // The image starts Postgres once to set it up, with no port, and then again.
    await program.line(way === "docker" ? /init process complete[\s\S]*ready to accept connections/ : /ready to accept connections/);
    const [, port] = await program.line(/^port (\d+)$/m);
    return { address: (database) => `postgres://leafpeek@localhost:${port}/${database}`, program, stop };
  } catch (error) {
    await stop();
    throw error;
  }
}
