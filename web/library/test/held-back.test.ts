// What a player reads when something of LeafPeek's gets no more room in the browser: what is full, what still works, and what they can do. No numbers and no blame.
import { expect, it } from "vitest";
import { heldBackWords } from "../src/read/held-back.js";

it("names each thing that is full, and says once, at the end, that everything else is saved", () => {
  const all = [{ what: "databases", plugin: "market_analyzer" }, { what: "databases", plugin: null }, { what: "pictures", plugin: null }, { what: "from files", plugin: "kill_counter" }] as const;
  const words = heldBackWords(all);
  expect(words.map((text) => text.split(/(?<=\.) /)[0])).toEqual([
    "The Market Analyzer's records are full and get no new ones.", "LeafPeek's records are full and get no new ones.",
    "LeafPeek has no room for new small pictures of items, so it may not know some items again.", "Kill Counter has no room for more.",
  ]);
  expect(words.map((text) => / Everything else is saved\.$/.test(text))).toEqual([false, false, false, true]);
  expect(words.join(" ").match(/else is saved/g)).toHaveLength(1);
  for (const one of all) expect(heldBackWords([one]).join()).toMatch(/ Everything else is saved\.$/);
  expect(words.join()).not.toMatch(/\d/);
  expect(heldBackWords([])).toEqual([]);
});

it("uses the title that the page knows, and says where the button is on a page that has one", () => {
  expect(heldBackWords([{ what: "from files", plugin: "a" }], () => "My Counter", "Here.")[0]).toMatch(/^My Counter has no room((?!Here).)*$/);
  expect(heldBackWords([{ what: "databases", plugin: "a" }], undefined, "Here.")[0]).toMatch(/settings and sessions too\. Here\. Everything else is saved\.$/);
});
