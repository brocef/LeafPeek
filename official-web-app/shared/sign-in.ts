// Signing in with Discord, or in local development with a name alone, through Supabase Auth, which keeps the accounts and the sign-ins. The only file that imports Supabase's packages: everything
// else asks the functions here. This server stands between the page and Supabase, so no script of a page ever sees a token.
import { randomBytes } from "node:crypto";
import { createServerClient, parseCookieHeader, serializeCookieHeader } from "@supabase/ssr";
import { isAuthApiError, isAuthSessionMissingError, type User } from "@supabase/supabase-js";
import { log } from "./log.ts";
import { nameFrom } from "./names.ts";
import { isAttempt, isSession, isWhole, NOW, outward, PREFIX, readCookies } from "./names-of-cookies.ts";
import { partOf } from "./part.ts";
import type { Problem } from "./problems.ts";
import { readSettings } from "./settings.ts";

const MARKS = { httpOnly: true, secure: true, sameSite: "lax", path: "/" } as const;
const LONGEST = 400 * 24 * 60 * 60; // seconds for which browsers keep a cookie at most, as the library has it too

/** Milliseconds that one question to Supabase may take, and all of them together for one request of a player. The library alone would try for 25 seconds, in proxy.ts and again for the page. */
const QUESTION_LIMIT = 10_000;
const REQUEST_LIMIT = 15_000;

/** The header in which proxy.ts tells the page or address behind it when the request's time is over. One that a browser sent does not count. */
export const UNTIL = "leafpeek-until";

/** Ends after so many milliseconds, or has ended already when none are left. */
const limit = (milliseconds: number) => (milliseconds > 0 ? AbortSignal.timeout(milliseconds) : AbortSignal.abort());

/** Where to send the browser next, with the cookies to set. */
export type Step = { to: string; cookies: string[] };

/** The internet address of the player who asks. What stands before the app writes this header itself: Vercel, or Caddy. */
const addressOf = (request: Headers) => request.get("x-forwarded-for");

/** Supabase's words for a sign-in that has ended, or a pass or renewal token that is none. `validation_failed` is said of a renewal token that cannot be one. */
const ENDED = new Set(["bad_jwt", "no_authorization", "refresh_token_already_used", "refresh_token_not_found", "session_expired", "session_not_found", "user_banned", "user_not_found",
  "validation_failed"]);

/** The library takes nearly every refusal for the end of the sign-in, and removes the cookies. One that says nothing of the player, as when our key is wrong or there were too many questions,
 * becomes a failure here, after which it keeps them. */
async function refusalOfPlayer(answer: Response): Promise<Response> {
  const { code, error_code } = (await answer.clone().json().catch(() => undefined)) ?? {};
  return ENDED.has(code) || ENDED.has(error_code) ? answer : new Response(null, { status: 503 });
}

/** The answer that ends a sign-in, without Discord's own passes. Nothing here needs them, and the library would put them into the player's cookies. */
async function withoutDiscordPasses(answer: Response): Promise<Response> {
  const { provider_token, provider_refresh_token, ...session } = await answer.json();
  return Response.json(session);
}

