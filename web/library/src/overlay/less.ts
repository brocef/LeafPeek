// What goes from a page to the overlay, and what comes back from it (docs/displays.md, "After `joined`").

/** The largest message that the overlay takes, in bytes. */
export const LARGEST = 2 ** 20;
const SCALES = [0.25, 16] as const, SIDES = [1, 16_384] as const, PLUGINS = 200; // the overlay passes over a view beyond these (`fits` of rust/server/src/page_link.rs)
// What the overlay does not draw. These are left out, and nothing is picked, so that a key that a later overlay needs is not forgotten here.
const NOT_DRAWN = new Set(["values", "declarations", "settings", "unsaved"]), NOT_DRAWN_OF_A_PLUGIN = new Set(["data", "settings", "web_panel"]);

type Some = Record<string, unknown>;

export function isObject(given: unknown): given is Some {
  return typeof given === "object" && given !== null && !Array.isArray(given);
}

const without = (whole: Some, left: Set<string>): Some => Object.fromEntries(Object.entries(whole).filter(([name]) => !left.has(name)));
const between = (given: unknown, [least, most]: readonly [number, number]): boolean => typeof given === "number" && given >= least && given <= most;

/** The view without what the overlay does not draw, as the message to send; null for one that the overlay would pass over, or that is too large to send. */
export function viewMessage(view: unknown): string | null {
  if (!isObject(view) || !between(view.scale, SCALES) || !Array.isArray(view.plugins) || view.plugins.length > PLUGINS) return null;
  const picture = view.picture ?? null; // null before the first one
  if (picture !== null && !(Array.isArray(picture) && picture.length === 2 && picture.every((side) => between(side, SIDES)))) return null;
  const plugins = view.plugins.map((plugin) => (isObject(plugin) ? without(plugin, NOT_DRAWN_OF_A_PLUGIN) : plugin));
  const text = JSON.stringify({ type: "view", view: { ...without(view, NOT_DRAWN), plugins } });
  return text.length <= LARGEST && new TextEncoder().encode(text).length <= LARGEST ? text : null;
}

/** A display's message from the overlay as the page's host may get it, or null for one that is dropped: a click in a plugin, starting or stopping a plugin, and the text size pass.
 * No other setting can be changed from there. The host checks what passes, as it does the page's own. */
export function passed(message: unknown): Some | null {
  if (!isObject(message)) return null;
  const { type, plugin, id, owner, name, value, size } = message;
  if (type === "click" && typeof plugin === "string" && typeof id === "string") return { type, plugin, id };
  if (type === "setting" && typeof owner === "string" && owner !== "core" && name === "started" && typeof value === "boolean") return { type, owner, name, value };
  if (type === "text_size" && (size === null || typeof size === "number")) return { type, size };
  return null;
}
