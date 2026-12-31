// What a plugin threw or wrote, as text. It can be anything, also something that fails as soon as it is looked at, such as `Object.create(null)`. The kit must never fail over that: LeafPeek would wait for a drawing that
// does not come.

/** Letters of one such text that are looked at. A plugin's own error can hold hundreds of millions, and going through those would hold it up, or fill the memory that all plugins share. */
const MOST = 100_000;

export const SILENT = "something that cannot be made into text";

/** As much of it as is looked at. */
export const cut = (text: string): string => text.slice(0, MOST);

/** Where an error comes from, as the browser has it, or nothing. The browser makes this text only when it is asked for, with the whole message in it once more. So for a message that is cut in any case it is not asked. */
export const traceOf = (error: Error): string => (error.message.length > MOST ? "" : error.stack || "");

/** What `words` gives, or `otherwise` when the thing itself fails over being looked at, or gives no text. No more of it than `MOST`. */
export function textOr(words: () => unknown, otherwise: string = SILENT): string {
  try {
    const text = words();
    return typeof text === "string" ? cut(text) : otherwise;
  } catch {
    return otherwise;
  }
}
