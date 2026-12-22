// Whether a request comes from one of our own pages.
import { log } from "./log.ts";
import { readSettings } from "./settings.ts";

/** A browser names the page a request comes from in `Origin`. It must be the server's address, character for character; a
 * missing one and `null` are not. */
export function isOurOrigin(origin: string | null): boolean {
  if (origin === readSettings(process.env).address) return true;
  log("a request that did not come from one of our pages was refused");
  return false;
}
