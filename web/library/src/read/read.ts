// The lenient reader: what leafpeek.host.ui_parts.read does in Python, for a display in a browser. Both give exactly the `read`
// of each case in tests/ui_parts/display.json.
import { isDict, type Json } from "./basics.js";
import { readPart } from "./parts.js";
import { readShape } from "./shapes.js";
import type { ReadPlugin, ReadShape } from "./types.js";

/**
 * A plugin's part of the view (its `panel`, `web_panel` and `shapes`), as a display draws it: every part and shape with every
 * field filled in, keys it does not know dropped, a part it cannot read as the "Needs a newer LeafPeek" notice, a shape it cannot
 * read left out. Never throws, whatever JSON it is given.
 */
export function read(plugin: Json): ReadPlugin {
  if (!isDict(plugin)) return { panel: [], web_panel: null, shapes: [] };
  const { panel, web_panel, shapes } = plugin;
  return {
    panel: Array.isArray(panel) ? panel.map((part) => readPart(part)) : [],
    web_panel: Array.isArray(web_panel) ? web_panel.map((part) => readPart(part)) : null,
    shapes: Array.isArray(shapes) ? shapes.map(readShape).filter((shape): shape is ReadShape => shape !== null) : [],
  };
}
