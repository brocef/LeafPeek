// The settings of the server and of the migration step, read from the environment when a program starts (the spec's section 3).
import { StartProblem } from "./start.ts";

/** The address of the official site. */
export const SITE = "https://leafpeek.app";

export type Settings = {
  address: string; // equal to its own origin, so it can be compared with a browser's Origin
  database: string;
  supabaseUrl: string;
  supabaseKey: string;
  contact?: string; // whom players may write to: an e-mail address, or one that begins with https://. Two have a comma between them
  webhook?: string; // where whoever runs the app is told that something new was reported: a Discord channel's own address, which is a secret. Without it nobody is told
  agreementSince?: string; // accounts made at this time or later are asked to agree to the terms, at the official site alone (agreement-store.ts). Without it nobody is asked
  discord: boolean; // whether one signs in with Discord: not in local development without its settings
  nameSignIn: boolean; // whether one signs in by typing any name: only in local development
};

type Environment = Record<string, string | undefined>;
/** Reads one setting, and notes a sentence when it is wrong. */
type Read = (name: string, whatToDo: string, problem: (value: string) => string | undefined) => string;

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

function databaseProblem(database: string): string | undefined {
  const url = URL.parse(database);
  if (!url || !["postgres:", "postgresql:"].includes(url.protocol)) return "must be an address that begins with postgres://.";
  // pg lets what follows a "?" win over the host, the password and the limits that we give it.
  if (url.search) return 'must end with the database\'s name, with no "?" after it.';
  if (url.hostname === "localhost") return;
  if (!strong(url.password)) return `needs a password of 64 hexadecimal digits. In Docker it comes from LEAFPEEK_DATABASE_PASSWORD. ${MAKE_ONE}`;
}

function supabaseProblem(address: string): string | undefined {
  const url = URL.parse(address);
  const isRight = url?.origin === address && (url.protocol === "https:" || (url.protocol === "http:" && ["localhost", "auth"].includes(url.hostname)));
  return isRight ? undefined : "must be your project's address, https://<its word>.supabase.co, with nothing after it. Only a sign-in program on localhost, or that of Docker, may do without https.";
}

/** Whether players can write to this. Only what needs no care in a link: no name around an e-mail address, and nothing that a mail program would take for more than the address. In a page's address
 * no # and no $: in a settings file one begins a comment, and the other a setting's name. */
