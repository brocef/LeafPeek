// Signing in with Discord, or in local development with a name alone, and sessions. The only file that names the sign-in library (Better Auth): everything else asks the
// functions here, and no address of the library's own is served (the spec's section 4).
import { AsyncLocalStorage } from "node:async_hooks";
import { betterAuth } from "better-auth";
import { APIError, createAuthEndpoint } from "better-auth/api";
import { setSessionCookie } from "better-auth/cookies";
import type pg from "pg";
import { ourDatabase } from "./database.ts";
import { log } from "./log.ts";
import { markOf } from "./mark.ts";
import { nameFrom } from "./names.ts";
import type { Problem } from "./problems.ts";
import { readSettings, type Settings } from "./settings.ts";

/** What Discord does for a player who allowed this application before: "none" skips its page, "consent" asks each time. */
const PROMPT = "none";
/** Discord's word for a player who pressed Cancel. */
const CANCELLED = "access_denied";

/** The front of every cookie's name. Browsers take a cookie named __Host-… only from this host, over https, for the whole site. */
const PREFIX = "__Host-leafpeek";

const DAY = 24 * 60 * 60; // in seconds, as the library counts
/** How long a browser keeps the session's cookie: as long as a session can live at most (database/migrations/0001-accounts.sql). */
const LONGEST = 90 * DAY;
const LIMIT = 15_000; // milliseconds for a whole callback: the library's own questions to Discord have no limit

/** Where to send the browser next, with the cookies to set. */
export type Step = { to: string; cookies: string[] };

/** What we learn while the library works on one callback. */
type Attempt = {
  timer?: NodeJS.Timeout;
  late: boolean; // the limit has passed, and the page has said that Discord is not answering
  knowsPlayer: boolean; // Discord has said who the player is: only the database is asked from here on
  logged?: unknown; // the error that the library last gave to our log function
};
const attempts = new AsyncLocalStorage<Attempt>();

/** The library needs an e-mail address for each account, and no page shows it. That of a Discord account is its id, 17 to 20 digits;
 * that of a name account begins with a letter. So neither is ever the other's, also when a name looks like an id. */
const emailOfPlayer = (id: string) => `${id}@discord.invalid`;
const emailOfName = (name: string) => `name.${name}@discord.invalid`;
const isPlayers = (email: string) => /^\d{17,20}@discord\.invalid$/.test(email);

/** The library's plugin for signing in with a name alone. Its one function has no address, so no request reaches it but through ours. */
const byName = (database: pg.Pool) => ({
  id: "name-alone",
  endpoints: {
    signInByName: createAuthEndpoint.serverOnly({ method: "POST", metadata: { $Infer: { body: {} as { name: string } } } }, async (ctx) => {
      const { name } = ctx.body;
      // In one step, and with no error when the account is there: Postgres would write the name into its log with it.
      await database.query("insert into accounts (name, email) values ($1, $2) on conflict (email) do nothing", [name, emailOfName(name)]);
      const found = await ctx.context.internalAdapter.findUserByEmail(emailOfName(name));
      if (!found) throw new APIError("INTERNAL_SERVER_ERROR"); // deleted in between
      await setSessionCookie(ctx, { session: await ctx.context.internalAdapter.createSession(found.user.id), user: found.user });
    }),
  },
});

