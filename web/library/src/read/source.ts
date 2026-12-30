// Where a plugin comes from. A file of its own, since the overlay's end needs nothing else of the readers.
import type { Dict } from "./basics.js";

export type Source = "leafpeek" | "file";

/** Where a plugin's entry says that it comes from. A host of 0.4.0 or older says neither this nor `elements`, the view's number, and has LeafPeek's own plugins or those of the player's own folder: they pass
 * for LeafPeek's, as they always did. In every other case one that is not said to be LeafPeek's is not. */
export function sourceOf(entry: Dict, view: Dict): Source {
  return entry.from === "leafpeek" || (entry.from === undefined && view.elements === undefined) ? "leafpeek" : "file";
}
