// The settings files of this computer. For each environment there are two: .env.<environment>, which Git tracks and which holds no
// secret, and .env.<environment>.local, which Git ignores and which holds this computer's own values and secrets. `npm run settings`
// makes the second kind where it is missing, out of the patterns in settings/. Docker reads the production ones by itself (compose.yaml).
import { chmodSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseEnv } from "node:util";
import { orStop, StartProblem } from "../shared/start.ts";

const APP = fileURLToPath(new URL("../", import.meta.url));

/** development is `npm run dev`; production is Docker. */
export const ENVIRONMENTS = ["development", "production"] as const;

/** Makes the files that are missing, with every setting empty, for their owner's eyes alone. One that is there is not even opened. */
export function makeLocalFiles(environments: readonly (typeof ENVIRONMENTS)[number][], folder = APP): void {
  for (const environment of environments) {
    const file = join(folder, `.env.${environment}.local`);
    try {
      // "wx" makes the file or fails: nothing can come in between a look and the making.
      writeFileSync(file, readFileSync(join(APP, `settings/env.${environment}.local`)), { flag: "wx", mode: 0o600 });
      chmodSync(file, 0o600); // also where the system's own rule takes away from the mode
      process.stdout.write(`Made official-web-app/.env.${environment}.local. Fill in what it asks for.\n`);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
    }
  }
}

/** The settings that may be missing where one runs `npm run dev`. */
const MAY_BE_MISSING = ["LEAFPEEK_NAME_SIGN_IN", "DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET"];

/** Adds to the environment what the files of development hold, this computer's own before the tracked one. An empty value counts as
 * none, wherever it stands. A setting that is empty or missing in all places is added as empty: Next.js reads the same files by itself,
 * by rules of its own and again at each change, and leaves alone what the environment has. So a change counts at the next start,
 * for the migration and for Next.js, and not at once for one of them. */
export function readFiles(folder: string, environment: Record<string, string | undefined>): void {
  const files = [".env.development.local", ".env.development"].map((name) => join(folder, name)).filter((path) => existsSync(path))
    .map((path) => parseEnv(readFileSync(path, "utf8")));
  for (const file of files) for (const [name, value] of Object.entries(file)) environment[name] ||= value;
  // Next.js puts other text in the place of $NAME, in every setting that a file names, also when the value comes from the environment.
  const odd = [...new Set(files.flatMap((file) => Object.keys(file)))].filter((name) => environment[name]!.includes("$"));
  if (odd.length > 0) throw new StartProblem(odd.map((name) => `${name} must not hold a $, which Next.js reads in a way of its own. In an address, write %24.`).join("\n"));
  for (const name of MAY_BE_MISSING) environment[name] ??= "";
}

/** Fails when a file is there that the app read before 2026-12-22, or one that only Next.js would read. */
export function refuseOldFiles(folder: string): void {
  const old = [".env", ".env.local"].filter((name) => existsSync(join(folder, name)));
  if (old.length > 0) {
    throw new StartProblem(old.map((name) => `official-web-app/${name} is not used any more. Move what it holds to official-web-app/.env.development.local, ` +
      "for `npm run dev`, or to official-web-app/.env.production.local, for Docker. Then delete it.").join("\n"));
  }
}

if (import.meta.main) {
  await orStop(() => {
    makeLocalFiles(ENVIRONMENTS);
    refuseOldFiles(APP);
  });
}