/** Asks Supabase, for this request of a player, whose time is over at `until`. */
const asker = (request: Headers, until: number) => async (to: string | URL | Request, options: RequestInit = {}): Promise<Response> => {
  const address = new URL(String(to));
  const headers = new Headers(options.headers);
  const player = addressOf(request);
  // Else all players would share the limits that Supabase sets for one address: that of our server.
  if (address.protocol === "https:") { if (player) headers.set("sb-forwarded-for", player); }
  // Supabase's gateway takes this part away. Outside their cloud there is none.
  else address.pathname = address.pathname.replace(/^\/auth\/v1\//, "/");
  const signal = AbortSignal.any([limit(Math.min(QUESTION_LIMIT, until - Date.now())), ...(options.signal ? [options.signal] : [])]);
  const answer = await fetch(address, { ...options, headers, signal, cache: "no-store" });
  if (address.searchParams.get("grant_type") === "pkce" && answer.ok) return withoutDiscordPasses(answer);
  const whetherSignedIn = address.pathname.endsWith("/user") || address.searchParams.get("grant_type") === "refresh_token";
  return whetherSignedIn && !answer.ok ? refusalOfPlayer(answer) : answer;
};

const clear = (name: string) => serializeCookieHeader(name, "", { ...MARKS, maxAge: 0 });

/** Supabase's library for one request: it reads the request's cookies, and gathers those to set. It knows the sign-in under one name, and the browser each under its own (names-of-cookies.ts).
 * @param isNew for beginning and ending a sign-in: the library does not see the one that was there */
function open(request: Headers, isNew = false) {
  const { supabaseUrl, supabaseKey } = readSettings(process.env);
  const { text: before, library: held, left } = readCookies(parseCookieHeader(request.get("cookie") ?? "").map(({ name, value = "" }) => ({ name, value })));
  const [text, whole] = [isNew ? randomBytes(16).toString("hex") : before, isNew || isWhole(held)];
  if (isNew) for (const name of [...held.keys()].filter(isSession)) {
    held.delete(name);
    left.push(outward(name, before));
  }
  const changed = new Map<string, string>(); // by the browser's names
  const until = Math.min(Number(request.get(UNTIL)) || Infinity, Date.now() + REQUEST_LIMIT);
  const ask = asker(request, until);
  const { auth } = createServerClient(supabaseUrl, supabaseKey, {
    cookieOptions: { name: PREFIX, ...MARKS },
    cookies: {
      getAll: () => [...held].map(([name, value]) => ({ name, value })),
      setAll: (cookies) => {
        for (const { name, value, options } of cookies) {
          const removes = options.maxAge === 0;
          // The library removes the attempts too when a sign-in ends. By the time that this answer arrives they can be of the next one.
          if (removes && (isAttempt(name) ? !isNew : !whole)) continue;
          if (removes) held.delete(name);
          else held.set(name, value);
          changed.set(outward(name, text), serializeCookieHeader(outward(name, text), value, options));
        }
      },
    },
    global: { fetch: ask },
  });
  return {
    auth, ask, until,
    cookies: () => [...changed.values()],
    /** What clears the sign-ins that count no more. */
    clearLeft: () => left.map(clear),
    /** The cookies of a new sign-in that has ended well. `-now` comes first: a browser takes them one after the other, and a request that leaves in between must not bring the new ones as left over. */
    begun: () => [serializeCookieHeader(NOW, text!, { ...MARKS, maxAge: LONGEST }), ...changed.values(), ...[...left, ...[...held.keys()].filter(isAttempt)].map(clear)],
    /** What the browser will send from now on, for whoever reads this request after us. */
    header: () => [...(text === null ? [] : [[NOW, text]]), ...[...held].map(([name, value]) => [outward(name, text), value])].map(([name, value]) => `${name}=${encodeURIComponent(value!)}`).join("; "),
    /** Waits for this until the request's time is over, and fails then. The library waits between its tries, which no signal ends. */
    inTime<T>(answer: Promise<T>): Promise<T> {
      const over = limit(until - Date.now());
      return Promise.race([answer, new Promise<never>((_, fail) => {
        if (over.aborted) fail(over.reason);
        over.addEventListener("abort", () => fail(over.reason));
      })]);
    },
    /** Removes the sign-in from the browser, when it is there with all its pieces. */
    forget() {
      if (whole) for (const name of [...held.keys()].filter(isSession).map((name) => outward(name, text))) changed.set(name, clear(name));
    },
  };
}

const failed = (problem: Problem, cookies: string[] = []): Step => ({ to: `/sign-in?problem=${problem}`, cookies });

function refused(problem: Problem, cookies: string[] = []): Step {
  log("a sign-in was refused", { reason: problem });
  return failed(problem, cookies);
}

/** Begins a sign-in: the address at Discord to send the browser to, and the cookies that tie the attempt to this browser. */
export async function startSignIn(request: Headers): Promise<Step> {
  try {
    const { auth, ask, cookies } = open(request, true);
    const { data } = await auth.signInWithOAuth({
      provider: "discord",
      // "none" skips Discord's page for a player who allowed this application before.
      options: { redirectTo: `${readSettings(process.env).address}/sign-in/end`, queryParams: { prompt: "none" }, skipBrowserRedirect: true },
    });
    // The browser cannot always reach this address of Supabase's, so we open it. It leads on to Discord.
    const to = (await ask(data.url!, { redirect: "manual" })).headers.get("location");
    if (to?.startsWith("https://discord.com/")) {
      const discord = new URL(to);
      // Supabase asks for the player's e-mail address too, and would keep it. Whoever takes this line away must see that "Confirm email" is on at Supabase.
      discord.searchParams.set("scope", "identify");
      return { to: discord.href, cookies: cookies() };
    }
    log("a sign-in could not begin");
  } catch (error) {
    log("a sign-in could not begin", { error });
  }
  return failed("database");
}

/** Whether the attempt was used before, is too old, or began in another browser, by Supabase's word for it. */
const isOver = (code = "") => code === "bad_code_verifier" || code === "pkce_code_verifier_not_found" || code.startsWith("flow_state_");

/** Ends a sign-in, with the query that Supabase sent the browser back with. */
export async function finishSignIn(request: Headers, query: URLSearchParams): Promise<Step> {
  const code = query.get("error_code") ?? undefined;
  if (query.get("error") === "access_denied" && !code) return refused("cancelled");
  if (isOver(code)) return refused("expired");
  const given = query.get("code");
  if (!given || query.has("error")) return refused("failed");
  const { auth, cookies, begun } = open(request, true);
  const { error } = await auth.exchangeCodeForSession(given).catch((error) => ({ error }));
  if (!error) return { to: "/", cookies: begun() };
  if (isOver(error.code)) return refused("expired", cookies());
  log("a sign-in broke off", { error });
  return refused(error.code ? "failed" : "database", cookies()); // without a code it says nothing of this attempt
}

/** The sign-in program knows a name account by an e-mail address and a password. Both are made up: who may use them is decided by the setting alone. */
const accountOfName = (name: string) => ({ email: `${name}@name.invalid`, password: "of every name, on a developer's own computer" });

/** Signs in to the account of this name, and makes it when there is none. Only in local development. */
export async function signInByName(request: Headers, typed: string | null): Promise<Step> {
  if (!readSettings(process.env).nameSignIn) throw new Error("nobody signs in with a name alone here");
  const name = nameFrom(typed);
  if (!name) return { to: "/sign-in?problem=name", cookies: [] };
  const { auth, begun } = open(request, true);
  await auth.admin.createUser({ ...accountOfName(name), email_confirm: true }); // fails when it is there, and that is as good
  const { error } = await auth.signInWithPassword(accountOfName(name));
  if (!error) return { to: "/", cookies: begun() };
  log("a sign-in with a name broke off", { error });
  return failed("database");
}

/** A text of what Supabase holds about a player, who can change that by themselves. */
const text = (value: unknown) => (typeof value === "string" && value !== "" ? value : undefined);

/** `by`: how one signs in to this account, with Discord or with a name alone. `part`: which part of a browser's storage is this player's (part.ts). `made`: when the account was made, by Supabase's clock. */
export type Player = { account: string; name: string; by: "discord" | "name"; part: string; made: string };

/** The player of an account at Supabase, or "nobody" for one that has no way in here. */
function playerOf({ app_metadata: { provider }, user_metadata: { custom_claims, full_name }, id: account, email = "", identities, created_at: made }: User): Player | "nobody" {
  if (provider === "discord") {
    const atDiscord = identities?.find((identity) => identity.provider === "discord")?.id; // not that of user_metadata, which the player can change
    if (!atDiscord) log("a player's account has no id at Discord"); // so what their browser keeps lies elsewhere than usual
    return { account, name: text(custom_claims?.global_name) ?? text(full_name) ?? "?", by: "discord", part: partOf(atDiscord ? `discord:${atDiscord}` : `account:${account}`), made };
  }
  // Such accounts can be there without the setting too, from another way in than Discord.
  if (!readSettings(process.env).nameSignIn) return "nobody";
  const name = email.split("@")[0]!;
  return { account, name, by: "name", part: partOf(`name:${name}`), made };
}

/** Who is signed in, or "away" when nobody can say. It asks Supabase each time: only so is a sign-in that has ended refused at once. It never throws: Next.js would print
 * what a page throws. */
export async function currentPlayer(request: Headers): Promise<Player | "nobody" | "away"> {
  try {
    const { auth, inTime } = open(request);
    const { data: { user }, error } = await inTime(auth.getUser());
    if (!user) {
      if (isAuthSessionMissingError(error) || isAuthApiError(error)) return "nobody"; // `refusalOfPlayer` lets no other refusal through
      log("the sign-in is not answering", { error });
      return "away";
    }
    return playerOf(user);
  } catch (error) {
    log("the sign-in is not answering", { error });
    return "away";
  }
}

/** Renews the sign-in of a request when its pass is about to run out, for proxy.ts. Gives the request's headers with the new cookies and the end of its time, for all that comes
 * after, and the cookies for the browser, which also clear the sign-ins that count no more.
 * @param time milliseconds that the whole request may take. A renewal that is cut off is made up for by the next: Supabase takes the renewal token before the present one too */
export async function renew(request: Headers, time = REQUEST_LIMIT): Promise<{ headers: Headers; cookies: string[] }> {
  const headers = new Headers(request);
  headers.set(UNTIL, String(Date.now() + time)); // in place of a browser's own
  const { auth, until, cookies, clearLeft, header, inTime } = open(headers);
  await inTime(auth.getClaims()).catch(() => undefined); // a cookie that is none of ours, or no time left. Whoever asks who is signed in hears of it
  headers.set(UNTIL, String(until));
  const changed = [...cookies(), ...clearLeft()];
  if (changed.length > 0) headers.set("cookie", header());
  return { headers, cookies: changed };
}

const stillSignedIn: Step = { to: "/?problem=still_signed_in#/profile", cookies: [] };

/** Ends the sign-in of these cookies, or all that its account has at this moment. Without one nobody can say which account was meant, so "everywhere" ends nothing then, and
 * the sign-in page says so.
 * @param asked the account whose page asks. When the cookies are of another, nothing ends, and the browser gets that one's page.
 * @param first is done before, once it is sure whose sign-in ends. It must not throw, nor take long */
export async function signOut(request: Headers, asked: string | null, everywhere: boolean, first: (account: string) => Promise<void> = async () => undefined): Promise<Step> {
  const player = await currentPlayer(request);
  if (typeof player === "object" && player.account !== asked) return { to: "/#/profile", cookies: [] };
  if (typeof player === "object") await first(player.account);
  if (everywhere && player === "away") return stillSignedIn;
  const { auth, cookies, inTime, forget } = open(request);
  const { error } = await inTime(auth.signOut({ scope: everywhere ? "global" : "local" })).catch((error) => ({ error }));
  if (error) {
    log("a sign-in could not be ended", { error });
    if (everywhere) return stillSignedIn;
    forget(); // in this browser it ends all the same
  }
  return everywhere && player === "nobody" ? failed("already_signed_out", cookies()) : { to: "/sign-in", cookies: cookies() };
}

/** The account that a pass names. Only for a pass that Supabase has just looked at: this does not check its signature. */
function accountOf(pass: string): unknown {
  return JSON.parse(Buffer.from(pass.split(".")[1] ?? "", "base64url").toString()).sub;
}

/** What became of a deletion. 204: the account is gone, also when it was gone before. 401: nobody is signed in. 409: another account's page asked. 503: nobody can say whether it is gone, and `begun` whether
 * this press can have deleted it: Supabase was asked to. */
export type Deletion = { cookies: string[] } & ({ status: 204 | 401 | 409 } | { status: 503; begun: boolean });
/** The account stays, for the reason that `look` gave. */
export type Kept<Reason> = { status: "kept"; reason: Reason; cookies: string[] };

/** Deletes the account of whoever these cookies are of, with everything that hangs on it, and no other: which one it is, Supabase says and not the page.
 * @param asked the account whose page asks. When the cookies are of another, nothing is deleted
 * @param look is asked last of all before the deletion, and only about an account that is there. It gives a reason to keep it, or nothing */
export function deleteAccount(request: Headers, asked: string | null): Promise<Deletion>;
export function deleteAccount<Reason>(request: Headers, asked: string | null, look: (player: Player) => Promise<Reason | undefined>): Promise<Deletion | Kept<Reason>>;
export async function deleteAccount<Reason>(request: Headers, asked: string | null, look?: (player: Player) => Promise<Reason | undefined>): Promise<Deletion | Kept<Reason>> {
  let begun = false;
  try {
    const { auth, cookies, inTime, forget } = open(request);
    const done = () => {
      forget();
      return { status: 204, cookies: cookies() } as const;
    };
    const { data: { session } } = await inTime(auth.getSession());
    const { data: { user }, error } = await inTime(auth.getUser());
    if (!user) {
      // The answer to a first try was lost: the pass is good, and its account is gone.
      if (error?.code === "user_not_found" && session && accountOf(session.access_token) === asked) return done();
      if (isAuthSessionMissingError(error) || isAuthApiError(error)) return { status: 401, cookies: cookies() };
      throw error;
    }
    const player = playerOf(user);
    if (player === "nobody") return { status: 401, cookies: [] };
    if (player.account !== asked) return { status: 409, cookies: [] };
    const reason = await look?.(player);
    if (reason !== undefined) return { status: "kept", reason, cookies: [] };
    begun = true;
    const { error: refusal } = await inTime(auth.admin.deleteUser(player.account));
    if (refusal && refusal.code !== "user_not_found") throw refusal; // another press was quicker
    return done();
  } catch (error) {
    log("an account could not be deleted", { error });
    return { status: 503, begun, cookies: [] };
  }
}
