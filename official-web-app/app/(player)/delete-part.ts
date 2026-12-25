import { deleteKept } from "@leafpeek/web/reader";
import { takeMark } from "./mark-of-data.ts";
import { forgetKey } from "./overlay-key.ts";
import { forgetWishes } from "./picture-wishes.ts";

const HOLDS = 10_000; // milliseconds after which another tab holds on to the data for longer than any save takes
const ONCE_MORE = 500; // milliseconds

/** Deletes all that LeafPeek keeps in this browser for one player, and the overlay's key, which belongs to the browser. It waits for another tab that holds on to it, however long that takes, and fails when the browser refuses.
 * @param waits is called when it waits for that long */
export async function deletePart(part: string, waits: () => void): Promise<void> {
  const late = setTimeout(waits, HOLDS);
  try {
    await deleteKept(part);
    // A reader that stood in line for the data gets them as soon as the one before it has ended, and makes a new, empty database. Of one that is deleted it writes nothing back.
    await new Promise((go) => setTimeout(go, ONCE_MORE));
    await deleteKept(part);
  } finally {
    clearTimeout(late);
  }
  forgetWishes(part);
  forgetKey();
  takeMark(part); // last: as long as something may be there, the mark says so
}