function make({ address, secret, discordId, discordSecret, nameSignIn }: Settings, database: pg.Pool) {
  const times = { createdAt: "created_at", updatedAt: "updated_at" };
  return betterAuth({
    baseURL: address,
    secret,
    database,
    telemetry: { enabled: false },
    rateLimit: { enabled: false },
    // Else the library's router prints a database error whole, with the row in it.
    onAPIError: { throw: true, errorURL: "/sign-in" },
    logger: {
      log: (_level, message, error) => {
        const attempt = attempts.getStore();
        if (attempt && error !== undefined) attempt.logged = error;
        // The text goes on, after a colon, with what a client sent. What comes with it may hold a row.
        log(`the sign-in library: ${message.split(/[:\n]/)[0]}`, error === undefined ? {} : { error });
      },
    },
    plugins: nameSignIn ? [byName(database)] : [],
    socialProviders: discordId === undefined || discordSecret === undefined ? {} : {
      discord: {
        clientId: discordId,
        clientSecret: discordSecret,
        disableDefaultScope: true, // it would ask for the e-mail address
        scope: ["identify"],
        prompt: PROMPT,
        overrideUserInfoOnSignIn: true,
        mapProfileToUser: ({ id }) => {
          if (!/^\d{17,20}$/.test(id)) throw new Error("this is no player of Discord's");
          const attempt = attempts.getStore();
          if (attempt) attempt.knowsPlayer = true;
          return { email: emailOfPlayer(id), emailVerified: false };
        },
      },
    },
    user: {
      modelName: "accounts",
      fields: { emailVerified: "email_verified", image: "picture", ...times },
      additionalFields: { deletingSince: { type: "date", required: false, input: false, fieldName: "deleting_since" } },
    },
    account: {
      modelName: "discord_identities",
      fields: {
        userId: "account_id", providerId: "provider", accountId: "discord_id", accessToken: "access_token", refreshToken: "refresh_token",
        idToken: "id_token", accessTokenExpiresAt: "access_token_expires_at", refreshTokenExpiresAt: "refresh_token_expires_at", ...times,
      },
      updateAccountOnSignIn: false, // it would store the new tokens
      accountLinking: { enabled: false, disableImplicitLinking: true },
    },
    session: {
      modelName: "sign_in_sessions",
      fields: { userId: "account_id", expiresAt: "expires_at", ipAddress: "ip_address", userAgent: "user_agent", ...times },
      expiresIn: 7 * DAY,
      updateAge: DAY,
      cookieCache: { enabled: false },
    },
    verification: { modelName: "sign_in_attempts", fields: { expiresAt: "expires_at", ...times } },
    advanced: {
      // The library would put __Secure- in front of the cookies' names, which undoes __Host-; all that useSecureCookies decides
      // is whether it does.
      useSecureCookies: false,
      defaultCookieAttributes: { secure: true },
      cookiePrefix: PREFIX,
      disableOriginCheck: false,
      disableCSRFCheck: false,
      ipAddress: { disableIpTracking: true },
      database: {
        generateId: "uuid",
        // Our migration number says that the tables are right. The library would keep a bad answer until the next start.
        validateSchema: false,
      },
    },
    databaseHooks: {
      account: {
        create: {
          before: async (identity) => ({
            data: { ...identity, accessToken: null, refreshToken: null, idToken: null, accessTokenExpiresAt: null, refreshTokenExpiresAt: null, scope: null },
          }),
        },
      },
      session: {
        create: {
          before: async (session) => {
            // The one moment that decides whether a sign-in took too long: from here on only the database is asked.
            const attempt = attempts.getStore();
            clearTimeout(attempt?.timer);
            if (attempt?.late) {
              log("a sign-in was refused as too late");
              throw new APIError("FORBIDDEN", { code: "too_late" });
            }
            const { rowCount } = await database.query("select from accounts where id = $1 and deleting_since is not null", [session.userId]);
            if (rowCount) throw new APIError("FORBIDDEN", { code: "account_deleting" });
            return { data: { ...session, ipAddress: null, userAgent: null } };
          },
        },
      },
    },
  });
}

let made: ReturnType<typeof make> | undefined;

/** The library with our settings, made on first use: `next build` loads every route and has no settings. */
const library = () => made ??= make(readSettings(process.env), ourDatabase());

const OURS = new RegExp(`^ *(${PREFIX}\\.[\\w.-]+)=`);

/** The cookies that this host set, out of a request's `Cookie` header. Every reading of a cookie goes through here. The library
 * strips more from a name than a browser does (the byte A0): a neighbouring host could plant a cookie that the browser does not
 * take for a __Host- one, and the library does. A name that comes twice counts as none, since nobody can tell which is ours. */
function ourCookies(header: string | null): string {
  const found = new Map<string, string>();
  for (const part of (header ?? "").split(";")) {
    const name = part.match(OURS)?.[1];
    if (name) found.set(name, found.has(name) ? "" : part);
  }
  return [...found.values()].filter(Boolean).join(";");
}

