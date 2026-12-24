// The overlay's one-time code comes to the page in its address, as `<page's address>/#/overlay/<code>` (docs/displays.md, "Joining").
import { isWritten } from "./proof.js";

const HOLDS_ONE = /^#\/overlay\/(.*)$/s;
const CHANGES = ["popstate", "hashchange"]; // a browser tells both of a new part behind `#`, in this order

/** Takes a code out of the page's address and gives it to `take`: now, and whenever the part behind `#` changes in the open page. `#/overlay` is left there. What has not the form of a code is
 * taken out too, and dropped. Gives back a function that stops it.
 *
 * Call it before anything else of the page runs, so that nobody reads the address first, and so that this is the first to hear of a change. Keep the code in no log and no storage: hand it to an
 * `OverlayLink`. */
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
