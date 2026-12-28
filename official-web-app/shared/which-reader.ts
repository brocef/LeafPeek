// Which of LeafPeek's two readers this app gives players: the one in Rust, or the one in Python that it had until LeafPeek 0.3. For a page the two are the same: they get and say the same messages, and each opens what the
// other kept in the player's browser (test/browser/kept-from-python.test.ts). So the way back is this one word, and then `npm run site -- deploy` (docs/official-site.md, "Going back to the reader in Python").

export type Which = "rust" | "python";

export const READER: Which = "rust";

/** What follows from the choice. */
type Facts = {
  /** What `tools/build_reader.py` is told besides the folder. */
  options: string[];
  /** What the page says of the first visit: megabytes that a player's browser then loads. How well a site compresses differs, so it is a little more than the best (docs/development.md, "What a player's browser loads"). */
  megabytes: number;
};
export const FACTS: Record<Which, Facts> = {
  rust: { options: ["--rust"], megabytes: 3 },
  python: { options: [], megabytes: 20 },
};
