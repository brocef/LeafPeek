// What each question to Supabase carries: the player's address and the first part of the path, only where their gateway stands before the sign-in program (shared/sign-in.ts).
import { stringToBase64URL } from "@supabase/ssr";
import { afterEach, expect, it, vi } from "vitest";
import { currentPlayer, finishSignIn, renew, signOut, startSignIn } from "../../shared/sign-in.ts";
import { GOOD } from "../settings.ts";

afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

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
it.each([[403, "session_not_found", "nobody"], [403, "user_not_found", "nobody"], [401, "bad_jwt", "nobody"], [429, "over_request_rate_limit", "away"], [500, "unexpected_failure", "away"]])(
  "a pass that still counts, to which Supabase answers %d %s, is %s", async (status, code, player) => {
    for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value);
    for (const way of ["log", "warn", "error"] as const) vi.spyOn(console, way).mockReturnValue(undefined);
    const ask = vi.fn(async (_: URL) => Response.json({ code, message: "no" }, { status }));
    vi.stubGlobal("fetch", ask);
    const good = `__Host-leafpeek=base64-${stringToBase64URL(JSON.stringify({ ...session, expires_at: Date.now() / 1000 + 3000 }))}`;
    expect(await currentPlayer(new Headers({ cookie: good }))).toBe(player);
    expect(ask.mock.calls.map(([to]) => String(to))).toEqual(["https://made-up.supabase.co/auth/v1/user"]);
  });
