// Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.

// What a plugin can draw. The limits of a whole drawing, and the rules between fields, are in docs/plugins.md, "UI parts".

/** The tones of LeafPeek's look. */
export type Tone = "good" | "bad" | "warning" | "unknown" | "remembered" | "info" | "neutral";

/** `auto` is the tone's own symbol. */
export type Mark = "auto" | "down" | "up" | "none";

/** How a moment is written. */
export type TimeForm = "clock" | "age";

/** How a chart's series is drawn. */
export type SeriesStyle = "line" | "dots";

/** Text alone, or on a filled ground. */
export type LabelStyle = "plain" | "chip";

/** Which corner of a label is at its place. */
export type Anchor = "top-left" | "top-right" | "bottom-left" | "bottom-right";

/** What a chart's numbers are. */
export type ChartKind = "price" | "number";

/**
 * A table's cell, a pair's right side or a stat's figure; a text alone is allowed too. The check also holds it to this:
 * - A value holds at most one of `text`, `number`, `price`, `price_range`, `time` and `button`.
 * - It holds at least one of them, or a `spark`.
 * - `decimals` stands only beside a `number`.
 * - `approx` stands only beside a `price` or a `price_range`.
 * - `time_form` stands only beside a `time`.
 * - In a `price_range`, 0 ≤ low ≤ high.
 * - `strength` stands only beside the tones `good` and `bad`.
 * - `item` stands only in a table's cell.
 * - `item` stands only beside a `text` or a `button`.
 */
export interface Value {
  /** at most 500 letters */
  text?: string;
  /** with thousands separators */
  number?: number;
  /** of mesos, in a short form where space is tight (744K, 1.38M) and exact on hover; from 0 */
  price?: number;
  /** of mesos: "744K – 1.38M" */
  price_range?: [number, number];
  /** a moment as UTC seconds since 1970, in the years 1 to 9999; −62,135,596,800 to 253,402,300,799 */
  time?: number;
  /** whose click sends its `id` */
  button?: ValueButton;
  /** of a `number`; 0 to 3; without it 0 */
  decimals?: number;
  /** puts `~` before a `price` or `price_range`; without it false */
  approx?: boolean;
  /** date and time in the player's time zone, or "53 s ago"; without it "clock" */
  time_form?: TimeForm;
  /** evenly spaced: a small line chart; `text` with it describes it; 2 to 200 of them */
  spark?: number[];
  /** short, after the figure; at most 500 letters */
  unit?: string;
  /** in a second line under it; at most 500 letters */
  note?: string;
  /** without it "neutral" */
  tone?: Tone;
  /** only with the tones `good` and `bad`; 0 is drawn neutral; 0 to 3; without it 3 */
  strength?: number;
  /** without it "auto" */
  mark?: Mark;
  /** fills it with the tone's colour; without it false */
  chip?: boolean;
  /** shown on hover; at most 500 letters */
  hint?: string;
  /** in a table's cell with a `text` or `button`: the game's item it is about, by its ID or its exact name, to show the item's icon beside it */
  item?: number | string;
}

/** A value anywhere but in a table's cell. */
export type PlainValue = Omit<Value, "item"> & { item?: never };

/** In a value */
export interface ValueButton {
  /** at most 40 letters */
  text: string;
  /** at most 500 letters */
  id: string;
}

/** Of a row */
export type Piece = TextPiece | ButtonPiece;

/** Of a row */
export interface TextPiece {
  /** at most 500 letters */
  text: string;
  button?: never;
  id?: never;
}

/** Of a row */
export interface ButtonPiece {
  /** at most 40 letters */
  button: string;
  /** at most 500 letters */
  id: string;
  text?: never;
}

/** In `pairs` */
export interface Pair {
  /** at most 500 letters */
  label: string;
  value: string | PlainValue;
}

/**
 * Of a table. The check also holds it to this:
 * - The parts of a `detail` stand one level deeper than the table, and at most `deepest` levels deep.
 */
export interface TableRow {
  /** one for each column */
  cells: (string | Value)[];
  /** a click on the row sends it; at most 500 letters */
  id?: string;
  /** shown under the row when it is clicked, on web pages */
  detail?: Part[];
  /** without it "neutral" */
  tone?: Tone;
}

/** Of a table */
export interface Sort {
  /** 0 for the first column; from 0 */
  column: number;
  /** without it false */
  descending?: boolean;
}

/** Of a chart */
export interface Series {
  /** at most 500 letters */
  name: string;
  points: Point[];
  /** without it "line" */
  style?: SeriesStyle;
  /** without it "neutral" */
  tone?: Tone;
  /** without it "auto" */
  mark?: Mark;
}

/** Of a series */
export type Point = [time: number, value: number];

