// What our own tables and Supabase's sign-in program keep of a player is what the Privacy Policy says (app/privacy/official.tsx).
import { afterAll, beforeAll, expect, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";

const LOOK = "Look at /privacy first (app/privacy/official.tsx): does it still say all that is kept? Then change the list here.";

let database: Database;
let accounts: Database;
let server: Server;
beforeAll(async () => {
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
});

/** The columns of every table in "auth" that hold something, in the rows where one of these words stands. */
async function kept(words: string[]): Promise<Record<string, string[]>> {
  const found: Record<string, string[]> = {};
  for (const { name } of await accounts.ask("select format('%I.%I', schemaname, tablename) as name from pg_tables where schemaname not in ('pg_catalog', 'information_schema') order by 1")) {
    const rows = await accounts.ask(`select to_jsonb(one) as row from ${name} as one where exists (select from unnest($1::text[]) as word where strpos(one::text, word) > 0)`, [words]);
    const columns = rows.flatMap(({ row }) => Object.entries(row).filter(([, value]) => value !== null && value !== "" && value !== false && JSON.stringify(value) !== "{}").map(([column]) => column));
    if (rows.length > 0) found[name] = [...new Set(columns)].sort();
  }
  return found;
}

it("our own tables keep of a player only what they send as feedback, what they agreed to, and their party", async () => {
  const columns = await database.ask("select table_name || '.' || column_name as name from information_schema.columns where table_schema not in ('pg_catalog', 'information_schema') order by 1");
  expect(columns.map(({ name }) => name), LOOK).toEqual(["agreements.account", "agreements.agreed_at", "agreements.privacy", "agreements.terms", "feedback.account", "feedback.created_at", "feedback.details", "feedback.had_picture", "feedback.id", "feedback.kind", "feedback.led_to", "feedback.state", "feedback.state_since", "feedback.words",
    "feedback_pictures.bytes", "feedback_pictures.created_at", "feedback_pictures.feedback", "feedback_pictures.height", "feedback_pictures.png", "feedback_pictures.width",
    "feedback_telling.only_row", "feedback_telling.tried_at", "feedback_telling.up_to", // of the messages to whoever runs the app, and nothing of a player
    "migrations.applied_at", "migrations.number",
    "parties.code", "parties.id", "parties.made_at", "parties.open", "party_members.account", "party_members.asked_at", "party_members.counts", "party_members.joined_at", "party_members.maker", "party_members.name", "party_members.party",
    "party_requests.day", "party_requests.requests", // of all together, and nothing of a player
    "party_requests_of_accounts.account", "party_requests_of_accounts.day", "party_requests_of_accounts.requests", "players.id"]);
});

it("the database keeps of a player what the Privacy Policy says, and no e-mail address", async () => {
  const player = server.discord.player = newPlayer();
  const browsers = [server.visitor(), server.visitor()];
  for (const browser of browsers) await browser.signIn(server.discord);
  // Discord's passes stay neither in the cookies nor, once a sign-in has ended well, in the database.
  for (const { session } of browsers) expect(Object.keys(session!).filter((name) => name.startsWith("provider"))).toEqual([]);
  expect(Object.keys(await kept([player.id, browsers[0]!.session!.user.id]))).not.toContain("auth.flow_state");
  browsers[0]!.expire();
  await browsers[0]!.go("/news", { method: "POST" }); // renews the sign-in
  await server.discord.agree(await server.visitor().start()); // and never comes back from Discord to the app
  const [{ id }] = await accounts.ask("select user_id as id from auth.identities where provider_id = $1", [player.id]);
  const sessions = async () => (await accounts.ask("select id from auth.sessions where user_id = $1", [id])).map((row) => row.id);
  const words = [id, player.id, player.username, player.global_name];

  expect(await kept([...words, ...await sessions()]), LOOK).toEqual({
    "auth.flow_state": ["auth_code", "auth_code_issued_at", "authentication_method", "code_challenge", "code_challenge_method", "created_at", "email_optional", "id", "provider_access_token",
      "provider_refresh_token", "provider_type", "referrer", "updated_at", "user_id"],
    "auth.identities": ["created_at", "id", "identity_data", "last_sign_in_at", "provider", "provider_id", "updated_at", "user_id"],
    "auth.mfa_amr_claims": ["authentication_method", "created_at", "id", "session_id", "updated_at"],
    "auth.refresh_tokens": ["created_at", "id", "instance_id", "parent", "revoked", "session_id", "token", "updated_at", "user_id"],
    "auth.sessions": ["aal", "created_at", "id", "ip", "refreshed_at", "updated_at", "user_agent", "user_id"],
    "auth.users": ["aud", "created_at", "email_change_confirm_status", "id", "instance_id", "last_sign_in_at", "raw_app_meta_data", "raw_user_meta_data", "role", "updated_at"],
  });
  expect(await kept([player.email])).toEqual({});

  // What Discord told, which stands in two places.
  const [{ app, user, identity }] = await accounts.ask("select raw_app_meta_data as app, raw_user_meta_data as user, identity_data as identity from auth.users join auth.identities on user_id = users.id where users.id = $1", [id]);
  const told = { iss: "https://discord.com/api", sub: player.id, provider_id: player.id, name: `${player.username}#0`, full_name: player.username, custom_claims: { global_name: player.global_name },
    picture: expect.stringContaining(player.avatar), avatar_url: expect.stringContaining(player.avatar), email_verified: false, phone_verified: false };
  expect([user, identity, app], LOOK).toEqual([told, told, { provider: "discord", providers: ["discord"] }]);
  expect(await accounts.ask("select distinct user_agent from auth.sessions where user_id = $1", [id]), "the kind of browser").toEqual([{ user_agent: "node" }]);

  // "Until you sign out there or everywhere"
  const [first, second] = await sessions();
  await browsers[0]!.signOut();
  const [left, ...more] = await sessions();
  expect([[first, second].includes(left), more]).toEqual([true, []]);
  await browsers[1]!.signOut("/sign-out/everywhere");
  expect(Object.keys(await kept([...words, first, second]))).toEqual(["auth.flow_state", "auth.identities", "auth.users"]);
});
