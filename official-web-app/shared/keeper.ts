// The program that saves what the Development plugin collects (rust/keeper/ of the repository), and how the local site speaks with it. It is started with the first request, and again with the next one after it has ended.
// It ends by itself when its input closes, so it outlives no site, whatever ended that.
import { spawn, type ChildProcess } from "node:child_process";
import { once } from "node:events";
import { existsSync } from "node:fs";
import { statfs } from "node:fs/promises";
import { dirname } from "node:path";
import { createInterface } from "node:readline";
import { shared, type Place, type Run } from "./results.ts";

type Free = (folder: string) => Promise<number>;

/** How many bytes are free on the disk of this folder, or of the nearest one above it that is there; or a text that says why nobody knows. */
export async function freeOn(folder: string, ask: Free = async (path) => { const { bavail, bsize } = await statfs(path); return bavail * bsize; }): Promise<number | string> {
  let there = folder;
  while (!existsSync(there) && dirname(there) !== there) there = dirname(there);
  try {
    return await ask(there);
  } catch (error) {
    return `the system does not say how much of the disk is free (${(error as NodeJS.ErrnoException).code ?? "no reason"})`;
  }
}

/** What the page gets instead of an answer of the keeper's: a sentence for the panel. */
const failed = (sentence: string) => JSON.stringify({ answers: [], failed: sentence });
const ENDED = "The program that saves has ended: it may still have been saved. The next try starts it again.";

/** The program as it runs. */
class Keeper {
  readonly #child: ChildProcess;
  readonly #lines: AsyncIterator<string>;
  readonly #ready: Promise<unknown>;
  over = false;

  constructor([command, ...args]: string[]) {
    this.#child = spawn(command!, args, { stdio: ["pipe", "pipe", "inherit"], windowsHide: true });
    const over = () => { this.over = true; };
    this.#child.once("exit", over).once("error", over);
    this.#child.stdin!.on("error", over); // it ended while it was being told something
    this.#lines = createInterface({ input: this.#child.stdout! })[Symbol.asyncIterator]();
    this.#ready = this.#line(); // where it takes the tasks from and where it saves: scripts/dev.ts has shown that already
  }

  /** Its next line. Nothing once it has ended. */
  async #line(): Promise<string | undefined> {
    const { done, value } = await this.#lines.next();
    if (done) this.over = true;
    return done ? undefined : value;
  }

  /** Its answer. Nobody gives up here: only the panel does. */
  async answer(bytes: Uint8Array, free: number | string): Promise<string | undefined> {
    if (await this.#ready === undefined) return undefined;
    const input = this.#child.stdin!;
    input.write(`${JSON.stringify({ length: bytes.length, free })}\n`);
    if (!input.write(bytes)) await Promise.race([once(input, "drain"), once(this.#child, "exit")]).catch(() => undefined);
    return this.#line();
  }
}

/** `did`: the last answers by the names of their requests, the oldest first. */
type Ours = { runs?: Keeper; before: Promise<unknown>; did: Map<string, string> };
const REMEMBERED = 20;

/** Has the keeper save one request, after those that came before it. One whose sender has left meanwhile is not begun, and one of a name that was done already gets the answer of then. */
export function collected(run: Run, place: Place, name: string, bytes: Uint8Array, free: Free | undefined = undefined): Promise<string> {
  const all = shared(), ours = (all.keeper ??= { before: Promise.resolve(), did: new Map() }) as Ours;
  const answer = ours.before.then(async () => {
    const did = ours.did.get(name);
    if (did !== undefined) return did;
    if (place.gone) return failed("Nothing was saved: the connection broke while it waited.");
    if (typeof run.keeper === "string") return failed(`Nothing was saved: ${run.keeper}`);
    if (!ours.runs || ours.runs.over) ours.runs = new Keeper(run.keeper);
    const answer = await ours.runs.answer(bytes, await freeOn(run.data, free)) ?? failed(ENDED);
    ours.did.set(name, answer);
    if (ours.did.size > REMEMBERED) ours.did.delete(ours.did.keys().next().value!);
    return answer;
  });
  ours.before = answer.catch(() => undefined);
  return answer;
}
