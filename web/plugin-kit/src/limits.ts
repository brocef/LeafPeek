// Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.

/** The limits of what a plugin can draw. Those of a whole drawing count its lists together. */
export const LIMITS = {
  /** The largest whole number that JavaScript and a 64-bit fraction both hold exactly. */
  biggest: 9_007_199_254_740_991,
  /** Pixels from 0, for shapes' places and sizes only. */
  farthest: 20_000,
  /** A value's `time`: the first moment of the year 1, in seconds since 1970 (UTC). */
  earliest_time: -62_135_596_800,
  /** The same: the last second of the year 9999. */
  latest_time: 253_402_300_799,
  /** Decimals of a number. */
  most_decimals: 3,
  /** The strongest `strength` of a tone. */
  strongest: 3,
  /** The thinner `thickness` of an outline or a line. */
  thinnest: 1,
  /** The thicker one. There is none between them. */
  thickest: 2,
  /** The least `size` of a label. */
  smallest_label: 4,
  /** Columns of a table. */
  most_columns: 12,
  /** Levels of parts: a section's parts are the second, their sections' parts the third. */
  deepest: 3,
  /** Numbers in a `spark`. */
  most_spark: 200,
  /** The fewest numbers in a `spark`. */
  fewest_spark: 2,
  /** Shapes; and shapes and the pieces of rows without a `type` together, where a row with no pieces counts as one. */
  most_drawn: 2000,
  /** Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges. A row without a `type` in `panel` counts as the row that it becomes. */
  most_panel: 1500,
  /** Each series point, each band's point and each spark number. */
  most_points: 4000,
  /** Every text and id in the drawing: shapes, panel, web panel and overview together. A button's text and its id both count, so a `Button` with no `id` of its own, which sends its text again as its id, counts its text twice. */
  most_letters: 20_000,
  /** Everything that can be clicked, typed in or paged. */
  most_ids: 200,
  /** The buttons in `row` parts: each is a window of its own on the overlay. */
  most_buttons: 30,
  /** Every text but a button's. The kit cuts the text of an error that it shows in place of a list, and your plugin's log has all of it. */
  longest_text: 500,
  /** A row's button, a value's `button`, an `input`'s `button`, a choice, and a chart's range. */
  longest_button: 40,
  /** Its letters count among the letters of the drawing too. */
  longest_id: 500,
  /** The drawing's `data`, written as JSON. The overlay never gets it. */
  most_data: 200_000,
} as const;

/** What of each element counts, and as what (room.ts). @internal */
export const COUNTED: Readonly<Record<string, Readonly<Record<string, string>>>> = {
  row: { pieces: "each piece" },
  pairs: { pairs: "each pair" },
  stat: { label: "text", value: "value" },
  progress: { label: "text", text: "text" },
  notice: { text: "text" },
  table: { title: "text", columns: "text", rows: "each table_row", empty: "text", id: "id" },
  section: { title: "text", parts: "parts" },
  chart: { title: "text", unit: "text", series: "each series", band: "each band", references: "each reference", ranges: "each range", empty: "text" },
  chips: { choices: "each choice" },
  input: { id: "id", button: "text", placeholder: "text", value: "text" },
  value: { text: "text", button: "one button", spark: "points", unit: "text", note: "text", hint: "text", item: "text" },
  button: { text: "text", id: "id" },
  piece: { text: "text", button: "text", id: "id" },
  pair: { label: "text", value: "value" },
  table_row: { cells: "each value", id: "id", detail: "parts" },
  series: { name: "text", points: "points" },
  band: { name: "text", points: "points" },
  reference: { name: "text" },
  range: { text: "text" },
  choice: { id: "id", text: "text" },
  label: { text: "text" },
};
