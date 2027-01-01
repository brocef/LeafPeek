// Where the Debugger's texts and outlines lie, in the picture's pixels, and how wide a text is. And the shapes and rows that it draws.
import type { Area, DrawnPart, DrawnShape, Explains } from "@leafpeek/plugin-kit";

/** A rectangle. */
export type Edges = readonly [left: number, top: number, right: number, bottom: number];
/** How far the picture goes to the right and down. */
export type End = readonly [right: number, bottom: number];

/** Read now, does not read, is remembered, is the player's own, is empty. Red and violet are marks: see between.ts. */
export type Tone = "good" | "bad" | "remembered" | "info" | "unknown";
export type Outline = Extract<DrawnShape, { shape: "outline" }> & { tone: Tone };
export type Label = Extract<DrawnShape, { shape: "label" }> & { tone: Tone; size: number };
export type Row = Extract<DrawnPart, { type: "row" }> & { tone: Tone } & Explains;
export type Item = Outline | Label | Row;

/** What a display hides or shows together, by the name of the group in the manifest. */
export interface Group {
  name: string;
  items: Item[];
}

export const outline = (x: number, y: number, width: number, height: number, tone: Tone): Outline => ({ shape: "outline", x, y, width, height, tone });
/** `right`: x is the text's right end. */
export const label = (x: number, y: number, text: string, tone: Tone, size: number, right = false): Label => ({ shape: "label", x, y, text, tone, mark: "none", size, ...(right && { anchor: "top-right" }) });
/** A line of the panel. */
export const row = (text: string, tone: Tone): Row => ({ type: "row", pieces: [{ text }], tone, mark: "none", mono: true });
/** A line of the panel on parts that do not read, as long as it is. LeafPeek need not say them too. */
export const explaining = (text: string, explains: Explains["explains"]): Row => ({ ...row(text, "bad"), wrap: true, ...(explains && explains.length > 0 && { explains }) });

export const isOutline = (item: Item): item is Outline => "shape" in item && item.shape === "outline";
export const isLabel = (item: Item): item is Label => "shape" in item && item.shape === "label";

/**
 * How wide a letter is, for the text's size, since a plugin cannot measure a text. Each width is at least that of the Mac's font at 15 pixels; Windows' font is narrower. Any other letter
 * is as wide as the widest.
 */
const WIDTHS = new Map(([
  [0.28, " ijl|"], [0.32, "',./:;I\\"], [0.36, "!"], [0.4, "()[]ft{}"], [0.44, "r"], [0.48, "*-"], [0.52, '"`'], [0.56, "?_acsvxyz"], [0.6, "EFJLehknou"], [0.65, "#$+0123456789<=>Tbdgpq~"],
  [0.69, "BKPRSVYZ"], [0.72, "&ACX^"], [0.76, "DGHNU"], [0.8, "OQ"], [0.84, "w"], [0.88, "M"], [0.92, "@m…"], [1, "%W"],
] as [number, string][]).flatMap(([width, letters]) => [...letters].map((letter): [string, number] => [letter, width])));
/** Below 15 pixels the font is set wider, by so much a letter for each pixel. */
const SMALLER = 0.0065;
/** A label's two sides, for its size. */
const SIDES = 0.85;
/** A label's height, for its size. */
export const LINE = 4 / 3;

/** At least the width of a text's label, and at most about a seventh more. */
export function wide(text: string, size: number): number {
  // What each step of the sum rounds away is added at the end, as everywhere in LeafPeek
  let [total, lost, many] = [0, 0, 0];
  for (const letter of text) {
    const width = WIDTHS.get(letter) ?? 1;
    const next = total + width;
    lost += total >= width ? total - next + width : width - next + total;
    total = next;
    many += 1;
  }
  return (total + lost + Math.max(15 - size, 0) * SMALLER * many + SIDES) * size;
}

/** Where a text is drawn at most. */
export function rect(x: number, y: number, text: string, size: number, right = false): Edges {
  const width = wide(text, size);
  return [right ? x - width : x, y, right ? x : x + width, y + size * LINE];
}

/** Whether a text can stand there: all of it in the picture, and over nothing that is there already. */
export function free([left, top, right, bottom]: Edges, end: End, taken: readonly Edges[]): boolean {
  if (left < 0 || top < 0 || right > end[0] + 0.01 || bottom > end[1] + 0.01) return false;
  return !taken.some((one) => left < one[2] - 0.01 && one[0] < right - 0.01 && top < one[3] - 0.01 && one[1] < bottom - 0.01);
}

export const edges = ([x, y, width, height]: readonly [number, number, number, number]): Edges => [x, y, x + width, y + height];
export const edgesOf = ({ x, y, width, height }: Area): Edges => edges([x, y, width, height]);

/** Where the texts among these are, over which no other may lie. */
export const textsOf = (items: readonly Item[]): Edges[] => items.filter(isLabel).map(({ x, y, text, size, anchor }) => rect(x, y, text, size, anchor === "top-right"));
