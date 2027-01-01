// Values as the Debugger writes them. Its texts are older than the plugin kit: they are those of Python, so that nothing that is known is None, and a yes is True.

/** A field, or null where the value has none: a part of a state that an older LeafPeek wrote can lack it. */
export function field<T extends object, Name extends keyof T>(value: T | null | undefined, name: Name): T[Name] | null {
  return value && Object.hasOwn(value, name) ? value[name] ?? null : null;
}

/** Whether there is something in it: not null, false, 0, or an empty text, list or object. */
export function filled(value: unknown): boolean {
  if (typeof value !== "object" || value === null) return Boolean(value);
  return (Array.isArray(value) ? value : Object.keys(value)).length > 0;
}

/** A text as it stands inside of a list. Of the letters that cannot be seen only these three can come: LeafPeek reads no others. */
function quoted(text: string): string {
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  const letters = text.replace(/[\\\n\r\t]/g, (letter) => ({ "\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t" })[letter] ?? letter);
  return quote + (quote === "'" ? letters.replaceAll("'", "\\'") : letters) + quote;
}

const inside = (value: unknown): string => (typeof value === "string" ? quoted(value) : shown(value));

/** Any value. A number of less than 0.0001 would be written in another way than in the old texts, but the game shows two digits after the point at most. */
export function shown(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (typeof value === "boolean") return value ? "True" : "False";
  if (Array.isArray(value)) return `[${value.map(inside).join(", ")}]`;
  if (typeof value === "object") return `{${Object.entries(value).map(([name, one]) => `${quoted(name)}: ${inside(one)}`).join(", ")}}`;
  return String(value);
}

/** The value, or "?" where there is nothing in it. */
export const either = (value: unknown): string => (filled(value) ? shown(value) : "?");

/** With a comma after each thousand. */
export function grouped(value: unknown): string {
  const text = shown(value);
  const sign = text.startsWith("-") ? "-" : "";
  const digits = text.slice(sign.length);
  return sign + [...digits].map((digit, at) => (at > 0 && (digits.length - at) % 3 === 0 ? `,${digit}` : digit)).join("");
}

/** With its sign. */
export function signed(value: unknown): string {
  const text = shown(value);
  return text.startsWith("-") ? text : `+${text}`;
}

/** With so many digits after the point. What lies exactly in the middle goes to the even digit: 0.5 is 0 and 1.5 is 2. */
export function fixed(number: number, digits = 0): string {
  const up = number.toFixed(digits);
  // No fraction of a computer's ends in a 5 right after these digits but one that is exactly in the middle
  const [whole, rest = ""] = Math.abs(number).toFixed(digits + 30).split(".");
  const middle = /^50*$/.test(rest.slice(digits));
  const last = digits === 0 ? whole.at(-1) : rest[digits - 1];
  if (!middle || Number(last) % 2 === 1) return up;
  return `${number < 0 ? "-" : ""}${whole}${digits > 0 ? `.${rest.slice(0, digits)}` : ""}`;
}

/** A number that has a fraction in LeafPeek, also where it is whole now: JavaScript cannot tell 100.0 from 100. */
export const fraction = (number: unknown): string => (Number.isInteger(number) ? `${String(number)}.0` : shown(number));

/** How long ago that was. */
export const age = (now: number, readAt: number): string => `${fixed(Math.max(now - readAt, 0))} s ago`;

/** "a", "a and b", "a, b and c". */
export const listed = (words: readonly string[]): string => (words.length > 1 ? `${words.slice(0, -1).join(", ")} and ${words.at(-1)}` : words.join(""));

/** How many letters a text has. An emoji is one. */
export function lettersIn(text: string): number {
  let many = 0;
  for (const _ of text) many += 1;
  return many;
}

/** The first letters of a text. */
export const start = (text: string, longest: number): string => (text.length <= longest ? text : [...text].slice(0, longest).join(""));

/** The text with no more letters than that, the last of which then says that it was longer. */
export const cut = (text: string, longest: number): string => (text.length <= longest || lettersIn(text) <= longest ? text : `${start(text, longest - 1)}…`);
