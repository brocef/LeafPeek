// A Postgres of a test's own, for one that stops it or reads its log: in Docker, on a free port, and thrown away (keep-postgres.ts).
import { runFile, type Program } from "./program.ts";

export type Postgres = {
  /** The address of one of its databases. */
  address: (database: string) => string;
  /** Its output is Postgres's own log. */
  program: Program;
  stop: () => Promise<void>;
};

export async function startPostgres(): Promise<Postgres> {
  const program = runFile("test/keep-postgres.ts", { DOCKER_HOST: process.env.DOCKER_HOST });
  const stop = () => program.endInput();
  try {
    // The image starts Postgres once to set it up, with no port, and then again.
    await program.line(/init process complete[\s\S]*ready to accept connections/);
    const [, port] = await program.line(/^port (\d+)$/m);
    return { address: (database) => `postgres://leafpeek@localhost:${port}/${database}`, program, stop };
  } catch (error) {
    await stop();
    throw error;
  }
}
