// The settings of both programs and of the migration step, read from the environment when a program starts (the spec's section 3).
import { StartProblem } from "./start.ts";

export type Settings = {
  address: string; // equal to its own origin, so it can be compared with a browser's Origin
  secret: string;
  database: string;
  discordId: string | undefined; // neither is needed when one can sign in with a name alone
  discordSecret: string | undefined;
  sessionAddress: string | undefined; // only in development: where a page finds the WebSocket
  nameSignIn: boolean; // whether one signs in by typing any name: only in local development
};

const MAKE_ONE = "Make one with: openssl rand -hex 32";

const strong = (secret: string) => /^[0-9a-f]{64}$/i.test(secret) && new Set(secret.toLowerCase()).size >= 8;

function addressProblem(address: string): string | undefined {
  const url = URL.parse(address);
  if (!url || !(url.protocol === "https:" || (url.protocol === "http:" && url.hostname === "localhost"))) {
    return "must begin with https:// and be the address players open. Only http://localhost may do without.";
  }
  if (url.origin !== address) {
    return `must be written as ${url.origin}. In Docker it comes from LEAFPEEK_DOMAIN: use small letters and nothing but the domain.`;
  }
}

function databaseProblem(database: string, secret: string | undefined): string | undefined {
  const url = URL.parse(database);
  if (!url || !["postgres:", "postgresql:"].includes(url.protocol)) return "must be an address that begins with postgres://.";
  // pg lets what follows a "?" win over the host, the password and the limits that we give it.
  if (url.search) return 'must end with the database\'s name, with no "?" after it.';
  if (url.hostname === "localhost") return;
  if (!strong(url.password)) return `needs a password of 64 hexadecimal digits. In Docker it comes from LEAFPEEK_DATABASE_PASSWORD. ${MAKE_ONE}`;
  if (url.password.toLowerCase() === secret?.toLowerCase()) return `has the same password as LEAFPEEK_SECRET. Use two different ones. ${MAKE_ONE}`;
}

export const NOT_STARTED_BY_DEV = "it was not started by `npm run dev`";

export const nameSignInRefused = (reasons: string[]) =>
  `LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody, so it works only with \`npm run dev\`, on one's own computer. This program does not start with it: ${reasons.join("; ")}. Remove it.`;

/** What keeps signing in with a name alone from being on, or nothing. Whether the run is really there is asked at the start of a
 * program (development.ts). */
function nameSignInProblem(environment: Record<string, string | undefined>): string | undefined {
  if (environment.LEAFPEEK_NAME_SIGN_IN !== "yes") return "LEAFPEEK_NAME_SIGN_IN must be yes, or not be there at all. It is only for `npm run dev`.";
  const url = URL.parse(environment.LEAFPEEK_ADDRESS ?? "");
  const reasons = [
    // The second is written into the code by `next build`, whatever the environment says.
    (environment.NODE_ENV === "production" || process.env.NODE_ENV === "production") && "it runs in production mode",
    !environment.LEAFPEEK_DEVELOPMENT_RUN && NOT_STARTED_BY_DEV,
    !(url?.protocol === "http:" && url.hostname === "localhost") && "LEAFPEEK_ADDRESS does not begin with http://localhost",
    URL.parse(environment.LEAFPEEK_DATABASE ?? "")?.hostname !== "localhost" && "LEAFPEEK_DATABASE is not on localhost",
  ].filter((reason) => reason !== false);
  if (reasons.length > 0) return nameSignInRefused(reasons);
}

/** The settings, or a StartProblem with a sentence for each setting that is wrong. No sentence holds a secret. */
export function readSettings(environment: Record<string, string | undefined>): Settings {
  const problems: string[] = [];
  const read = (name: string, whatToDo: string, problem: (value: string) => string | undefined): string => {
    const value = environment[name] ?? "";
    const wrong = value === "" ? `is missing. ${whatToDo}` : problem(value);
    if (wrong) problems.push(`${name} ${wrong}`);
    return value;
  };
  const fromPortal = "Copy it from your application in Discord's developer portal.";

  const address = read("LEAFPEEK_ADDRESS", "Set it to the address players open, such as https://play.example.", addressProblem);
  const secret = read("LEAFPEEK_SECRET", MAKE_ONE, (value) =>
    strong(value) ? undefined : `must be 64 hexadecimal digits, at least 8 of them different. ${MAKE_ONE}`);
  const database = read("LEAFPEEK_DATABASE", "Set it to the address of the Postgres database.", (value) => databaseProblem(value, secret));
  const nameSignIn = Boolean(environment.LEAFPEEK_NAME_SIGN_IN);
  const nameProblem = nameSignIn && nameSignInProblem(environment);
  if (nameProblem) problems.push(nameProblem);
  // One of them alone is a mistake, so it is still looked at.
  const withDiscord = !nameSignIn || Boolean(environment.DISCORD_CLIENT_ID || environment.DISCORD_CLIENT_SECRET);
  const discordId = !withDiscord ? undefined : read("DISCORD_CLIENT_ID", fromPortal, (value) =>
    /^\d{17,20}$/.test(value) ? undefined : `must be 17 to 20 digits. ${fromPortal}`);
  const discordSecret = !withDiscord ? undefined : read("DISCORD_CLIENT_SECRET", fromPortal, (value) =>
    /^\S{20,}$/.test(value) ? undefined : `must be at least 20 characters with no space. ${fromPortal}`);
  const sessionAddress = environment.LEAFPEEK_SESSION_ADDRESS || undefined;
  if (sessionAddress && !/^ws:\/\/localhost:\d{1,5}\/ws$/.test(sessionAddress)) {
    problems.push("LEAFPEEK_SESSION_ADDRESS is only for development, as in ws://localhost:3001/ws. Remove it.");
  }
  for (const name of Object.keys(environment).filter((name) => name.startsWith("BETTER_AUTH_"))) {
    problems.push(`${name} must not be set, because it would change how sign-in works. Remove it.`);
  }

  if (problems.length > 0) throw new StartProblem(problems.join("\n"));
  return { address, secret, database, discordId, discordSecret, sessionAddress, nameSignIn };
}
