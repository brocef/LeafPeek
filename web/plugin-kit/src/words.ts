// What the kit's errors say of a wrong input: its kind and the right words, never the thing itself. It may be another player's name, and errors go into the log (docs/plugins.md, "What a log may keep").

export function kindOf(value: unknown): string {
  if (value === null) return "null";
  if (Array.isArray(value)) return "a list";
  if (typeof value === "number" && !Number.isFinite(value)) return String(value);
  return { boolean: "true or false", object: "an object", string: "a text", number: "a number", function: "a function", undefined: "undefined" }[typeof value as string] ?? `a ${typeof value}`;
}

/** How many letters have to be put in, taken out, changed or turned round to make one of the other. */
function apart(one: string, other: string): number {
  let [older, before]: number[][] = [[], Array.from({ length: other.length + 1 }, (_, at) => at)];
  for (let row = 1; row <= one.length; row += 1) {
    const now = [row];
    for (let at = 1; at <= other.length; at += 1) {
      const same = one[row - 1] === other[at - 1];
      now[at] = Math.min(before[at] + 1, now[at - 1] + 1, before[at - 1] + (same ? 0 : 1));
      if (row > 1 && at > 1 && one[row - 1] === other[at - 2] && one[row - 2] === other[at - 1]) now[at] = Math.min(now[at], older[at - 2] + 1);
    }
    [older, before] = [before, now];
  }
  return before[other.length];
}

/** The known name that this one most likely is, or undefined. */
export function nearest(name: string, known: readonly string[]): string | undefined {
  const [first] = known.map((one): [string, number] => [one, apart(name.toLowerCase(), one.toLowerCase())]).sort(([, one], [, other]) => one - other);
  return first && first[1] <= Math.min(3, Math.max(1, Math.floor(name.length / 3))) ? first[0] : undefined;
}

/**
 * That there is nothing of this name. The name itself can be another player's, and this goes into the log: so only the known name that is nearest is said. With `toDeveloper`, for what is wrong in a test or a manifest and
 * reaches no player's log, it is said too.
 */
export function noSuch(what: string, name: unknown, known: readonly string[], toDeveloper = false): string {
  const near = typeof name === "string" ? nearest(name, known) : undefined;
  if (near === undefined) return `there is no ${what} of this name. ${known.length > 0 ? `There are ${known.join(", ")}` : "There are none"}`;
  return toDeveloper ? `there is no ${what} "${String(name)}". Did you mean "${near}"?` : `there is no such ${what}; did you mean "${near}"?`;
}

export function aText(value: unknown, place: string): string {
  if (typeof value !== "string") throw new TypeError(`${place} has to be a text, and not ${kindOf(value)}`);
  return value;
}

export function aNumber(value: unknown, place: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) throw new TypeError(`${place} has to be a number, and not ${kindOf(value)}`);
  return value;
}

export function aWhole(value: unknown, place: string, least = -Infinity): number {
  if (!Number.isInteger(aNumber(value, place)) || (value as number) < least) throw new TypeError(`${place} has to be a whole number${least === -Infinity ? "" : ` from ${least} on`}`);
  return value as number;
}

export function aList(value: unknown, place: string): readonly unknown[] {
  if (!Array.isArray(value)) throw new TypeError(`${place} has to be a list, and not ${kindOf(value)}`);
  return value;
}

/** One of these words. */
export function oneOf(value: unknown, words: readonly string[], place: string): string {
  if (typeof value !== "string" || !words.includes(value)) throw new TypeError(`${place} has to be one of ${words.map((word) => `"${word}"`).join(", ")}${typeof value === "string" ? "" : `, and not ${kindOf(value)}`}`);
  return value;
}

/** An object with none but these fields, such as `{ minutes: 10 }`. `example` shows it. */
export function options(value: unknown, known: readonly string[], place: string, example: string): void {
  if (typeof value !== "object" || value === null || Array.isArray(value)) throw new TypeError(`${place} takes an object, ${example}, and not ${kindOf(value)}`);
  for (const name of Object.keys(value)) if (!known.includes(name)) throw new TypeError(`${place}: ${noSuch("field", name, known)}`);
}
