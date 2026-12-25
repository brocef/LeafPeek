// The overlay's one-time code comes to the page in its address, as `<page's address>/#/overlay/<code>` (docs/displays.md, "Joining").
import { isWritten } from "./proof.js";

const HOLDS_ONE = /^#\/overlay\/(.*)$/s;
const CHANGES = ["popstate", "hashchange"]; // a browser tells both of a new part behind `#`, in this order

/** Takes a code out of the page's address and gives it to `take`: now, and whenever the part behind `#` changes in the open page. `#/overlay` is left there. What has not the form of a code is
 * taken out too, and dropped. Gives back a function that stops it.
 *
 * Call it before anything else of the page runs, so that no other script finds the code in `location`, now or after a change. The browser itself still holds the address that was opened, and the
 * page's own scripts can ask it: in the page's navigation entry (`performance.getEntriesByType("navigation")`), and in `newURL` of a `hashchange`. No page can change these. So the code is kept from the
 * address that is shown, the history and what is copied from them, and not from the page's own scripts. It works once, and for 10 minutes.
 *
 * Keep the code in no log and no storage: hand it to an `OverlayLink`. */
export function takeCodes(take: (code: string) => void): () => void {
  const look = (): void => {
    const found = HOLDS_ONE.exec(location.hash);
    if (!found) return;
    const clean = new URL(location.href);
    clean.hash = "#/overlay";
    history.replaceState(history.state, "", clean);
    if (isWritten(found[1])) take(found[1]);
  };
  for (const change of CHANGES) addEventListener(change, look);
  look();
  return () => CHANGES.forEach((change) => removeEventListener(change, look));
}
