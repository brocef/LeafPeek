// Two readers never hold the same part of a browser's storage (web/library/src/reader/hold.ts), also when one takes it from the other: asked of a real browser. No LeafPeek runs here, and no picture is read.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { BUILT, filesOf, folderFor, noBrowser, noLibrary, pageWith, played, scripts } from "./page.mjs";
import { noVersion04, version04 } from "./version-04.mjs";

const skip = noBrowser() || noLibrary();
const LIBRARY = filesOf("lib/", join(BUILT, "reader")); // all: one that another loads and is not there leaves the page waiting
const CLOCKS = 1; // millisecond: each worker's clock is rounded by itself

test("of two readers one gets the part, and the other is told", { skip }, async (t) => {
  // 20 pairs that ask in the same moment, each for a part of its own; and a reader that takes the place of one that was ended while it hung
  const seen = await played(t, { "index.html": pageWith("/hold.js"), ...scripts("hold.js", "hold-worker.js"), ...LIBRARY }, folderFor(t));
  const one = { before: false, during: { first: ["mine"], second: ["elsewhere"], held: true, free: false, heard: 1 }, after: ["elsewhere", "mine"] };
  assert.deepEqual(seen.races, Array(20).fill(one));
  assert.deepEqual(seen.hang, ["mine"]); // it had to wait for the browser, and never said that another tab has it
});

test("a part goes from one to the next with all that was saved, and no two have it at once", { skip }, async (t) => {
  // 20 rounds: two ask for the part of one that saves without a pause, and the one that gets it is killed while it saves
  const rounds = await played(t, { "index.html": pageWith("/takes.js"), ...scripts("takes.js", "takes-worker.js"), ...LIBRARY }, folderFor(t));
  assert.equal(rounds.length, 20);
  const of = (notes, what, key) => notes.filter((note) => note.what === what).map((note) => note[key]);
  for (const [first, winner, loser, last] of rounds) {
    assert.deepEqual(loser.map(({ what }) => what), ["elsewhere"]);
    assert.deepEqual([first.at(-1).what, winner.at(-1).what], ["frees", "saves"]); // one let go by itself, and one was killed
    for (const [before, after] of [[first, winner], [winner, last]]) {
      assert.ok(after[0].what === "got" && before.at(-1).at <= after[0].at + CLOCKS); // each save of the one before had begun and ended by then
      const begins = of(before, "saves", "at"), ends = of(before, "saved", "at");
      assert.ok(ends.length && ends.every((end, n) => end - begins[n] > CLOCKS)); // so no save could overlap unseen
      assert.ok(Math.max(...of(before, "saved", "number")) <= after[1].number, "a save that was confirmed is lost");
      // The first let go by itself. The one that is killed can have saved more than it noted: its last notes go with it when the page is slow
      if (before === first) assert.ok(after[1].number <= Math.max(...of(before, "saves", "number")));
    }
    assert.equal(winner[1].number, first.at(-2).number);
  }
});

test("a file in parts goes from tab to tab, and a tab of version 0.4 hands its data on and later says that they are newer", { skip: skip || noVersion04() }, async (t) => {
  // No LeafPeek: tab-worker.js has the lock, the saving and the store of the reader, today's or those of version 0.4, over files in its memory
  const seen = await played(t, { "index.html": pageWith("/tabs.js"), ...scripts("tabs.js", "tab-worker.js", "states.js"), ...LIBRARY, ...version04() }, folderFor(t));
  const both = (number, large = []) => Array(2).fill({ number, wrong: [], large });
  assert.deepEqual(seen, {
    "version 0.4 saved": both(1, ["folder/goes", "plugin-data/scans.sqlite3"]),
    "today's has the same": "holds []",
    "today's saved": both(2),
    "the next tab has its last change": "holds []",
    "and both copies too": both(3),
    "version 0.4 asks again": "newer null",
    "and has changed nothing": both(4),
    "and says at the end": "off null",
    "and still has changed nothing": both(4),
  });
});
