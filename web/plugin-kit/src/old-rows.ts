// Rows from before a panel had parts, `{"parts": […], "colour": "#ffe060"}`. The plugins in Rust send them, and so they stand in their answer books. The kit has no such form.
// It imports nothing, so that the test in Node can take this file as it is.

/** LeafPeek's colours from that time, and the tone that each is now: `COLOUR_TONES` in rust/types/src/ui/check/words.rs. tests/node/plugin-kit-drawings.test.mjs holds these to LeafPeek's own check. @internal */
export const TONES_OF_COLOURS: Readonly<Record<string, string>> = {
  "#ff5050": "bad", "#ffe060": "neutral", "#ffffff": "neutral", "#00ff00": "good", "#40ff80": "good", "#60d060": "good", "#60c0ff": "info", "#e080ff": "remembered", "#c0c0c0": "unknown",
};

const isFields = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);

/** The part that LeafPeek makes of an old row, as `old_row` in rust/types/src/ui/check/parts.rs. Anything else stays as it is. */
function asPart(entry: unknown): unknown {
  if (!isFields(entry) || "type" in entry || !("parts" in entry)) return entry;
  const { parts, colour } = entry, tone = TONES_OF_COLOURS[String(colour).toLowerCase()];
  return { type: "row", pieces: parts, mono: true, mark: "none", ...(tone === undefined ? { colour } : { tone }) };
}

/** A drawing with the parts that LeafPeek makes of its old rows. @internal */
export function withoutOldRows(drawing: unknown): unknown {
  if (!isFields(drawing)) return drawing;
  return Object.fromEntries(Object.entries(drawing).map(([name, list]) => [name, ["panel", "web_panel", "overview"].includes(name) && Array.isArray(list) ? list.map(asPart) : list]));
}
