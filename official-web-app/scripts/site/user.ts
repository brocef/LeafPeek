// The app's own user in Supabase's Postgres, made by a text that the owner runs in Supabase's SQL Editor.
import { createHash, createHmac, pbkdf2Sync, randomBytes } from "node:crypto";

export const USER = "leafpeek_app";

/** 64 hexadecimal digits, as shared/settings.ts asks for. */
export const newPassword = (): string => randomBytes(32).toString("hex");

/** What Postgres keeps in place of a password (SCRAM-SHA-256). The password cannot be worked out from it. */
function checksum(password: string): string {
  const salt = randomBytes(16);
  const salted = pbkdf2Sync(password, salt, 4096, 32, "sha256");
  const key = (name: string) => createHmac("sha256", salted).update(name).digest();
  const stored = createHash("sha256").update(key("Client Key")).digest("base64");
  return `SCRAM-SHA-256$4096:${salt.toString("base64")}$${stored}:${key("Server Key").toString("base64")}`;
}

/** The text that makes the table through which each table of players points to Supabase's own, so that what a player leaves goes with the account. The app's user may not point there itself, and
 * the user of the SQL Editor cannot hand that right on. The app only looks whether it is as here (database/migrations/0004-feedback.sql). Run again, it changes nothing.
 * It does not mend a table with another key or pointer: the migration says what to do then. */
export const makePlayers = `create table if not exists public.players (id uuid primary key, constraint players_id_fkey foreign key (id) references auth.users (id) on delete cascade);
alter table public.players enable row level security;
revoke all on public.players from public, anon, authenticated, service_role;
grant select, insert, references on public.players to ${USER};
drop policy if exists ${USER} on public.players;
create policy ${USER} on public.players to ${USER} using (true) with check (true);
`;

/** The text that makes the user, and that table. It holds only a checksum of the password, since the SQL Editor keeps what is run in it. When the user is
 * there already, Postgres says so and changes nothing, so `prepare` names the other text for the table. */
export const makeUser = (password: string): string => `create role ${USER} login noinherit password '${checksum(password)}';
alter role ${USER} set statement_timeout = '5s';
alter role ${USER} set idle_in_transaction_session_timeout = '10s';
grant usage, create on schema public to ${USER};
${makePlayers}`;

/** The text that gives the user who is there another password. */
export const changePassword = (password: string): string => `alter role ${USER} password '${checksum(password)}';
`;
