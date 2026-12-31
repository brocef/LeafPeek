// JSON as Python writes it, which LeafPeek's answer books and its limit for `data` go by.

type Fields = Record<string, unknown>;
export const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);

/** `inLetters`: letters beyond ASCII stand as they are, and not by their numbers. */
export function written(value: unknown, comma: string, colon: string, inLetters = false): string {
  if (Array.isArray(value)) return `[${value.map((one) => written(one, comma, colon, inLetters)).join(comma)}]`;
  if (isFields(value)) return `{${Object.entries(value).map(([name, one]) => written(name, comma, colon, inLetters) + colon + written(one, comma, colon, inLetters)).join(comma)}}`;
  const text = JSON.stringify(value);
  return inLetters ? text : text.replace(/[\u007f-\uffff]/g, (unit) => `\\u${unit.charCodeAt(0).toString(16).padStart(4, "0")}`);
}

/** How many bytes a text has as it is sent, in UTF-8. */
export function bytes(text: string): number {
  let found = 0;
  for (const letter of text) {
    const number = letter.codePointAt(0) ?? 0;
    found += number < 0x80 ? 1 : number < 0x800 ? 2 : number < 0x10000 ? 3 : 4;
  }
  return found;
}
