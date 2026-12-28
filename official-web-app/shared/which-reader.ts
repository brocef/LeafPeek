// Which of LeafPeek's two readers this app gives players: the one in Rust, or the one in Python that it has had from the beginning. For a page the two are the same: they get and say the same messages, and each opens what the
// other kept in the player's browser (test/browser/share.test.ts). So the way there and the way back are this one word, and then `npm run site -- deploy` (docs/official-site.md, "The switch to the reader in Rust, and the way back").

export type Which = "rust" | "python";

/** **Only the owner decides that this word changes.** It is "rust" with LeafPeek 0.4.0 (step B5 of the switch's spec), so the next deployment from `main` gives players the reader in Rust: it waits for the owner's yes. To go back, the word
 * becomes "python" again. `npm run test:other-reader` runs the tests with the other word. */
export const READER: Which = "rust";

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
