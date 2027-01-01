// The Debugger's first answer book, rust/books/debugger.jsonl, is older than the forms in which the plugin kit answers: an outline was a box, a label was a text, both had a colour and no tone, and a line of the
// panel had only its pieces and a colour. This turns an answer back, so that the book can stay as it is. What it does not know it refuses, since a field that is left out here would be looked at by nobody.

type Fields = Record<string, unknown>;

/** The colours that the tones had. */
const COLOURS = new Map<unknown, string>([["good", "#00ff00"], ["bad", "#ff5050"], ["info", "#60c0ff"], ["remembered", "#e080ff"], ["unknown", "#c0c0c0"]]);

/** The old form with the field `when`, which is the same in both, if there is one. */
const withWhen = ({ when }: Fields, old: Fields): Fields => (when === undefined ? old : { ...old, when });

function colourOf({ tone }: Fields): string {
  const colour = COLOURS.get(tone);
  if (colour === undefined) throw new Error(`no old colour for the tone ${JSON.stringify(tone)}`);
  return colour;
}

function only(one: Fields, names: readonly string[]): void {
  for (const name of Object.keys(one)) if (!names.includes(name)) throw new Error(`no old form for the field ${name} of ${JSON.stringify(one)}`);
}

function has(one: Fields, name: string, ...values: unknown[]): void {
  if (!values.includes(one[name])) throw new Error(`no old form for ${name} ${JSON.stringify(one[name])} of ${JSON.stringify(one)}`);
}

function oldShape(one: Fields): Fields {
  has(one, "shape", "outline", "label");
  const { x, y, width, height, text, size } = one;
  if (one.shape === "outline") {
    only(one, ["shape", "x", "y", "width", "height", "tone", "when"]);
    return withWhen(one, { shape: "box", x, y, width, height, colour: colourOf(one) });
  }
  only(one, ["shape", "x", "y", "text", "tone", "size", "mark", "anchor", "when"]);
  has(one, "mark", "none");
  has(one, "anchor", undefined, "top-right");
  return withWhen(one, { shape: "text", x, y, text, colour: colourOf(one), size, right: one.anchor === "top-right" });
}

/** A row that can be longer than a line was a row in the old book too. */
function oldPart(one: Fields): Fields {
  has(one, "type", "row");
  if (one.wrap !== undefined) return one;
  only(one, ["type", "pieces", "tone", "mark", "mono", "when"]);
  has(one, "mark", "none");
  has(one, "mono", true);
  return withWhen(one, { parts: one.pieces, colour: colourOf(one) });
}

/** A whole answer in the old forms. */
export function inOldForms(answer: Fields): Fields {
  only(answer, ["type", "shapes", "panel", "explains", "data"]);
  return { ...answer, shapes: (answer.shapes as Fields[]).map(oldShape), panel: (answer.panel as Fields[]).map(oldPart) };
}