/**
 * Of a chart. The check also holds it to this:
 * - In each point of a band, `low` is not above `high`.
 */
export interface Band {
  /** at most 500 letters */
  name: string;
  points: BandPoint[];
}

/** Of a band */
export type BandPoint = [time: number, low: number, high: number];

/** Of a chart */
export interface Reference {
  /** at most 500 letters */
  name: string;
  value: number;
  /** without it "neutral" */
  tone?: Tone;
}

/** Of a chart */
export interface TimeRange {
  /** at most 40 letters */
  text: string;
  /** above 0; null for all of it */
  seconds: number | null;
}

/**
 * Of a chart. The check also holds it to this:
 * - `low` is not above `high`.
 */
export interface Clip {
  low?: number;
  high?: number;
}

/** Of `chips` */
export interface Choice {
  /** at most 500 letters */
  id: string;
  /** at most 40 letters */
  text: string;
  count?: number;
}

/** Of a shape: what it moves with */
export type Follows = FollowsRow | FollowsDescription;

/** A row of a player's shop */
export interface FollowsRow {
  panel: "player_shop";
  /** among the rows in sight, 0 for the first; from 0 */
  row: number;
  /** that of the value that the shape was made from */
  read_at: number;
}

/** The description under the mouse */
export interface FollowsDescription {
  panel: "descriptions";
  /** that of the value that the shape was made from */
  read_at: number;
  row?: never;
}

/**
 * - A row with a `type` names a tone, never a colour.
 */
export interface RowPart {
  type: "row";
  pieces: Piece[];
  /** monospaced; without it false */
  mono?: boolean;
  /** drawn on as many lines as it needs; without it false */
  wrap?: boolean;
  /** without it "auto" */
  mark?: Mark;
  /** without it "neutral" */
  tone?: Tone;
}

export interface PairsPart {
  type: "pairs";
  /** whose values are right-aligned */
  pairs: Pair[];
  /** without it "neutral" */
  tone?: Tone;
}

export interface StatPart {
  type: "stat";
  /** at most 500 letters */
  label: string;
  /** its `unit` and `note` show under the figure */
  value: string | PlainValue;
  /** without it "neutral" */
  tone?: Tone;
}

export interface ProgressPart {
  type: "progress";
  /** at most 500 letters */
  label: string;
  /** 0 to 1; null when not known */
  fraction: number | null;
  /** at most 500 letters */
  text?: string;
  /** without it "neutral" */
  tone?: Tone;
}

export interface NoticePart {
  type: "notice";
  /** at most 500 letters */
  text: string;
  /** without it "info" */
  tone?: Tone;
}

/**
 * - Each row of a table has one cell for each column.
 * - `sort` names one of the table's columns.
 * - `id`, `total` and `offset` stand together or not at all.
 * - `offset` and the rows sent are together at most `total`.
 */
export interface TablePart {
  type: "table";
  /** at most 500 letters */
  title?: string;
  /** their titles; 1 to 12 of them */
  columns: string[];
  rows: TableRow[];
  sort?: Sort;
  /** shown when there are no rows; at most 500 letters */
  empty?: string;
  /** of a paged table; at most 500 letters */
  id?: string;
  /** of a paged table: the rows in all; from 0 */
  total?: number;
  /** of a paged table: where the rows sent start; from 0 */
  offset?: number;
  /** without it "neutral" */
  tone?: Tone;
}

/**
 * - Parts stand at most `deepest` levels deep: at the top, and in a section or a row's `detail`.
 */
export interface SectionPart {
  type: "section";
  /** at most 500 letters */
  title: string;
  parts: Part[];
  /** without it false */
  folded?: boolean;
  /** without it "neutral" */
  tone?: Tone;
}

/**
 * - `range` is the number of one of the `ranges`, or 0 where there are none.
 */
export interface ChartPart {
  type: "chart";
  /** at most 500 letters */
  title?: string;
  /** without it "number" */
  kind?: ChartKind;
  /** at most 500 letters */
  unit?: string;
  series: Series[];
  /** a shaded usual range */
  band?: Band;
  /** level lines */
  references?: Reference[];
  /** a choice of time spans */
  ranges?: TimeRange[];
  /** the one chosen at first, 0 for the first of `ranges`; from 0; without it 0 */
  range?: number;
  /** the moment from which the ranges count back */
  end?: number;
  /** shown when there is nothing to draw; at most 500 letters */
  empty?: string;
  /** limits the value axis */
  clip?: Clip;
  /** without it "neutral" */
  tone?: Tone;
}

/**
 * - `chosen` is the id of one of the `choices`.
 */
export interface ChipsPart {
  type: "chips";
  choices: Choice[];
  /** that of a choice; at most 500 letters */
  chosen?: string;
  /** without it "neutral" */
  tone?: Tone;
}

