// What each question to Supabase carries: the player's address and the first part of the path, only where their gateway stands before the sign-in program (shared/sign-in.ts).
import { stringToBase64URL } from "@supabase/ssr";
import { afterEach, expect, it, vi } from "vitest";
import { currentPlayer, finishSignIn, renew, signOut, startSignIn } from "../../shared/sign-in.ts";
import { GOOD } from "../settings.ts";

afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); vi.restoreAllMocks(); vi.useRealTimers(); });

const session = { access_token: "e30.e30.e30", refresh_token: "r", expires_at: 1, user: { id: "u" } };
const cookie = `__Host-leafpeek=base64-${stringToBase64URL(JSON.stringify(session))}; __Host-leafpeek-code-verifier=base64-${stringToBase64URL('"v"')}`;

it.each([["https://made-up.supabase.co", "https://made-up.supabase.co/auth/v1/", "203.0.113.9"], ["http://localhost:9999", "http://localhost:9999/", null]])(
  "at %s each question goes to %s and carries the player's address: %s", async (address, begin, player) => {
    for (const [name, value] of Object.entries({ ...GOOD, SUPABASE_URL: address })) vi.stubEnv(name, value);
    for (const way of ["log", "warn", "error"] as const) vi.spyOn(console, way).mockReturnValue(undefined);
    const asked: [string, Headers, RequestInit][] = [];
    vi.stubGlobal("fetch", async (to: URL, options: RequestInit) => {
      asked.push([String(to), new Headers(options.headers), options]);
      return Response.json({ code: "refresh_token_not_found", message: "no" }, { status: 400 });
    });
    const request = () => new Headers({ cookie, "x-forwarded-for": "203.0.113.9" });
    for (const [ask, path] of [[() => startSignIn(request()), "authorize"], [() => finishSignIn(request(), new URLSearchParams("code=a")), "token"], [() => currentPlayer(request()), "token"],
      [() => renew(request()), "token"], [() => signOut(request(), "u", false), "token"]] as const) {
      asked.length = 0;
      await ask();
      expect(asked.some(([to]) => to.startsWith(`${begin}${path}?`)), path).toBe(true);
      for (const [to, headers, { cache }] of asked) {
        expect(to.startsWith(begin), to).toBe(true);
        expect([headers.get("sb-forwarded-for"), cache]).toEqual([player, "no-store"]);
      }
    }
  });

// On the official site proxy.ts looks only at the signature of a pass, and does not ask, so an ended sign-in must be found here.
it.each([[403, "session_not_found", "nobody"], [403, "user_not_found", "nobody"], [401, "bad_jwt", "nobody"], [401, undefined, "away"], [403, undefined, "away"], [429, "over_request_rate_limit", "away"], [500, "unexpected_failure", "away"]])(
  "a pass that still counts, to which Supabase answers %d with the code %s, is %s", async (status, code, player) => {
    for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value);
    for (const way of ["log", "warn", "error"] as const) vi.spyOn(console, way).mockReturnValue(undefined);
    const ask = vi.fn(async (_: URL) => Response.json({ code, message: "no" }, { status }));
    vi.stubGlobal("fetch", ask);
    const good = `__Host-leafpeek=base64-${stringToBase64URL(JSON.stringify({ ...session, expires_at: Date.now() / 1000 + 3000 }))}`;
    expect(await currentPlayer(new Headers({ cookie: good }))).toBe(player);
    expect(ask.mock.calls.map(([to]) => String(to))).toEqual(["https://made-up.supabase.co/auth/v1/user"]);
  });

// `renew` is what proxy.ts does, and `currentPlayer` what the page does after it.
it.each([[400, "refresh_token_not_found", "nobody"], [400, "refresh_token_already_used", "nobody"], [400, "session_expired", "nobody"], [400, "validation_failed", "nobody"],
  [401, undefined, "away"], [409, "conflict", "away"], [429, "over_request_rate_limit", "away"], [540, undefined, "away"]])(
  "a pass that has run out, whose renewal Supabase answers with %d and the code %s, is %s, and the cookies go only with nobody", async (status, code, player) => {
    withoutWaiting();
    vi.stubGlobal("fetch", async () => Response.json({ code, message: "no" }, { status }));
    const [{ headers, cookies }] = await timed(() => renew(new Headers({ cookie, "leafpeek-until": "1" }))); // what a browser says of the time counts for nothing
    expect(cookies.length > 0).toBe(player === "nobody");
    expect((await timed(() => currentPlayer(headers)))[0]).toBe(player);
  });

/** A Supabase that takes every question and never answers. */
const never = (_: URL, { signal }: RequestInit) => new Promise<Response>((_, fail) => {
  if (signal?.aborted) fail(signal.reason);
  signal?.addEventListener("abort", () => fail(signal.reason));
});

it.each([["good", 3000], ["run out", -3000]])("with a Supabase that never answers, a request whose pass is %s waits 15 seconds in all, and no cookie changes", async (_, seconds) => {
  withoutWaiting();
  vi.stubGlobal("fetch", never);
  const end = Math.floor(Date.now() / 1000) + seconds;
  const access_token = `${[{ alg: "HS256" }, { exp: end }].map((part) => stringToBase64URL(JSON.stringify(part))).join(".")}.e30`; // of this kind proxy.ts asks Supabase too, as in Docker
  const held = `__Host-leafpeek=base64-${stringToBase64URL(JSON.stringify({ ...session, access_token, expires_at: end }))}`;
  const [[renewed, player], waited] = await timed(async () => {
    const renewed = await renew(new Headers({ cookie: held, "leafpeek-until": String(Date.now() + 500.5) }));
    return [renewed, await currentPlayer(renewed.headers)] as const;
  });
  expect([renewed.cookies, renewed.headers.get("cookie"), player]).toEqual([[], held, "away"]);
  expect(waited).toBe(15_000);
});

it("a request of which proxy.ts knows nothing waits 10 seconds for one question", async () => {
  withoutWaiting();
  vi.stubGlobal("fetch", never);
  expect(await timed(() => startSignIn(new Headers()))).toEqual([{ to: "/sign-in?problem=database", cookies: [] }, 10_000]);
});

/** The clock jumps to the next timer as soon as nothing else is left to do, also to those of AbortSignal.timeout, which vitest leaves alone. */
function withoutWaiting(): void {
  for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value);
  for (const way of ["log", "warn", "error"] as const) vi.spyOn(console, way).mockReturnValue(undefined);
  vi.useFakeTimers().setTimerTickMode("nextTimerAsync");
  vi.spyOn(AbortSignal, "timeout").mockImplementation((milliseconds) => {
    const over = new AbortController();
    setTimeout(() => over.abort(new DOMException("too late", "TimeoutError")), milliseconds);
    return over.signal;
  });
}

/** What this gives, and how many milliseconds of that clock it took. */
async function timed<T>(what: () => Promise<T>): Promise<[T, number]> {
  const begun = Date.now();
  return [await what(), Date.now() - begun];
}