/** Asks one of the library's routes. We write the whole request; nothing of the browser's is in it but what is given here. */
async function ask(path: string, { headers, ...rest }: { method?: string; headers: Record<string, string>; body?: string }): Promise<Response> {
  const { address } = readSettings(process.env);
  return library().handler(new Request(`${address}/api/auth/${path}`, { ...rest, headers: { origin: address, ...headers } }));
}

/** Whether Postgres refused a row because there is one like it (its code for that). */
const isThereAlready = (error: unknown) => (error as { code?: unknown } | undefined)?.code === "23505";

const failed = (problem: Problem, cookies: string[] = []): Step => ({ to: `/sign-in?problem=${problem}`, cookies });

/** The cookies of a finished sign-in. The library lets the session's cookie live for 7 days, and would send it again with each renewal. Such an answer can come late, and
 * would then put its cookie over that of a newer sign-in. So the cookie lives as long as a session can, no renewal sends it, and the database alone says how long the
 * session counts. */
const lasting = (cookies: string[]): string[] =>
  cookies.map((line) => (line.startsWith(`${PREFIX}.session_token=`) ? line.replace(`Max-Age=${7 * DAY}`, `Max-Age=${LONGEST}`) : line));

/** Begins a sign-in: the address at Discord to send the browser to, and the cookie that ties the attempt to this browser. */
export async function startSignIn(): Promise<Step> {
  if (!readSettings(process.env).discordId) return failed("failed"); // no page has the button then
  try {
    const answer = await ask("sign-in/social", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ provider: "discord", callbackURL: "/" }),
    });
    if (answer.ok) return { to: (await answer.json()).url, cookies: answer.headers.getSetCookie() };
  } catch (error) {
    log("a sign-in could not begin", { error });
  }
  return failed("database");
}

/** Signs in to the account of this name, and makes it when there is none. Only in local development. */
export async function signInByName(typed: string | null): Promise<Step> {
  if (!readSettings(process.env).nameSignIn) throw new Error("nobody signs in with a name alone here");
  const name = nameFrom(typed);
  if (!name) return { to: "/sign-in?problem=name", cookies: [] };
  try {
    const { headers } = await library().api.signInByName({ body: { name }, returnHeaders: true });
    return { to: "/", cookies: lasting(headers.getSetCookie()) };
  } catch (error) {
    if (error instanceof APIError && error.body?.code === "account_deleting") return refused("deleting");
    log("a sign-in with a name broke off", { error });
    return failed("database");
  }
}

/** The library's codes and Discord's, as ours. Anything else is "failed". */
const CODES: Record<string, Problem> = {
  [CANCELLED]: "cancelled",
  state_mismatch: "expired",
  state_not_found: "expired",
  unable_to_get_user_info: "discord",
  account_deleting: "deleting",
  internal_server_error: "database",
  unable_to_create_user: "database",
};

/** Why Discord gave no token for a code. The library has one word for all of it; only what it logged tells them apart. */
function whyNoToken(logged: unknown): Problem {
  if (!logged) return "failed";
  const { error } = logged as { error?: unknown };
  return error === "invalid_client" ? "setup" : error === "invalid_grant" ? "refused" : "discord";
}

function refused(problem: Problem, cookies: string[] = []): Step {
  log("a sign-in was refused", { reason: problem });
  if (problem === "setup") {
    log("Discord refused this server's id or secret (invalid_client). Copy DISCORD_CLIENT_ID and DISCORD_CLIENT_SECRET again from " +
      `Discord's developer portal into official-web-app/.env.${process.env.NODE_ENV === "production" ? "production" : "development"}.local, and start the server again.`);
  }
  return failed(problem, cookies);
}

/** The attempts being ended now, by their `state`. The library looks an attempt up and deletes it in two steps, so the same
 * callback sent twice at the same moment would else be taken twice. */
const underWay = new Set<string>();