export interface InputPart {
  type: "input";
  /** at most 500 letters */
  id: string;
  /** at most 40 letters */
  button: string;
  /** at most 500 letters */
  placeholder?: string;
  /** at most 500 letters */
  value?: string;
  /** without it "neutral" */
  tone?: Tone;
}

export type Part = RowPart | PairsPart | StatPart | ProgressPart | NoticePart | TablePart | SectionPart | ChartPart | ChipsPart | InputPart;

/**
 * - A shape has a tone or a colour, never both.
 */
export interface OutlineShape {
  shape: "outline";
  x: number;
  y: number;
  width: number;
  height: number;
  /** without it "neutral" */
  tone?: Tone;
  /** nothing between them; 1 to 2; without it 1 */
  thickness?: 1 | 2;
  /** in place of a tone */
  colour?: string;
  /** what it moves with: a row of a player's shop, or the description under the mouse */
  follows?: Follows;
}

/**
 * - `strength` stands only beside the tones `good` and `bad`.
 * - A label with a tone has no background.
 * - Only a chip has a background.
 */
export interface LabelShape {
  shape: "label";
  x: number;
  y: number;
  /** at most 500 letters */
  text: string;
  /** without it "neutral" */
  tone?: Tone;
  /** only with the tones `good` and `bad`; 0 to 3; without it 3 */
  strength?: number;
  /** without it "auto" */
  mark?: Mark;
  /** without it "plain" */
  style?: LabelStyle;
  /** how high its letters are; the overlay draws them at most 40 times the scale of the interface high; from 4; without it 12 */
  size?: number;
  /** without it "top-left" */
  anchor?: Anchor;
  /** in place of a tone */
  colour?: string;
  /** a chip's only */
  background?: string;
  /** as an outline's */
  follows?: Follows;
}

export interface LineShape {
  shape: "line";
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  /** unlike the other shapes, since a line without a colour was green before there were tones; without it "good" */
  tone?: Tone;
  /** 1 to 2; without it 1 */
  thickness?: 1 | 2;
  /** in place of a tone */
  colour?: string;
  /** as an outline's */
  follows?: Follows;
}

export type Shape = OutlineShape | LabelShape | LineShape;

/** What each shape and each part at the top of a panel may have besides. Join it to one: `Shape & AtTheTop`, `Part & AtTheTop`. */
export interface AtTheTop {
  /** It is drawn only while these groups are shown (`true`) or hidden (`false`). It names at least one group, and only groups that the plugin declares. */
  when?: Record<string, boolean>;
}

/** The limits of what a plugin can draw. Those of a whole drawing count its lists together. */
export interface Limits {
  /** The largest whole number that JavaScript and a 64-bit fraction both hold exactly. */
  biggest: number;
  /** Pixels from 0, for shapes' places and sizes only. */
  farthest: number;
  /** A value's `time`: the first moment of the year 1, in seconds since 1970 (UTC). */
  earliest_time: number;
  /** The same: the last second of the year 9999. */
  latest_time: number;
  /** Decimals of a number. */
  most_decimals: number;
  /** The strongest `strength` of a tone. */
  strongest: number;
  /** The thinner `thickness` of an outline or a line. */
  thinnest: number;
  /** The thicker one. There is none between them. */
  thickest: number;
  /** The least `size` of a label. */
  smallest_label: number;
  /** Columns of a table. */
  most_columns: number;
  /** Levels of parts: a section's parts are the second, their sections' parts the third. */
  deepest: number;
  /** Numbers in a `spark`. */
  most_spark: number;
  /** The fewest numbers in a `spark`. */
  fewest_spark: number;
  /** Shapes; and shapes and the pieces of rows without a `type` together, where a row with no pieces counts as one. */
  shapes: number;
  /** Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges. A row without a `type` in `panel` counts as the row that it becomes. An entry of `explains` counts as many as its `of` has, and one when that is empty. */
  entries: number;
  /** Each series point, each band's point and each spark number. */
  points: number;
  /** Every text and id in the drawing: shapes, panel, web panel and overview together. A button's text and its id both count, so a `Button` with no `id` of its own, which sends its text again as its id, counts its text twice. */
  letters: number;
  /** Everything that can be clicked, typed in or paged. */
  ids: number;
  /** The buttons in `row` parts: each is a window of its own on the overlay. */
  buttons: number;
  /** Every text but a button's. The kit cuts the text of an error that it shows in place of a list, and your plugin's log has all of it. */
  one_text: number;
  /** A row's button, a value's `button`, an `input`'s `button`, a choice, and a chart's range. */
  button_text: number;
  /** Its letters count among the letters of the drawing too. */
  one_id: number;
  /** The drawing's `data`, written as JSON. The overlay never gets it. */
  data: number;
}
