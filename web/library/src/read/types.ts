// The shapes the lenient reader gives: every part, value and shape with every field filled in (docs/plugins.md, "UI parts").

export const TONES = ["good", "bad", "warning", "unknown", "remembered", "info", "neutral"] as const;
export type Tone = (typeof TONES)[number];
export const MARKS = ["auto", "down", "up", "none"] as const;
export type Mark = (typeof MARKS)[number];

export interface ReadButton {
  text: string;
  id: string;
}

export interface ReadValue {
  text: string | null;
  number: number | null;
  decimals: number;
  price: number | null;
  approx: boolean;
  price_range: [number, number] | null;
  time: number | null;
  time_form: "clock" | "age";
  button: ReadButton | null;
  spark: number[] | null;
  unit: string | null;
  note: string | null;
  tone: Tone;
  strength: number;
  mark: Mark;
  chip: boolean;
  hint: string | null;
  /** The ID of the item whose icon stands beside the text or button; only there when it is given. */
  item?: number;
}

export type ReadPiece = { text: string } | { button: string; id: string };

interface Toned {
  tone: Tone;
}

export interface ReadRow extends Toned {
  type: "row";
  pieces: ReadPiece[];
  mono: boolean;
  mark: Mark;
  colour: string | null;
  wrap?: true;
}

export interface ReadPairs extends Toned {
  type: "pairs";
  pairs: { label: string; value: ReadValue }[];
}

export interface ReadStat extends Toned {
  type: "stat";
  label: string;
  value: ReadValue;
}

export interface ReadProgress extends Toned {
  type: "progress";
  label: string;
  fraction: number | null;
  text: string | null;
}

export interface ReadNotice extends Toned {
  type: "notice";
  text: string;
}

export interface ReadTableRow {
  cells: ReadValue[];
  id: string | null;
  detail: ReadPart[];
  tone: Tone;
}

export interface ReadTable extends Toned {
  type: "table";
  title: string | null;
  columns: string[];
  rows: ReadTableRow[];
  sort: { column: number; descending: boolean } | null;
  empty: string | null;
  id: string | null;
  total: number | null;
  offset: number | null;
}

export interface ReadSection extends Toned {
  type: "section";
  title: string;
  parts: ReadPart[];
  folded: boolean;
}

export interface ReadSeries {
  name: string;
  points: [number, number][];
  style: "line" | "dots";
  tone: Tone;
  mark: Mark;
}

export interface ReadChart extends Toned {
  type: "chart";
  title: string | null;
  kind: "price" | "number";
  unit: string | null;
  series: ReadSeries[];
  band: { name: string; points: [number, number, number][] } | null;
  references: { name: string; value: number; tone: Tone }[];
  ranges: { text: string; seconds: number | null }[];
  range: number;
  end: number | null;
  empty: string | null;
  clip: { low: number | null; high: number | null } | null;
}

export interface ReadChips extends Toned {
  type: "chips";
  choices: { id: string; text: string; count: number | null }[];
  chosen: string | null;
}

export interface ReadInput extends Toned {
  type: "input";
  id: string;
  button: string;
  placeholder: string | null;
  value: string | null;
}

export type ReadPart =
  | ReadRow | ReadPairs | ReadStat | ReadProgress | ReadNotice | ReadTable | ReadSection | ReadChart | ReadChips | ReadInput;
export type PartType = ReadPart["type"];

interface ShapeBase {
  tone: Tone;
  colour: string | null;
}

export interface ReadOutline extends ShapeBase {
  shape: "outline";
  x: number;
  y: number;
  width: number;
  height: number;
  thickness: 1 | 2;
}

export interface ReadLine extends ShapeBase {
  shape: "line";
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  thickness: 1 | 2;
}

export interface ReadLabel extends ShapeBase {
  shape: "label";
  x: number;
  y: number;
  text: string;
  strength: number;
  mark: Mark;
  style: "plain" | "chip";
  size: number;
  anchor: "top-left" | "top-right" | "bottom-left" | "bottom-right";
  background: string | null;
}

export type ReadShape = ReadOutline | ReadLine | ReadLabel;

/** A plugin's part of the view, as a display draws it. */
export interface ReadPlugin {
  panel: ReadPart[];
  /** The parts a web page draws in place of the panel, or null when the plugin sends none (or the host is an older one). */
  web_panel: ReadPart[] | null;
  /** The parts of its own card on the Overview, or null when the plugin sends none (or the host is an older one). */
  overview: ReadPart[] | null;
  shapes: ReadShape[];
}
