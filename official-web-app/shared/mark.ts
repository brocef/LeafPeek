// The mark of an account: how an open page names the account that it was drawn for. The page compares it with the account that the
// browser's cookie is of by now, and sends it along when it signs out.
import { createHmac } from "node:crypto";
import { readSettings } from "./settings.ts";

/** @param account its id, which the mark does not give away. The mark stays the same over sessions, restarts and versions. */
export const markOf = (account: string): string =>
  // The words in front keep it apart from the sign-in library's own checksums with this secret, which sign the cookies.
  createHmac("sha256", readSettings(process.env).secret).update(`the mark of the account ${account}`).digest("base64url").slice(0, 22);