const isContact = (text: string) => /^[\w.+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$/i.test(text) || (/^https:\/\/[\w.~:/?!&()*+;=%-]+$/.test(text) && URL.canParse(text));

/** What is wrong with whom players may write to, or nothing. */
export function contactProblem(contact: string): string | undefined {
  const all = contact.split(",");
  if (all.length > 2 || !all.every(isContact)) {
    return "must be an e-mail address, such as privacy@play.example, or the address of a page that begins with https:// and has no # in it. Two have a comma between them, and no space.";
  }
}

/** What is wrong with the address that takes messages for a Discord channel, or nothing. Tests have a server of their own in Discord's place, on this computer. */
function webhookProblem(webhook: string): string | undefined {
  if (/^(https:\/\/((canary|ptb)\.)?discord\.com|http:\/\/localhost:\d+)\/api\/webhooks\/\d+\/[\w-]+$/.test(webhook)) return;
  return 'must be a webhook\'s address, https://discord.com/api/webhooks/<number>/<word>, with nothing after it. Copy it at Discord: Server Settings > Integrations > Webhooks > "Copy Webhook URL".';
}

/** What is wrong with the time from which on accounts are asked to agree, or nothing. */
export function sinceProblem(since: string): string | undefined {
  const time = new Date(since);
  if (!Number.isNaN(time.getTime()) && time.toISOString().replace(".000Z", "Z") === since) return;
  return "must be a time in UTC that is written like 2027-01-10T18:00:00Z.";
}

export const NOT_STARTED_BY_DEV = "it was not started by `npm run dev`";

export const nameSignInRefused = (reasons: string[]) =>
  `LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody, so it works only with \`npm run dev\`, on one's own computer. This program does not start with it: ${reasons.join("; ")}. Remove it.`;

/** What keeps signing in with a name alone from being on, or nothing. Whether the run is really there is asked at the start of a
 * program (development.ts). */
function nameSignInProblem(environment: Environment): string | undefined {
  if (environment.LEAFPEEK_NAME_SIGN_IN !== "yes") return "LEAFPEEK_NAME_SIGN_IN must be yes, or not be there at all. It is only for `npm run dev`.";
  const url = URL.parse(environment.LEAFPEEK_ADDRESS ?? "");
  const reasons = [
    // The second is written into the code by `next build`, whatever the environment says.
    (environment.NODE_ENV === "production" || process.env.NODE_ENV === "production") && "it runs in production mode",
    !environment.LEAFPEEK_DEVELOPMENT_RUN && NOT_STARTED_BY_DEV,
    !(url?.protocol === "http:" && url.hostname === "localhost") && "LEAFPEEK_ADDRESS does not begin with http://localhost",
    URL.parse(environment.LEAFPEEK_DATABASE ?? "")?.hostname !== "localhost" && "LEAFPEEK_DATABASE is not on localhost",
    URL.parse(environment.SUPABASE_URL ?? "")?.hostname !== "localhost" && "SUPABASE_URL is not on localhost",
  ].filter((reason) => reason !== false);
  if (reasons.length > 0) return nameSignInRefused(reasons);
}

const FROM_PORTAL = "Copy it from your application in Discord's developer portal.";

/** Discord's two values, which the app itself never gets: they are for the sign-in program that runs beside it. */
export function discordSettings(read: Read, environment: Environment): void {
  // With signing in by a name neither is needed. One of them alone is a mistake.
  if (environment.LEAFPEEK_NAME_SIGN_IN && !environment.DISCORD_CLIENT_ID && !environment.DISCORD_CLIENT_SECRET) return;
  read("DISCORD_CLIENT_ID", FROM_PORTAL, (value) => (/^\d{17,20}$/.test(value) ? undefined : `must be 17 to 20 digits. ${FROM_PORTAL}`));
  read("DISCORD_CLIENT_SECRET", FROM_PORTAL, (value) => (/^\S{20,}$/.test(value) ? undefined : `must be at least 20 characters with no space. ${FROM_PORTAL}`));
}

/** What else is set where the sign-in program runs in Docker beside the app. */
export function dockerSettings(read: Read, environment: Environment): void {
  read("LEAFPEEK_SECRET", MAKE_ONE, (secret) => {
    if (!strong(secret)) return `must be 64 hexadecimal digits, at least 8 of them different. ${MAKE_ONE}`;
    const password = URL.parse(environment.LEAFPEEK_DATABASE ?? "")?.password;
    return password?.toLowerCase() === secret.toLowerCase() ? `is the same as LEAFPEEK_DATABASE_PASSWORD. Use two different ones. ${MAKE_ONE}` : undefined;
  });
  discordSettings(read, environment);
}

/** The app's settings, or a StartProblem with a sentence for each setting that is wrong. No sentence holds a secret.
 * @param more looks at settings that the app does not get, for the step that comes before it */
export function readSettings(environment: Environment, more?: typeof dockerSettings): Settings {
  const problems: string[] = [];
  const read: Read = (name, whatToDo, problem) => {
    const value = environment[name] ?? "";
    const wrong = value === "" ? `is missing. ${whatToDo}` : problem(value);
    if (wrong) problems.push(`${name} ${wrong}`);
    return value;
  };

  const address = read("LEAFPEEK_ADDRESS", "Set it to the address players open, such as https://play.example.", addressProblem);
  const database = read("LEAFPEEK_DATABASE", "Set it to the address of the Postgres database.", databaseProblem);
  const supabaseUrl = read("SUPABASE_URL", "Set it to your project's address, https://<its word>.supabase.co.", supabaseProblem);
  const supabaseKey = read("SUPABASE_SECRET_KEY", 'Copy a secret key from your project at Supabase, "API Keys".', (key) =>
    supabaseUrl.startsWith("https:") && !key.startsWith("sb_secret_") ? "must be a secret key of your project, which begins with sb_secret_. No other kind makes Supabase count each player by themselves." : undefined);
  const contact = environment.LEAFPEEK_CONTACT || undefined;
  const wrongContact = contact && contactProblem(contact);
  if (wrongContact) problems.push(`LEAFPEEK_CONTACT ${wrongContact}`);
  const webhook = environment.LEAFPEEK_DISCORD_WEBHOOK || undefined;
  const wrongWebhook = webhook && webhookProblem(webhook);
  if (wrongWebhook) problems.push(`LEAFPEEK_DISCORD_WEBHOOK ${wrongWebhook}`);
  const agreementSince = environment.LEAFPEEK_AGREEMENT_SINCE || undefined;
  const wrongSince = agreementSince && sinceProblem(agreementSince);
  if (wrongSince) problems.push(`LEAFPEEK_AGREEMENT_SINCE ${wrongSince}`);
  const nameSignIn = Boolean(environment.LEAFPEEK_NAME_SIGN_IN);
  const nameProblem = nameSignIn && nameSignInProblem(environment);
  if (nameProblem) problems.push(nameProblem);
  more?.(read, environment);

  if (problems.length > 0) throw new StartProblem(problems.join("\n"));
  return { address, database, supabaseUrl, supabaseKey, contact, webhook, agreementSince, discord: !nameSignIn || Boolean(environment.DISCORD_CLIENT_ID), nameSignIn };
}
