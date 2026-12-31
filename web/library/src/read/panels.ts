// The eleven panels the built-in readers read, in the order the Overview lists them, and the keys of the view's `areas` that
// stand for each (one per reader). rust/dev/tests/repository/web.rs checks the file against the built-in readers, with no Node.
import data from "./panels.json" with { type: "json" };

export interface Panel {
  /** The panel's name, as each of its readers gives it. */
  panel: string;
  /** How a page names it. */
  shown_as: string;
  /** The readers' names: the keys of the view's `areas` that mean this panel was found in the picture. */
  keys: string[];
}

export const panels: readonly Panel[] = data;
