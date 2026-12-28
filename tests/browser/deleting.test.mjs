// What LeafPeek keeps in a browser can be deleted (web/library/src/reader/store.ts), also while a reader saves or hangs, asked of a real browser. No LeafPeek runs here, and no picture is read.
// Follows tests/test_deleting_in_browser.py.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { BUILT, filesOf, folderFor, noBrowser, noLibrary, pageWith, played, scripts } from "./page.mjs";

test("what is kept can be counted and deleted while others use it", { skip: noBrowser() || noLibrary() }, async (t) => {
  const seen = await played(t, { "index.html": pageWith("/deleting.js"), ...scripts("deleting.js", "deleting-worker.js"), ...filesOf("lib/", join(BUILT, "reader")) }, folderFor(t));
  const had = "leafpeek-had:cut off", copy = "leafpeek:cut off";
  // Nothing says any more that something was deleted
  assert.deepEqual(seen.left, { saved: [[had, copy], [copy]], emptied: [[copy], [copy]], lists: [[0, 0], [0, 0]], only: [[had], []], begins: null, after: [[copy], [copy]] });
  const before = [["both", 7], ["empty", null], ["first only", 7], ["second only", 7]].map(([part, bytes]) => ({ part, bytes })); // two copies count once
  assert.deepEqual(seen.there, { none: [], before, after: [], lost: Array(5).fill("deleted"), names: [["other"], []] });
  assert.deepEqual(seen.saves, { lost: "deleted", after: [] }); // its later saves made no new database
  assert.deepEqual(seen.hangs, { before: false, after: [] }); // it waited, and went on once the reader was ended
});
