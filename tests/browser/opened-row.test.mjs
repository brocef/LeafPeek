// What an opened row of a table shows fits the part of the table in view, measured in a real browser: LeafPeek's built page shows one drawing of the Market Analyzer's page (tests/data/market-page.json, all made up), and a page of
// the test's own (tests/opened_row_page/) opens a row in it. Follows tests/test_opened_row_in_browser.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TESTS, noBrowser } from "./page.mjs";
import { measuring, plugin, view } from "./shown-page.mjs";

const WIDTHS = [360, 700, 1280];
const PADDING = 12; // of the opened row's cell, on each side
const DRAWN = JSON.parse(readFileSync(join(TESTS, "data", "market-page.json"), "utf8"))["equipment is opened"];

/** The room left and right of every part, at both ends of the scroll, to the nearest pixel. */
function beside(ends) {
  assert.ok(ends.length && ends.every((parts) => parts.length), "nothing is shown under the row");
  return [...new Set(ends.flat(2).map(Math.round))];
}

test("an opened row", { skip: noBrowser() }, async (t) => {
  const page = await measuring(t, "opened_row_page", { widths: WIDTHS, route: "#/plugin/market_analyzer" }, { ...view(0, null, null), plugins: [plugin("market_analyzer", "Market Analyzer", true, { web_panel: DRAWN })] });
  const measured = await page.next();
  for (const width of WIDTHS) {
    const found = measured.get(width), alone = found.alone;
    await t.test(`what it shows is in view at both ends of the scroll, ${width} wide`, () => {
      assert.equal(found.whole > found.view, width < 1280); // the table is wider than what is in view of it, or the test proves nothing
      assert.deepEqual(beside(found.ends), [PADDING]);
    });
    await t.test(`a table in a place as wide as its content keeps a width when a row is opened, ${width} wide`, () => {
      // As in a page of a developer's own. Without a width the row could not be clicked again
      assert.ok(alone.shut > 0 && alone.open >= Math.min(alone.shut, 256), JSON.stringify(alone));
      assert.deepEqual(beside(alone.ends), [PADDING]);
    });
  }
});
