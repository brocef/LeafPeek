// Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.

// Since which version of the description each element, field and word exists, for a page that is newer than the overlay.

export interface Field {
  since: number;
  /** The list in `words` that its word is of. */
  word?: string;
  /** What stands in it, or in each entry of its list: one of `objects`, or "part". */
  of?: string;
  /** What it stands in says nothing without it: it has to be there, or it is the one figure of a value. */
  needed?: true;
}

export interface Element {
  since: number;
  fields?: Record<string, Field>;
  /** It is one of these `objects`. */
  either?: string[];
}

export interface Elements {
  version: number;
  words: Record<string, Record<string, number>>;
  /** What each shape and each part at the top of a panel may have besides. */
  top: Record<string, Field>;
  parts: Record<string, Element>;
  shapes: Record<string, Element>;
  objects: Record<string, Element>;
  /** What stands in the place of a part that the overlay does not know yet. */
  instead: { type: string; text: string; tone: string };
}

export const ELEMENTS: Elements = {
  version: 1,
  words: {
    tones: { "good": 1, "bad": 1, "warning": 1, "unknown": 1, "remembered": 1, "info": 1, "neutral": 1 },
    marks: { "auto": 1, "down": 1, "up": 1, "none": 1 },
    time_forms: { "clock": 1, "age": 1 },
    series_styles: { "line": 1, "dots": 1 },
    label_styles: { "plain": 1, "chip": 1 },
    anchors: { "top-left": 1, "top-right": 1, "bottom-left": 1, "bottom-right": 1 },
    chart_kinds: { "price": 1, "number": 1 },
  },
  top: {
    when: { since: 1 },
  },
  parts: {
    row: { since: 1, fields: {
      pieces: { since: 1, of: "piece", needed: true },
      mono: { since: 1 },
      wrap: { since: 1 },
      mark: { since: 1, word: "marks" },
      tone: { since: 1, word: "tones" },
      colour: { since: 1 },
    } },
    pairs: { since: 1, fields: {
      pairs: { since: 1, of: "pair", needed: true },
      tone: { since: 1, word: "tones" },
    } },
    stat: { since: 1, fields: {
      label: { since: 1, needed: true },
      value: { since: 1, of: "value", needed: true },
      tone: { since: 1, word: "tones" },
    } },
    progress: { since: 1, fields: {
      label: { since: 1, needed: true },
      fraction: { since: 1, needed: true },
      text: { since: 1 },
      tone: { since: 1, word: "tones" },
    } },
    notice: { since: 1, fields: {
      text: { since: 1, needed: true },
      tone: { since: 1, word: "tones" },
    } },
    table: { since: 1, fields: {
      title: { since: 1 },
      columns: { since: 1, needed: true },
      rows: { since: 1, of: "table_row", needed: true },
      sort: { since: 1, of: "sort" },
      empty: { since: 1 },
      id: { since: 1 },
      total: { since: 1 },
      offset: { since: 1 },
      tone: { since: 1, word: "tones" },
    } },
    section: { since: 1, fields: {
      title: { since: 1, needed: true },
      parts: { since: 1, of: "part", needed: true },
      folded: { since: 1 },
      tone: { since: 1, word: "tones" },
    } },
    chart: { since: 1, fields: {
      title: { since: 1 },
      kind: { since: 1, word: "chart_kinds" },
      unit: { since: 1 },
      series: { since: 1, of: "series", needed: true },
      band: { since: 1, of: "band" },
      references: { since: 1, of: "reference" },
      ranges: { since: 1, of: "range" },
      range: { since: 1 },
      end: { since: 1 },
      empty: { since: 1 },
      clip: { since: 1, of: "clip" },
      tone: { since: 1, word: "tones" },
    } },
    chips: { since: 1, fields: {
      choices: { since: 1, of: "choice", needed: true },
      chosen: { since: 1 },
      tone: { since: 1, word: "tones" },
    } },
    input: { since: 1, fields: {
      id: { since: 1, needed: true },
      button: { since: 1, needed: true },
      placeholder: { since: 1 },
      value: { since: 1 },
      tone: { since: 1, word: "tones" },
    } },
  },
  shapes: {
    outline: { since: 1, fields: {
      x: { since: 1, needed: true },
      y: { since: 1, needed: true },
      width: { since: 1, needed: true },
      height: { since: 1, needed: true },
      tone: { since: 1, word: "tones" },
      thickness: { since: 1 },
      colour: { since: 1 },
      follows: { since: 1, of: "follows" },
    } },
    label: { since: 1, fields: {
      x: { since: 1, needed: true },
      y: { since: 1, needed: true },
      text: { since: 1, needed: true },
      tone: { since: 1, word: "tones" },
      strength: { since: 1 },
      mark: { since: 1, word: "marks" },
      style: { since: 1, word: "label_styles" },
      size: { since: 1 },
      anchor: { since: 1, word: "anchors" },
      colour: { since: 1 },
      background: { since: 1 },
      follows: { since: 1, of: "follows" },
    } },
    line: { since: 1, fields: {
      x1: { since: 1, needed: true },
      y1: { since: 1, needed: true },
      x2: { since: 1, needed: true },
      y2: { since: 1, needed: true },
      tone: { since: 1, word: "tones" },
      thickness: { since: 1 },
      colour: { since: 1 },
      follows: { since: 1, of: "follows" },
    } },
  },
  objects: {
    value: { since: 1, fields: {
      text: { since: 1, needed: true },
      number: { since: 1, needed: true },
      price: { since: 1, needed: true },
      price_range: { since: 1, needed: true },
      time: { since: 1, needed: true },
      button: { since: 1, of: "button", needed: true },
      decimals: { since: 1 },
      approx: { since: 1 },
      time_form: { since: 1, word: "time_forms" },
      spark: { since: 1 },
      unit: { since: 1 },
      note: { since: 1 },
      tone: { since: 1, word: "tones" },
      strength: { since: 1 },
      mark: { since: 1, word: "marks" },
      chip: { since: 1 },
      hint: { since: 1 },
      item: { since: 1 },
    } },
    button: { since: 1, fields: {
      text: { since: 1, needed: true },
      id: { since: 1, needed: true },
    } },
    piece: { since: 1, either: ["text_piece", "button_piece"] },
    text_piece: { since: 1, fields: {
      text: { since: 1, needed: true },
    } },
    button_piece: { since: 1, fields: {
      button: { since: 1, needed: true },
      id: { since: 1, needed: true },
    } },
    pair: { since: 1, fields: {
      label: { since: 1, needed: true },
      value: { since: 1, of: "value", needed: true },
    } },
    table_row: { since: 1, fields: {
      cells: { since: 1, of: "value", needed: true },
      id: { since: 1 },
      detail: { since: 1, of: "part" },
      tone: { since: 1, word: "tones" },
    } },
    sort: { since: 1, fields: {
      column: { since: 1, needed: true },
      descending: { since: 1 },
    } },
    series: { since: 1, fields: {
      name: { since: 1, needed: true },
      points: { since: 1, needed: true },
      style: { since: 1, word: "series_styles" },
      tone: { since: 1, word: "tones" },
      mark: { since: 1, word: "marks" },
    } },
    point: { since: 1 },
    band: { since: 1, fields: {
      name: { since: 1, needed: true },
      points: { since: 1, needed: true },
    } },
    band_point: { since: 1 },
    reference: { since: 1, fields: {
      name: { since: 1, needed: true },
      value: { since: 1, needed: true },
      tone: { since: 1, word: "tones" },
    } },
    range: { since: 1, fields: {
      text: { since: 1, needed: true },
      seconds: { since: 1, needed: true },
    } },
    clip: { since: 1, fields: {
      low: { since: 1 },
      high: { since: 1 },
    } },
    choice: { since: 1, fields: {
      id: { since: 1, needed: true },
      text: { since: 1, needed: true },
      count: { since: 1 },
    } },
    follows: { since: 1, either: ["follows_row", "follows_description"] },
    follows_row: { since: 1, fields: {
      panel: { since: 1, needed: true },
      row: { since: 1, needed: true },
      read_at: { since: 1, needed: true },
    } },
    follows_description: { since: 1, fields: {
      panel: { since: 1, needed: true },
      read_at: { since: 1, needed: true },
    } },
  },
  instead: {"type": "notice", "text": "Needs a newer overlay", "tone": "unknown"},
};
