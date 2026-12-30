// The lenient reader: what rust/types/src/ui does in LeafPeek's program, for a display in a browser. Both give exactly the `read`
// of each case in tests/ui_parts/display.json.
import { b, dicts, isDict, type Dict, type Json } from "./basics.js";
import { readPart } from "./parts.js";
import { readShape } from "./shapes.js";
import type { ReadPlugin, ReadShape } from "./types.js";

/** Whether each group of the plugin's drawings is shown at first, by its name: a page keeps no choices of its own. */
function groups(plugin: Dict): Map<string, boolean> {
  return new Map(dicts(plugin.groups).flatMap((group) => typeof group.name === "string" ? [[group.name, b(group.shown, true)] as const] : []));
}

/** Whether a shape or part is drawn while the groups are shown or hidden so. A group that is not declared counts as shown. */
function holds(entry: Json, shown: Map<string, boolean>): boolean {
  const when = isDict(entry) ? entry.when : null;
  return !isDict(when) || Object.entries(when).every(([name, wanted]) => (shown.get(name) ?? true) === b(wanted, true));
}

/**
 * A plugin's part of the view (its `panel`, `web_panel`, `overview` and `shapes`), as a display draws it: every part and shape with every
 * field filled in, keys it does not know dropped, a part it cannot read as the "Needs a newer LeafPeek" notice, a shape it cannot
 * read left out. What belongs to a group that the plugin declares hidden at first is left out too. Never throws, whatever JSON it is given.
 */
export function read(plugin: Json): ReadPlugin {
  if (!isDict(plugin)) return { panel: [], web_panel: null, overview: null, shapes: [] };
  const { panel, web_panel, overview, shapes } = plugin;
  const shown = groups(plugin);
  return {
    panel: Array.isArray(panel) ? panel.filter((part) => holds(part, shown)).map((part) => readPart(part)) : [],
    web_panel: Array.isArray(web_panel) ? web_panel.map((part) => readPart(part)) : null,
    overview: Array.isArray(overview) ? overview.map((part) => readPart(part)) : null,
    shapes: Array.isArray(shapes) ? shapes.filter((shape) => holds(shape, shown)).map(readShape).filter((shape): shape is ReadShape => shape !== null) : [],
  };
}
