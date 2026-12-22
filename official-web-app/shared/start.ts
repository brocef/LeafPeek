// What stops a program at its start.
import { log } from "./log.ts";

/** Something the person who runs the server must put right. Its message is made of our own sentences, one a line, and holds no secret. */
export class StartProblem extends Error {}

/** Does the work of a program's start. When it fails, the program says why and ends: with code 2 for a StartProblem, else with 1. */
export async function orStop<T>(work: () => T | Promise<T>): Promise<T> {
  try {
    return await work();
  } catch (error) {
    const known = error instanceof StartProblem;
    if (!known) log("the start failed", { error });
    // Ends once the text is written: on some systems a pipe is written to later.
    return new Promise(() => process.stdout.write(known ? `${error.message}\n` : "", () => process.exit(known ? 2 : 1)));
  }
}
