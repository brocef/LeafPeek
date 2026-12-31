// What a plugin threw or wrote, as text. It can be anything, also something that fails as soon as it is looked at, such as `Object.create(null)`. The kit must never fail over that: LeafPeek would wait for a drawing that
// does not come.

export const SILENT = "something that cannot be made into text";

/** What `words` gives, or `otherwise` when the thing itself fails over being looked at, or gives no text. */
export function textOr(words: () => unknown, otherwise: string = SILENT): string {
  try {
    const text = words();
    return typeof text === "string" ? text : otherwise;
  } catch {
    return otherwise;
  }
}
