// What a plugin's worker may say, how much and how fast. A plugin can go around the kit and send whatever a browser can send, so two that LeafPeek wrote look at each message, each with an `Allowed` of its
// own: the guard beside the plugin (web/plugin-kit/src/shut-in/guard.ts), and the reader once more (channels.ts). Neither looks into a text; that is the core's work.

/** The first message of a plugin that runs. The guard knows it by these very letters. */
export const READY = '{"type":"ready"}';
/** How the first message of a plugin begins that could not start. It is also its last. */
export const FAILED = '{"type":"failed",';

/** Of one text, in letters as JavaScript counts them. */
export const LONGEST = 1_000_000;
/** Of messages, and of their letters together, in a second, on the average of the seconds below. */
export const MOST = 200, MOST_LETTERS = 4_000_000;
/** Over how many seconds each of the two counts.
 *
 * An honest plugin must not be ended because somebody else stood still: what it said meanwhile waits, and comes all at once. In a hidden page on a busy computer an answer took up to 4.5 s, so 5 s are reckoned with.
 *
 * - What the kit lets out: 100 lines of the log in any second (log.ts), so at most 100 more than 100 a second over any time, and a drawing for each message that LeafPeek sends.
 * - The guard sees in its 10 s what was sent in 15 s: 1,600 lines. Its 2,000 leave 400 drawings, which are 26 a second.
 * - The reader stands still as well, after the guard did. So it sees in its 20 s what was sent in 30 s: 3,100 lines. Its 4,000 leave 900 drawings, which are 30 a second.
 *
 * LeafPeek in a browser looks at the game 5 times a second at most. The letters leave 2.4 million a second for the drawings, beside lines of 2,000 letters each. */
export const GUARD_COUNTS_OVER = 10, READER_COUNTS_OVER = 20;

/** Why a plugin was ended for what it sent. */
export const WHY = [
  "it sent something that is no text", "it handed something along with a message", "it sent a text of more than 1,000,000 letters", "it sent more than 200 messages a second",
  "it sent more than 4,000,000 letters a second", "it sent something before it was ready", "it said twice that it is ready", "its worker broke",
] as const;
export type Why = (typeof WHY)[number];

/** The messages of one plugin from its start on. */
export class Allowed {
  /** `no`: only its first message is taken. `failed`: that said why the plugin could not start, and nothing may follow. */
  ready: "no" | "yes" | "failed" = "no";
  readonly #within: number;
  readonly #now: () => number;
  #recent: { at: number; letters: number }[] = [];
  #letters = 0;

  /** @param seconds over how many seconds the pace is counted
   * @param now a clock in milliseconds that never goes back */
  constructor(seconds: number, now: () => number) {
    this.#within = seconds;
    this.#now = now;
  }

  /** Why the plugin has to end because of this message, or null when it may pass.
   * @param data what came, as the browser copied it: it holds no function and nothing that runs when it is looked at
   * @param ports how many channels were handed along */
  refuses(data: unknown, ports: number): Why | null {
    if (ports > 0) return "it handed something along with a message";
    if (typeof data !== "string") return "it sent something that is no text";
    if (data.length > LONGEST) return "it sent a text of more than 1,000,000 letters";
    const at = this.#now();
    this.#recent.push({ at, letters: data.length });
    this.#letters += data.length;
    while (this.#recent[0]!.at <= at - this.#within * 1000) this.#letters -= this.#recent.shift()!.letters;
    if (this.#recent.length > MOST * this.#within) return "it sent more than 200 messages a second";
    if (this.#letters > MOST_LETTERS * this.#within) return "it sent more than 4,000,000 letters a second";
    if (this.ready === "yes") return data === READY ? "it said twice that it is ready" : null;
    if (this.ready === "failed") return "it sent something before it was ready";
    if (data !== READY && !data.startsWith(FAILED)) return "it sent something before it was ready";
    this.ready = data === READY ? "yes" : "failed";
    return null;
  }
}
