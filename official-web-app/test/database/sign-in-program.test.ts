// Supabase's sign-in program, asked by plain requests: that this version of it does what the app relies on, whatever the library between them does.
import { createHash, randomBytes, randomInt } from "node:crypto";
import { expect, inject, it } from "vitest";

const auth = inject("auth");
const player = (id: string, name: string) => ({ id, username: `user-${id}`, global_name: name, avatar: null, discriminator: "0", email: `${id}@example.org`, verified: true });
const get = (path: string) => fetch(auth + path, { redirect: "manual" });
const post = (path: string, body: unknown) => fetch(auth + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

/** Signs this player in, with what Discord was asked for; gives the pass and what the program says of its account. */
async function signIn(who: object, scope?: string) {
  const verifier = randomBytes(40).toString("hex");
  const asked = new URL((await get(`/authorize?${new URLSearchParams({ provider: "discord", redirect_to: "http://localhost:1234/sign-in/end",
    code_challenge: createHash("sha256").update(verifier).digest("base64url"), code_challenge_method: "s256" })}`)).headers.get("location")!);
  expect(asked.origin + asked.pathname).toBe("https://discord.com/api/oauth2/authorize");
  expect(asked.searchParams.get("scope")).toBe("email identify"); // hence the app's own line that takes the first away
  const code = Buffer.from(JSON.stringify({ player: who, scope: scope ?? asked.searchParams.get("scope") })).toString("base64url");
  const back = new URL((await get(`/callback?${new URLSearchParams({ code, state: asked.searchParams.get("state")! })}`)).headers.get("location")!);
  expect(back.origin + back.pathname).toBe("http://localhost:1234/sign-in/end"); // the pattern in compose.dev.yaml takes any port
  const { access_token } = await (await post("/token?grant_type=pkce", { auth_code: back.searchParams.get("code"), code_verifier: verifier })).json();
  const user = await (await fetch(`${auth}/user`, { headers: { authorization: `Bearer ${access_token}` } })).json();
  return { pass: JSON.parse(Buffer.from(access_token.split(".")[1], "base64url").toString()), user };
}

it("signs a player in by Discord, who allowed no e-mail address, and knows the account again under a new name", async () => {
  const id = String(randomInt(2 ** 47));
  const first = await signIn(player(id, "First name"), "identify");
  expect(first.user).toMatchObject({ app_metadata: { provider: "discord" }, user_metadata: { custom_claims: { global_name: "First name" } } });
  expect(JSON.stringify(first)).not.toContain("@example.org");
  const second = await signIn(player(id, "Second name"), "identify");
  expect(second.user).toMatchObject({ id: first.user.id, user_metadata: { custom_claims: { global_name: "Second name" } } });
});

it("gives an address on when a player allowed that, so the test before shows something", async () => {
  const id = String(randomInt(2 ** 47));
  expect((await signIn(player(id, "With an address"), "identify email")).user.email).toBe(`${id}@example.org`);
});
