// `npm run site -- prepare`: asks for the key that only the owner can get and for the address that players may write to, makes the password of the app's own user in the database, hands all
// to Vercel, and prints the text that makes the user. A secret never stands in an argument or in the output.
import { createInterface } from "node:readline/promises";
import { contactProblem } from "../../shared/settings.ts";
import { StartProblem } from "../../shared/start.ts";
import { apiFor, APP, hasSetting, makeFile, readFile, vercelFor, writeSetting, type Environment } from "./tools.ts";
import { changePassword, makeUser, newPassword, USER } from "./user.ts";

const POOLER = /^postgres(?:ql)?:\/\/postgres\.([a-z0-9]+)@(aws-\d+-[a-z0-9-]+\.pooler\.supabase\.com):6543\/postgres$/;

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

/** Asks for something that everybody may see. */
async function askShown(question: string): Promise<string> {
  const lines = createInterface({ input: process.stdin, output: process.stdout });
  try {
    return (await lines.question(question)).trim();
  } finally {
    lines.close();
  }
}

export async function prepare({ folder = APP, environment = process.env as Environment, renew = false, ask = askHidden as (question: string) => Promise<string>, askOpenly = askShown } = {}): Promise<void> {
  if (ask === askHidden && !process.stdin.isTTY) throw new StartProblem("This asks for a secret, so run it yourself, in a terminal window.");
  const say = (text: string) => process.stdout.write(`${text}\n`);
  makeFile(folder);
  const settings = readFile(folder);
  const [, project, host] = settings.SUPABASE_POOLER?.match(POOLER) ?? [];
  if (!project || !host) throw new StartProblem("SUPABASE_POOLER is missing or wrong in official-web-app/.env.site.local. It stands in official-web-app/settings/env.site.local, without a password.");
  const vercel = vercelFor(environment, settings);

  const hasKey = hasSetting(apiFor(vercel, settings), settings.VERCEL_PROJECT_ID!, "SUPABASE_SECRET_KEY");
  const key = await ask("Supabase > Project Settings > API Keys: make a new secret key, and paste it here. It is not shown." + (hasKey ? " Enter alone leaves the one that Vercel has." : "") + "\n> ");
  if (!key && !hasKey) throw new StartProblem("Vercel has no SUPABASE_SECRET_KEY yet, so the key is needed. Nothing was handed to Vercel. Run this again with it.");
  if (key && !/^sb_secret_[\w-]+$/.test(key)) throw new StartProblem("That is not a secret key: one begins with sb_secret_. Nothing was handed to Vercel.");

  const before = settings.LEAFPEEK_CONTACT;
  const contact = await askOpenly(`Whom may players write to with questions about their data? The page /privacy shows it to everybody. Two addresses have a comma between them.${before ? ` Enter alone leaves ${before}` : ""}\n> `) || before;
  if (!contact) throw new StartProblem("The site needs an address that players may write to. Nothing was handed to Vercel. Run this again with it.");
  const wrong = contactProblem(contact);
  if (wrong) throw new StartProblem(`What players may write to ${wrong} Nothing was handed to Vercel.`);

  const old = settings.LEAFPEEK_DATABASE?.match(/:([0-9a-f]{64})@/)?.[1];
  const password = renew || !old ? newPassword() : old;
  const database = `postgres://${USER}.${project}:${password}@${host}:6543/postgres`;
  writeSetting(folder, "LEAFPEEK_DATABASE", database);
  writeSetting(folder, "LEAFPEEK_CONTACT", contact);

  const hand = (name: string, value: string, ...flags: string[]) => {
    vercel(["env", "add", name, "--environment", "production", ...flags, "--force", "--yes"], { cwd: folder, input: value, silent: true });
    say(`Vercel has ${name}.`);
  };
  hand("LEAFPEEK_DATABASE", database, "--sensitive");
  hand("LEAFPEEK_CONTACT", contact);
  if (key) hand("SUPABASE_SECRET_KEY", key, "--sensitive");

  say(`\nNow open Supabase > SQL Editor, paste the lines between the two rules, and press Run. They hold no password.${renew ? "" : ` If it says that ${USER} is there already, it changed nothing. Then run the text of \`npm run site -- players\` there too: it makes the table of players, or leaves the one that is right.`}\n`);
  say(`${"-".repeat(72)}\n${(renew ? changePassword : makeUser)(password).trimEnd()}\n${"-".repeat(72)}\n`);
  say("Then run: npm run site -- deploy");
}
