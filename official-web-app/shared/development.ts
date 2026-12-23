// How a program knows that `npm run dev` started it, on which signing in with a name alone depends. No fixed value could say so, since
// somebody might write it into a real site's settings. So scripts/dev.ts is asked while it runs: it listens on this computer and answers
// with a random text of this one run. It gives its programs the port and the text, in LEAFPEEK_DEVELOPMENT_RUN. A value kept from
// before names a run that is over, and nobody answers for it.
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { connect, createServer, type AddressInfo } from "node:net";
import { NOT_STARTED_BY_DEV, nameSignInRefused, readSettings, type Settings } from "./settings.ts";
import { StartProblem } from "./start.ts";

/** Milliseconds for the answer of the run. It comes from this computer. */
const LIMIT = 5000;

/** For scripts/dev.ts alone: answers for this run until the program ends, and gives the value that names it. */
export async function openRun(): Promise<string> {
  const text = randomBytes(32).toString("hex");
  const server = createServer((socket) => void socket.on("error", () => undefined).end(text)).listen(0, "127.0.0.1");
  await once(server, "listening");
  server.unref(); // it keeps no program from ending
  return `${(server.address() as AddressInfo).port}/${text}`;
}

/** Whether the run that this value names is going on now. */
async function isGoingOn(run: string): Promise<boolean> {
  const [, port, text] = run.match(/^(\d{1,5})\/([0-9a-f]{64})$/) ?? [];
  if (!text || Number(port) > 65535) return false;
  const socket = connect({ host: "127.0.0.1", port: Number(port), signal: AbortSignal.timeout(LIMIT) }).setEncoding("utf8");
  try {
    let answer = "";
    for await (const part of socket) {
      answer += part;
      if (answer.length > text.length) break;
    }
    return answer === text;
  } catch {
    return false; // nobody listens there, or nothing came in time
  } finally {
    socket.destroy();
  }
}

/** The settings, for the start of a program: beside what readSettings looks at, it asks the run that the settings name. */
export async function startSettings(...[environment, more]: Parameters<typeof readSettings>): Promise<Settings> {
  const settings = readSettings(environment, more);
  if (settings.nameSignIn && !await isGoingOn(environment.LEAFPEEK_DEVELOPMENT_RUN!)) throw new StartProblem(nameSignInRefused([NOT_STARTED_BY_DEV]));
  return settings;
}
