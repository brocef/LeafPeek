// A Postgres of a test's own, for one that stops it or reads its log: in Docker, on a free port, and thrown away (keep-postgres.ts).
import { runFile, type Program } from "./program.ts";

export type Postgres = {
  /** The address of one of its databases. */
  address: (database: string) => string;
  /** Its output is Postgres's own log. */
  program: Program;
  stop: () => Promise<void>;
};

/** @param kind "talkative" writes the rows and statements that it refuses into its log, as Supabase's does. "supabase" is the Postgres that Supabase runs, with its users and its schema "auth". Its address is that of the user `postgres`,
 * as whom the SQL Editor works */
export async function startPostgres(kind: "plain" | "talkative" | "supabase" = "plain"): Promise<Postgres> {
  const user = kind === "supabase" ? "postgres:only-for-development" : "leafpeek";
  const program = runFile("test/keep-postgres.ts", { DOCKER_HOST: process.env.DOCKER_HOST }, kind);
  const stop = () => program.endInput();
  try {
    // The image starts Postgres once to set it up, with no port, and then again.
    await program.line(/init process complete[\s\S]*ready to accept connections/);
    const [, port] = await program.line(/^port (\d+)$/m);
    return { address: (database) => `postgres://${user}@localhost:${port}/${database}`, program, stop };
  } catch (error) {
    await stop();
    throw error;
  }
}
