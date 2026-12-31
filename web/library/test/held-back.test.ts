// What a player reads when something of LeafPeek's gets no more room in the browser: what is full, what still works, and what they can do. No numbers and no blame.
import { expect, it } from "vitest";
import { heldBackWords } from "../src/read/held-back.js";

it("names each thing that is full, and says that everything else is saved", () => {
  const all = [{ what: "databases", plugin: "market_analyzer" }, { what: "databases", plugin: null }, { what: "pictures", plugin: null }, { what: "from files", plugin: "kill_counter" }] as const;
  const words = heldBackWords(all);
  expect(words.map((text) => text.split(/(?<=\.) /)[0])).toEqual([
    "The Market Analyzer's records are full and get no new ones.", "LeafPeek's largest files are full and take in nothing new.",
    "LeafPeek has no room for new small pictures of items, so it may not know some items again.", "Kill Counter has no room for more.",
  ]);
  for (const text of words) {
    expect(text).toMatch(/everything else is saved\./i);
    expect(text).not.toMatch(/\d/);
  }
  expect(heldBackWords([])).toEqual([]);
});

it("uses the title that the page knows", () => {
  expect(heldBackWords([{ what: "from files", plugin: "a" }], () => "My Counter")[0]).toMatch(/^My Counter has no room/);
});
