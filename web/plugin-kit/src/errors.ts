// Errors in a plugin's own code: what its log and its panel say of them. As rust/plugin/src/errors.rs does it.
import type { Part } from "./elements.js";
import { LIMITS } from "./limits.js";

/** Seconds between two lines that count the same error again. */
const AGAIN_EVERY = 60;

function said(error: unknown): string {
  return error instanceof Error ? `${error.name}: ${error.message}` : `Error: ${String(error)}`;
}

/** The error in the place of what could not be drawn. LeafPeek refuses a longer text, and the log has all of it. */
export function errorRow(error: unknown): Part {
  let text = said(error);
  if ([...text].length > LIMITS.longest_text) {
    text = [...text].slice(0, LIMITS.longest_text - 1).join("");
    // LeafPeek takes the player's folders out of a text, and could not tell half of one
    text = `${text.replace(/\S*[\\/]\S*$/, "")}…`;
  }
  return { type: "row", pieces: [{ text }], wrap: true, tone: "bad" };
}

/** Writes errors into the plugin's log, each once. The same one again only adds to a count, which is told once a minute, before another error, and at the end. */
export class Errors {
  #last = "";
  #again = 0;
  #saidAt = 0;

  constructor(private readonly log: (line: string) => void, private readonly seconds: () => number) {}

  met(error: unknown): void {
    const text = said(error);
    if (text === this.#last) {
      this.#again += 1;
      if (this.seconds() - this.#saidAt >= AGAIN_EVERY) this.flush();
      return;
    }
    this.flush();
    this.#last = text;
    this.#saidAt = this.seconds();
    // Some browsers begin the stack with the error's text and some do not
    const stack = error instanceof Error ? (error.stack ?? "") : "";
    for (const line of (stack.startsWith(text) ? stack : `${text}\n${stack}`).split("\n")) if (line) this.log(line);
  }

  flush(): void {
    if (this.#again === 0) return;
    this.log(`the same error again, ${this.#again} times`);
    this.#again = 0;
    this.#saidAt = this.seconds();
  }
}
