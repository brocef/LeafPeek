// What the commands of the official site share: its settings file, and running other programs.
import { spawnSync } from "node:child_process";
import { chmodSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseEnv } from "node:util";
import { SITE } from "../../shared/settings.ts";
import { StartProblem } from "../../shared/start.ts";

export const APP = fileURLToPath(new URL("../../", import.meta.url));
export { SITE };

export type Environment = Record<string, string | undefined>;

const fileIn = (folder: string) => join(folder, ".env.site.local");

/** Makes the settings file when it is missing, for its owner's eyes alone. */
export function makeFile(folder: string): void {
  try {
    writeFileSync(fileIn(folder), readFileSync(join(APP, "settings/env.site.local")), { flag: "wx", mode: 0o600 });
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
  }
}

export function readFile(folder: string): Environment {
  try {
    return parseEnv(readFileSync(fileIn(folder), "utf8"));
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
    throw new StartProblem("official-web-app/.env.site.local is missing. `npm run site -- prepare` makes it.");
  }
}

/** Writes one setting into the file, in the place of its line. */
export function writeSetting(folder: string, name: string, value: string): void {
  const text = readFileSync(fileIn(folder), "utf8");
  const line = `${name}=${value}`;
  const pattern = new RegExp(`^${name}=.*$`, "m");
  writeFileSync(fileIn(folder), pattern.test(text) ? text.replace(pattern, () => line) : `${text.trimEnd()}\n${line}\n`);
  chmodSync(fileIn(folder), 0o600);
}

type Options = {
  cwd?: string;
  env: Environment;
  input?: string; // for its standard input
  take?: boolean; // gives back what it writes to its standard output, in place of showing it
  silent?: boolean; // shows nothing of it at all
};

/** Runs a program to its end, and fails when that is a bad one. The sentence names `what`, and nothing that the program said. */
export function run(what: string, command: string, args: string[], { cwd, env, input, take = false, silent = false }: Options): string {
  const { status, stdout } = spawnSync(command, args, {
    cwd, input, encoding: "utf8", env: env as NodeJS.ProcessEnv, maxBuffer: 64 * 1024 * 1024,
    stdio: [input === undefined ? "ignore" : "pipe", take || silent ? "pipe" : "inherit", silent ? "pipe" : "inherit"],
  });
  if (status !== 0) throw new StartProblem(`${what} failed${status === null ? "" : ` (code ${status})`}.`);
  return stdout ?? "";
}

/** The environment for other programs: without this app's settings, and without what `npm run` adds, which would lead an npm in another folder astray. */
export const forOthers = (environment: Environment): Environment =>
  Object.fromEntries(Object.entries(environment).filter(([name]) => !/^(LEAFPEEK_(?!READER_DOWNLOADS$)|DISCORD_|SUPABASE_|npm_)/.test(name)));

export type Vercel = (args: string[], options?: Omit<Options, "env"> & { env?: Environment }) => string;

export type Api = (path: string) => unknown;

/** Asks Vercel's own interface for programs (vercel.com/docs/rest-api), for the site's team. The path may hold a `?` already. An answer can hold secrets, so nothing of it is shown, not
 * even when it cannot be read. */
export const apiFor = (vercel: Vercel, { VERCEL_ORG_ID }: Environment): Api => (path) => {
  const said = vercel(["api", `${path}${path.includes("?") ? "&" : "?"}teamId=${VERCEL_ORG_ID}`, "--raw"], { silent: true });
  try {
    return JSON.parse(said);
  } catch {
    throw new StartProblem("The answer of `vercel api` could not be read.");
  }
};

/** Whether Vercel has a setting of this name for the site. */
export function hasSetting(api: Api, project: string, wanted: string): boolean {
  const answer = api(`/v10/projects/${project}/env`) as { envs?: Setting[] } | Setting[]; // its documentation names both forms
  return (Array.isArray(answer) ? answer : answer.envs ?? []).some(({ key, target }) => key === wanted && [target].flat().includes("production"));
}
type Setting = { key: string; target?: string | string[] };

const OLDEST = [65, 12]; // from here on `vercel curl` never hands its secret on to another site

/** The program `vercel`, for the site's own project. Fails when it is missing, too old, or signed in nowhere. */
export function vercelFor(environment: Environment, settings: Environment): Vercel {
  const { VERCEL_PROJECT_ID, VERCEL_ORG_ID } = settings;
  if (!VERCEL_PROJECT_ID || !VERCEL_ORG_ID) throw new StartProblem("VERCEL_PROJECT_ID or VERCEL_ORG_ID is missing in official-web-app/.env.site.local. Both stand in official-web-app/settings/env.site.local.");
  const env = { ...forOthers(environment), VERCEL_PROJECT_ID, VERCEL_ORG_ID, VERCEL_TELEMETRY_DISABLED: "1" };
  const vercel: Vercel = (args, options = {}) => run(`\`vercel ${args[0]}\``, "vercel", args, { ...options, env: { ...env, ...options.env } });

  let version: number[] = [];
  try {
    version = vercel(["--version"], { silent: true }).match(/(\d+)\.(\d+)\.\d+/)?.slice(1).map(Number) ?? [];
  } catch { /* it is not there, which is said below */ }
  const [major = 0, minor = 0] = version;
  if (major < OLDEST[0]! || (major === OLDEST[0] && minor < OLDEST[1]!)) {
    throw new StartProblem(`This needs the program \`vercel\`, ${OLDEST.join(".")} or newer. Install it with: npm install -g vercel@latest`);
  }
  try {
    vercel(["whoami"], { silent: true });
  } catch {
    throw new StartProblem("`vercel` is not signed in. Run: vercel login");
  }
  return vercel;
}
