// A program that a test runs: its output, its end, and that it is stopped whatever happens (`await using`).
import { spawn, type ChildProcess } from "node:child_process";
import { once } from "node:events";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import type { TestContext } from "vitest";
import { Tie } from "./tie.ts";

const SERVER = fileURLToPath(new URL("../", import.meta.url));

export class Program {
  output = "";
  /** The code the program ends with; null when a signal ended it. */
  readonly ended: Promise<number | null>;
  readonly #child: ChildProcess;
  readonly #tie: Tie | undefined;

  /** Runs it with only the variables given, and the few that any program needs: the others of this computer are nobody's business.
   * With `group`, it and all that it starts can be ended at once, by killGroup().
   * With `tie`, whose option must be among the variables, the Node programs that it started end as soon as it has. */
  constructor(command: string, args: string[], variables: Record<string, string | undefined> = {}, folder = SERVER, group = false, tie?: Tie) {
    const { PATH, HOME, TMPDIR, TMP, TEMP, SystemRoot, ProgramFiles } = process.env; // on Windows Docker finds its "compose" by the last one
    const env = { PATH, HOME, TMPDIR, TMP, TEMP, SystemRoot, ProgramFiles, ...variables } as unknown as NodeJS.ProcessEnv;
    this.#child = spawn(command, args, { cwd: folder, env, stdio: ["pipe", "pipe", "pipe"], detached: group });
    for (const stream of [this.#child.stdout!, this.#child.stderr!]) stream.setEncoding("utf8").on("data", (text) => { this.output += text; });
    this.#tie = tie;
    this.#child.once("exit", () => tie?.cut()); // the programs it started may hold its output open, and "close" waits for that
    this.ended = new Promise((resolve, reject) => { this.#child.once("close", resolve).once("error", reject); });
    this.ended.catch(() => undefined); // a test that does not wait for the end is not failed by it
  }

  /** The first match in the output, now or as soon as it is written. Fails when the program ends without it. */
  async line(pattern: RegExp): Promise<RegExpMatchArray> {
    const over = this.ended.then(() => true);
    for (;;) {
      const found = this.output.match(pattern);
      if (found) return found;
      const heard = new AbortController(); // takes away the listener of the stream that said nothing
      const more = Promise.race([this.#child.stdout!, this.#child.stderr!].map((stream) => once(stream, "data", { signal: heard.signal })))
        .then(() => false, () => false).finally(() => heard.abort());
      if (await Promise.race([more, over]) && !pattern.test(this.output)) throw new Error(`the program ended without ${pattern}:\n${this.output}`);
    }
  }

  /** Ends its standard input, for a program that stops then, and waits for its end. */
  async endInput(): Promise<void> {
    this.#child.stdin!.end();
    await this.ended;
  }

  /** Writes to its standard input. */
  write(text: string): void {
    this.#child.stdin!.write(text);
  }

  /** Does what the end of the test's process does to a program of runTied(), and waits for its end. */
  async cutTie(): Promise<void> {
    this.#tie!.cut();
    await this.ended;
  }

  /** The process number of the program that this one, of runTied(), started with this file. */
  async started(file: RegExp): Promise<number> {
    return (await this.#tie!.startedBy(this.pid, file)).pid;
  }

  get pid(): number {
    return this.#child.pid!;
  }

  signal(signal: NodeJS.Signals): void {
    this.#child.kill(signal);
  }

  /** Ends it and all that it started by force, as when a terminal's window is closed or the computer fails. */
  async killGroup(): Promise<void> {
    process.kill(-this.pid, "SIGKILL");
    await this.ended;
  }

  async stop(signal: NodeJS.Signals = "SIGTERM"): Promise<void> {
    this.signal(signal);
    const late = setTimeout(() => this.signal("SIGKILL"), 10_000);
    await this.ended.finally(() => clearTimeout(late));
  }

  async [Symbol.asyncDispose](): Promise<void> {
    await this.stop();
  }
}

/** One of the server's own files, run by Node as in production. */
export function runFile(file: string, variables: Record<string, string | undefined>, ...args: string[]): Program {
  return new Program(process.execPath, [file, ...args], variables);
}

/** The same, but it ends when the test's process is gone, and so does every Node program that it starts (end-with-test.mjs). */
export function runTied(file: string, { NODE_OPTIONS = "", ...variables }: Record<string, string | undefined>, ...args: string[]): Program {
  const tie = new Tie();
  return new Program(process.execPath, [file, ...args], { ...variables, NODE_OPTIONS: `${NODE_OPTIONS} ${tie.option}` }, SERVER, false, tie);
}

/** Skips a test of what a program does when it is asked to stop. */
export function needsSigterm(test: TestContext): void {
  test.skip(process.platform === "win32", "Windows has no SIGTERM: `kill` ends a program there before it can do anything. The server runs in a Linux container.");
}

/** `next start` on a free port, as in production. */
export function runNext(variables: Record<string, string | undefined>): Program {
  const next = createRequire(import.meta.url).resolve("next/dist/bin/next");
  return new Program(process.execPath, [next, "start", "-H", "127.0.0.1", "-p", "0"], { NEXT_TELEMETRY_DISABLED: "1", ...variables });
}
