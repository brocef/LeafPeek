// `npm run site -- prepare`: asks for the two things that only the owner can get, makes the password of the app's own user in the database, hands
// the settings to Vercel, and prints the text that makes the user. A secret never stands in an argument or in the output.
import { createInterface } from "node:readline/promises";
import { StartProblem } from "../../shared/start.ts";
import { APP, makeFile, readFile, SITE, vercelFor, writeSetting, type Environment } from "./tools.ts";
import { changePassword, makeUser, newPassword, USER } from "./user.ts";

const POOLER = /^postgres(?:ql)?:\/\/postgres\.([a-z0-9]+)(?::.*)?@(aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com):\d+\/postgres(?:\?.*)?$/;

export type Questions = { plain: (question: string) => Promise<string>; hidden: (question: string) => Promise<string> };

type Input = Pick<NodeJS.ReadStream, "isTTY" | "setRawMode" | "setEncoding" | "on" | "off" | "resume" | "pause">;

/** Asks for a secret. Nothing of what is typed or pasted is shown. */
export function askHidden(question: string, input: Input = process.stdin, output: Pick<NodeJS.WriteStream, "write"> = process.stdout): Promise<string> {
  return new Promise((resolve, reject) => {
    let typed = "";
    const end = (finish: () => void) => {
      input.off("data", hear);
      input.setRawMode(false);
      input.pause();
      output.write("\n");
      finish();
    };
    const hear = (text: string) => {
      for (const letter of text) {
        if (letter === "\r" || letter === "\n") return end(() => resolve(typed.trim()));
        if (letter === "\u0003" || letter === "\u0004") return end(() => reject(new StartProblem("Stopped.")));
        if (letter === "\u007f" || letter === "\b") typed = typed.slice(0, -1);
        else if (letter >= " ") typed += letter;
      }
    };
    input.setRawMode(true); // the terminal itself then shows nothing either
    output.write(question);
    input.setEncoding("utf8");
    input.on("data", hear);
    input.resume();
  });
}

async function askPlain(question: string): Promise<string> {
  const lines = createInterface({ input: process.stdin, output: process.stdout });
  try {
    return (await lines.question(question)).trim();
  } finally {
    lines.close();
  }
}

export async function prepare({ folder = APP, environment = process.env as Environment, renew = false, questions = { plain: askPlain, hidden: askHidden } } = {}): Promise<void> {
  if (questions.hidden === askHidden && !process.stdin.isTTY) throw new StartProblem("This asks for a secret, so run it yourself, in a terminal window.");
  const say = (text: string) => process.stdout.write(`${text}\n`);
  makeFile(folder);
  const settings = readFile(folder);
  const vercel = vercelFor(environment, settings);

  const address = settings.SUPABASE_POOLER || await questions.plain("Supabase > Connect > Transaction pooler: paste the address as it stands there, with [YOUR-PASSWORD] in it.\n> ");
  const [, project, host] = address.match(POOLER) ?? [];
  if (!project || !host) throw new StartProblem("That is not the address of the pooler. It looks like postgresql://postgres.<word>:[YOUR-PASSWORD]@aws-<number>-<region>.pooler.supabase.com:6543/postgres");
  // Written anew, so that a password that somebody put in does not get into the file.
  writeSetting(folder, "SUPABASE_POOLER", `postgresql://postgres.${project}:[YOUR-PASSWORD]@${host}:6543/postgres`);

  const key = await questions.hidden("Supabase > Project Settings > API Keys: make a new secret key, and paste it here. It is not shown. Enter alone leaves the one that Vercel has.\n> ");
  if (key && !/^sb_secret_[\w-]+$/.test(key)) throw new StartProblem("That is not a secret key: one begins with sb_secret_. Nothing was handed to Vercel.");

  const old = settings.LEAFPEEK_DATABASE?.match(/:([0-9a-f]{64})@/)?.[1];
  const password = renew || !old ? newPassword() : old;
  const database = `postgres://${USER}.${project}:${password}@${host}:6543/postgres`;
  writeSetting(folder, "LEAFPEEK_DATABASE", database);

  const hand = (name: string, value: string, type: "--sensitive" | "--no-sensitive") => {
    vercel(["env", "add", name, "--environment", "production", type, "--force", "--yes"], { cwd: folder, input: value, silent: true });
    say(`Vercel has ${name}.`);
  };
  hand("LEAFPEEK_DATABASE", database, "--sensitive");
  if (key) hand("SUPABASE_SECRET_KEY", key, "--sensitive");
  hand("LEAFPEEK_ADDRESS", SITE, "--no-sensitive");

  say(`\nNow open Supabase > SQL Editor, paste the lines between the two rules, and press Run. They hold no password.${renew ? "" : ` If it says that ${USER} is there already, all is well.`}\n`);
  say(`${"-".repeat(72)}\n${(renew ? changePassword : makeUser)(password).trimEnd()}\n${"-".repeat(72)}\n`);
  say("Then run: npm run site -- deploy");
}
