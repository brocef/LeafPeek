// Errors in a plugin's own code: what its log and its panel say of them. As rust/plugin/src/errors.rs does it.
import type { Part } from "./elements.js";
import { SILENT, cut, textOr, traceOf } from "./in-words.js";
import { LIMITS } from "./limits.js";

/** Seconds between two lines that count the same error again. */
const AGAIN_EVERY = 60;

function said(error: unknown): string {
  return textOr(() => (error instanceof Error ? `${error.name}: ${cut(String(error.message))}` : `Error: ${String(error)}`), `Error: ${SILENT}`);
}

/** The error in the place of what could not be drawn. LeafPeek refuses a longer text, and the log has all of it. */
export function errorRow(error: unknown): Part {
  let text = said(error);
  if ([...text].length > LIMITS.one_text) {
    text = [...text].slice(0, LIMITS.one_text - 1).join("");
    // LeafPeek takes the player's folders out of a text, and could not tell half of one
    text = `${text.replace(/\S*[\\/]\S*$/, "")}…`;
  }
  return { type: "row", pieces: [{ text }], wrap: true, tone: "bad" };
}

/** Writes the errors of one function into the plugin's log, each once. The same one again only adds to a count, which is told once a minute, before another error, and at the end. */
class ErrorsOf {
  #last = "";
  #again = 0;
  #saidAt = 0;

  constructor(private readonly from: string, private readonly log: (line: string) => void, private readonly seconds: () => number) {}

  met(error: unknown): void {
    const text = said(error);
    // Some browsers begin the stack with the error's text and some do not
    const stack = textOr(() => (error instanceof Error ? traceOf(error) : ""), "");
    const calls = stack.startsWith(text) ? stack.slice(text.length) : `\n${stack}`;
    // By its text and the line of code that it comes from: two lines can fail with the same words
    const key = `${text}\n${calls.split("\n").find((line) => /:\d+:\d+/.test(line)) ?? ""}`;
    if (key === this.#last) {
      this.#again += 1;
      if (this.seconds() - this.#saidAt >= AGAIN_EVERY) this.flush();
      return;
    }
    this.flush();
    this.#last = key;
    this.#saidAt = this.seconds();
    for (const line of (text + calls).split("\n")) if (line) this.log(line);
  }

  flush(): void {
    if (this.#again === 0) return;
    this.log(`the same error again, ${this.#again} times, in ${this.from}`);
    this.#again = 0;
    this.#saidAt = this.seconds();
  }
}

/** The errors of a whole plugin. Each function has a memory of its own, so that two that both fail are each written once, and not in turn at every drawing. */
export class Errors {
  readonly #all = new Map<string, ErrorsOf>();

  constructor(private readonly log: (line: string) => void, private readonly seconds: () => number) {}

  /** `from`: the function, in words for the log. */
  met(from: string, error: unknown): void {
    let its = this.#all.get(from);
    if (!its) this.#all.set(from, (its = new ErrorsOf(from, this.log, this.seconds)));
    its.met(error);
  }

  flush(): void {
    for (const its of this.#all.values()) its.flush();
  }
}
