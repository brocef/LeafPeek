// Which part of a browser's storage is an account's. The page takes it for the name of the lock, and later of the place, of what LeafPeek holds for this player.
import { createHash } from "node:crypto";

/** @param who `discord:<the player's id at Discord>`, `name:<name>`, or `account:<id>`. It stays on the server. The same one gives the same part for ever, so what a browser holds is found
 * again when the account was deleted and made anew. */
export const partOf = (who: string): string => createHash("sha256").update(`leafpeek:${who}`).digest("base64url").slice(0, 22);
