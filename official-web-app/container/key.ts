// The administrator's key for the sign-in program that runs beside the app in Docker. At Supabase one copies such a key; there the app makes it.
import { createHmac } from "node:crypto";

const part = (value: object) => Buffer.from(JSON.stringify(value)).toString("base64url");

/** A pass for the program's administrator, signed with the secret that the program itself signs with. It counts until 2100, but only as long as the secret is the same.
 * @param secret LEAFPEEK_SECRET */
export function administratorKey(secret: string): string {
  const said = `${part({ alg: "HS256", typ: "JWT" })}.${part({ role: "service_role", exp: 4_102_444_800 })}`;
  return `${said}.${createHmac("sha256", secret).update(said).digest("base64url")}`;
}
