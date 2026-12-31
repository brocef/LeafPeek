// How much of what a plugin says is copied into LeafPeek's program between two of its steps. The copy is what costs time: 2,000 texts of 20,000 Korean letters, as many as a plugin gets through before it is ended, are 120 MB. And
// LeafPeek itself looks only into the newest drawing, and reads a limited part of the log.

/** Letters of one plugin between two steps. An honest plugin draws once for a step and once for a click, and no drawing that is taken comes near a million letters. */
export const BETWEEN_STEPS = 8_000_000;
/** How a line of a plugin's log begins, by these very letters. LeafPeek takes all else for a drawing. */
const LINE = '{"type":"log",';
/** In the place of each line beyond that. LeafPeek counts it among those that it leaves out, or writes it. */
export const LEFT_OUT = `${LINE}"line":"(a line that came with too much else)"}`;
/** Texts up to so many letters always go through, such as the word that it has ended. */
const SHORT = 1000;

/** What one plugin says. */
export class BetweenSteps {
  #letters = 0;
  #newest: string | null = null;

  /** The text to hand over now, or null for a drawing that waits for the next step. A newer one takes its place. */
  takes(text: string): string | null {
    this.#letters += text.length;
    const line = text.startsWith(LINE);
    if (this.#letters <= BETWEEN_STEPS || text.length <= SHORT) {
      if (!line) this.#newest = null; // an older drawing must not come after this one
      return text;
    }
    if (line) return LEFT_OUT;
    this.#newest = text;
    return null;
  }

  /** Whether one waits. The plugin has answered then, though LeafPeek has not heard it yet. */
  get waits(): boolean {
    return this.#newest !== null;
  }

  /** A step begins: the drawing that waited. */
  next(): string | null {
    const newest = this.#newest;
    [this.#letters, this.#newest] = [0, null];
    return newest;
  }
}
