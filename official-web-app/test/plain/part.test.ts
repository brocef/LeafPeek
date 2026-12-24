// The account's part of a browser's storage (shared/part.ts), and from what it is made (shared/sign-in.ts).
import { stringToBase64URL } from "@supabase/ssr";
import { afterEach, expect, it, vi } from "vitest";
import { partOf } from "../../shared/part.ts";
import { currentPlayer } from "../../shared/sign-in.ts";
import { BY_NAME, GOOD } from "../settings.ts";

afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); });

/** Who the app says is signed in when Supabase holds this account. */
async function playerOf(user: object, settings: object = GOOD) {
  for (const [name, value] of Object.entries(settings)) vi.stubEnv(name, value);
  vi.stubGlobal("fetch", async () => Response.json({ id: "account-1", user_metadata: {}, ...user }));
  const session = { access_token: "e30.e30.e30", refresh_token: "r", expires_at: Date.now() / 1000 + 3000, user: { id: "account-1" } };
  return currentPlayer(new Headers({ cookie: `__Host-leafpeek=base64-${stringToBase64URL(JSON.stringify(session))}` }));
}

// Written out: with any other value nobody would find again what their browser holds.
it.each([["discord:80351110224678912", "SphTW1q7A7oSsJ4hijOFYP"], ["name:alex", "Owy9thhaiB94oC468JKtjg"]])("of %s is %s", (who, part) => {
  expect(partOf(who)).toBe(part);
});

const discord = { provider: "discord", id: "80351110224678912", identity_id: "row-1" };

it("comes from the id at Discord that Supabase itself holds, and not from what a player can change", async () => {
  const user = { app_metadata: { provider: "discord" }, identities: [{ provider: "other", id: "5" }, discord], user_metadata: { provider_id: "7", sub: "7", full_name: "Somebody" } };
  expect(await playerOf(user)).toEqual({ account: "account-1", name: "Somebody", by: "discord", part: "SphTW1q7A7oSsJ4hijOFYP" });
  expect(await playerOf({ ...user, id: "account-2" })).toMatchObject({ account: "account-2", part: "SphTW1q7A7oSsJ4hijOFYP" }); // the account was made anew
});

it("comes from the name where one signs in with a name", async () => {
  expect(await playerOf({ app_metadata: { provider: "email" }, email: "alex@name.invalid", identities: [] }, BY_NAME)).toMatchObject({ by: "name", part: "Owy9thhaiB94oC468JKtjg" });
});

it("comes from the account where Supabase names no id at Discord, and never is another player's", async () => {
  for (const id of ["account-1", "account-2"]) {
    expect(await playerOf({ id, app_metadata: { provider: "discord" }, identities: undefined })).toMatchObject({ account: id, part: partOf(`account:${id}`) });
  }
});
