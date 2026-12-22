// The settings of both programs and of the migration step, read from the environment when a program starts (the spec's section 3).
import { StartProblem } from "./start.ts";

export type Settings = {
  address: string; // equal to its own origin, so it can be compared with a browser's Origin
  secret: string;
  database: string;
  discordId: string;
  discordSecret: string;
  sessionAddress: string | undefined; // only in development: where a page finds the WebSocket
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
  const discordId = read("DISCORD_CLIENT_ID", fromPortal, (value) =>
    /^\d{17,20}$/.test(value) ? undefined : `must be 17 to 20 digits. ${fromPortal}`);
  const discordSecret = read("DISCORD_CLIENT_SECRET", fromPortal, (value) =>
    /^\S{20,}$/.test(value) ? undefined : `must be at least 20 characters with no space. ${fromPortal}`);
  const sessionAddress = environment.LEAFPEEK_SESSION_ADDRESS || undefined;
  if (sessionAddress && !/^ws:\/\/localhost:\d{1,5}\/ws$/.test(sessionAddress)) {
    problems.push("LEAFPEEK_SESSION_ADDRESS is only for development, as in ws://localhost:3001/ws. Remove it.");
  }
  for (const name of Object.keys(environment).filter((name) => name.startsWith("BETTER_AUTH_"))) {
    problems.push(`${name} must not be set, because it would change how sign-in works. Remove it.`);
  }

  if (problems.length > 0) throw new StartProblem(problems.join("\n"));
  return { address, secret, database, discordId, discordSecret, sessionAddress };
}
