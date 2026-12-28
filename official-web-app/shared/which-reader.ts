// Which of LeafPeek's two readers this app gives players: the one in Rust, or the one in Python that it has had from the beginning. For a page the two are the same: they get and say the same messages, and each opens what the
// other kept in the player's browser (test/browser/share.test.ts). So the way there and the way back are this one word, and then `npm run site -- deploy` (docs/official-site.md, "The switch to the reader in Rust, and the way back").

export type Which = "rust" | "python";

/** **Only the owner decides that this word changes.** It stays "python" while LeafPeek in Rust joins `main` before 0.4.0, so that a deployment from there switches no player. It becomes "rust" in the step of the switch that the owner
 * approves for that (B5 of the switch's spec), in a commit of its own, right before the site is brought online with it. To go back, it becomes "python" again. `npm run test:other-reader` runs the tests with the other word. */
export const READER: Which = "python";

/** What follows from the choice. */
type Facts = {
  /** The repository's own tool that makes its files, in `tools/`: that of the reader in Rust runs in Node, and that of the one in Python in Python. */
  tool: string;
  /** What the page says of the first visit: megabytes that a player's browser then loads. How well a site compresses differs, so it is a little more than the best (docs/development.md, "What a player's browser loads"). */
  megabytes: number;
};
export const FACTS: Record<Which, Facts> = {
  rust: { tool: "build-reader.mjs", megabytes: 3 },
  python: { tool: "build_reader.py", megabytes: 20 },
};