/** Ends a sign-in, with the query Discord sent the browser back with. */
export async function finishSignIn(query: URLSearchParams, cookie: string | null): Promise<Step> {
  const state = query.get("state") ?? "";
  if (underWay.has(state)) return refused("expired");
  underWay.add(state);
  const sent = new URLSearchParams();
  for (const name of ["state", "code", "error"]) if (query.has(name)) sent.set(name, query.get(name)!);

  const attempt: Attempt = { late: false, knowsPlayer: false };
  const limit = new Promise<"late">((resolve) => {
    attempt.timer = setTimeout(() => { attempt.late = true; resolve("late"); }, LIMIT);
  });
  const work = attempts.run(attempt, () => ask(`callback/discord?${sent}`, { headers: { cookie: ourCookies(cookie) } }));
  try {
    const answer = await Promise.race([limit, work.finally(() => underWay.delete(state))]);
    if (answer === "late") return refused("discord");
    const cookies = answer.headers.getSetCookie();
    const to = answer.headers.get("location") ?? "";
    if (to === "/") return { to, cookies: lasting(cookies) };
    const code = URL.parse(to, "https://any.example")?.searchParams.get("error") ?? "";
    if (code === "invalid_code") return refused(whyNoToken(attempt.logged), cookies);
    // A new player who ends several first sign-ins at once: another of them has just made the account.
    if (code === "unable_to_create_user" && isThereAlready(attempt.logged)) return refused("failed", cookies);
    return refused(Object.hasOwn(CODES, code) ? CODES[code]! : "failed", cookies);
  } catch (error) {
    log("a sign-in broke off", { error });
    return refused(attempt.knowsPlayer ? "database" : "discord");
  } finally {
    clearTimeout(attempt.timer);
  }
}

/** `by`: how one signs in to this account, with Discord or with a name alone. */
export type Player = { session: string; account: string; name: string; by: "discord" | "name" };

/** Whose the session of a request's cookies is: a player's, nobody's, or unknown because the database is away. It never throws: Next.js would print what a page
 * throws. The cookies that the library would set or clear are left out (`lasting`). */
async function readSession(cookie: string | null, renew: boolean): Promise<Player | "nobody" | "away"> {
  const ours = ourCookies(cookie);
  if (!ours) return "nobody";
  try {
    const found = await library().api.getSession({ headers: new Headers({ cookie: ours }), query: { disableRefresh: !renew } });
    if (!found) return "nobody";
    const { session, user } = found;
    if (user.deletingSince) return "nobody";
    // The database may hold name accounts from a time when the setting was on. Their sessions count only while it is.
    const by = isPlayers(user.email) ? "discord" : "name";
    if (by === "name" && !readSettings(process.env).nameSignIn) return "nobody";
    return { session: session.id, account: user.id, name: user.name, by };
  } catch (error) {
    // The session was there and is gone: it was signed out while it was being renewed.
    if (error instanceof APIError && error.status === "UNAUTHORIZED") return "nobody";
    log("a session could not be read", { error });
    return "away";
  }
}

/** Who is signed in. This renews nothing: only renewSession does. */
export const currentPlayer = (cookie: string | null) => readSession(cookie, false);

/** The same, and renews the session for 7 more days if a day has passed since the last time. */
export const renewSession = (cookie: string | null) => readSession(cookie, true);

const stillSignedIn: Step = { to: "/?problem=still_signed_in#/profile", cookies: [] };

/** Ends the session of these cookies, or all that its account has at this moment. Without a session nobody can say which account was meant,
 * so "everywhere" ends nothing then, and the sign-in page says so.
 * @param mark that of the account whose page asks. When the cookies are of another, nothing ends, and the browser gets that one's page. */
export async function signOut(cookie: string | null, mark: string | null, everywhere: boolean): Promise<Step> {
  const player = await currentPlayer(cookie);
  if (typeof player === "object" && markOf(player.account) !== mark) return { to: "/#/profile", cookies: [] };
  try {
    if (player === "away") return stillSignedIn;
    if (player !== "nobody") {
      await ourDatabase().query(`delete from sign_in_sessions where ${everywhere ? "account_id" : "id"} = $1`, [everywhere ? player.account : player.session]);
    }
  } catch (error) {
    log("a session could not be ended", { error });
    return stillSignedIn;
  }
  // The library's own sign-out removes the cookies also when it could not delete the session, so it comes after our deletion.
  const { headers } = await library().api.signOut({ headers: new Headers({ cookie: ourCookies(cookie) }), returnHeaders: true });
  const cookies = headers.getSetCookie();
  return everywhere && player === "nobody" ? failed("already_signed_out", cookies) : { to: "/sign-in", cookies };
}
