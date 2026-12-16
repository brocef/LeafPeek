// Shapes drawn on the game (leafpeek/host/ui_parts.py, `_place` and `read_shape`). The web reads them, since the shared cases
// include them, but draws none: the overlay draws shapes.
import { FARTHEST, choice, colour, isDict, strength, within, type Json } from "./basics.js";
import { MARKS, TONES, type ReadShape } from "./types.js";

const SHAPE_PLACES = { outline: ["x", "y", "width", "height"], label: ["x", "y"], line: ["x1", "y1", "x2", "y2"] } as const;
const LABEL_STYLES = ["plain", "chip"] as const;
const ANCHORS = ["top-left", "top-right", "bottom-left", "bottom-right"] as const;

function place(value: Json): number | null {
  return within(value, FARTHEST) ? value : null;
}

/** A shape with every field filled in, or null for one of an unknown kind or missing a field it needs. Never throws. */
export function readShape(shape: Json): ReadShape | null {
  if (!isDict(shape) || typeof shape.shape !== "string" || !Object.hasOwn(SHAPE_PLACES, shape.shape)) return null;
  const kind = shape.shape as keyof typeof SHAPE_PLACES;
  const places = Object.fromEntries(SHAPE_PLACES[kind].map((key) => [key, place(shape[key])]));
  if (Object.values(places).some((v) => v === null) || (kind === "label" && typeof shape.text !== "string")) return null;
  const found: Record<string, unknown> = { shape: kind, ...places, tone: choice(shape.tone, TONES, "neutral"), colour: colour(shape.colour) };
  if (kind === "label") {
    const size = place(shape.size);
    Object.assign(found, {
      text: shape.text, strength: strength(shape.strength), mark: choice(shape.mark, MARKS, "auto"),
      style: choice(shape.style, LABEL_STYLES, "plain"), size: size !== null && size > 0 ? size : 12,
      anchor: choice(shape.anchor, ANCHORS, "top-left"), background: colour(shape.background),
    });
  } else {
    found.thickness = shape.thickness === 1 || shape.thickness === 2 ? shape.thickness : 1;
  }
  return found as unknown as ReadShape;
}
