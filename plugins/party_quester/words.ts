// Texts, as Party Quester writes and reads them.

/** The whole number that somebody typed: one to six digits, with a comma before the last three or without, and nothing else but blanks around it. Otherwise null. */
export function typed(text: string): number | null {
  const [, digits] = /^[ \t\n\r\v\f]*(\d{1,3},\d{3}|\d{1,6})[ \t\n\r\v\f]*$/.exec(text) ?? [];
  return digits === undefined ? null : Number(digits.replace(",", ""));
}

/** How long ago that was. */
export function ago(seconds: number): string {
  if (seconds < 1) return "just now";
  return seconds < 60 ? `${Math.floor(seconds)} s ago` : `${(seconds - (seconds % 60)) / 60} min ago`;
}
