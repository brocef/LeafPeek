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

/** The text that makes the user. It holds only a checksum of the password, since the SQL Editor keeps what is run in it. When the user is
 * there already, Postgres says so and changes nothing. */
export const makeUser = (password: string): string => `create role ${USER} login noinherit password '${checksum(password)}';
alter role ${USER} set statement_timeout = '5s';
alter role ${USER} set idle_in_transaction_session_timeout = '10s';
grant usage, create on schema public to ${USER};
`;

/** The text that gives the user who is there another password. */
export const changePassword = (password: string): string => `alter role ${USER} password '${checksum(password)}';
`;
