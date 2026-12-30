// A plugin's own words, before LeafPeek writes them into a log or shows them.

const ENDS = /[\n\v\f\r\x85\u2028\u2029]/u;
/** What only controls something, and the marks that turn the direction of writing. */
const CONTROLS = /[\p{Cc}\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/gu;

/** The same text on one line. With a line's end a plugin could write a line that looks like LeafPeek's own, and with such a mark words that read otherwise than they are. A space stands for a line's end with what is empty around it,
 * and for a tab; U+FFFD stands for everything else that is taken out. */
export const oneLine = (text: string): string =>
  text.split(ENDS).map((line, at) => (at === 0 ? line.trimEnd() : line.trim())).filter((line, at) => at === 0 || line !== "").join(" ").replaceAll("\t", " ").replace(CONTROLS, "\ufffd");
