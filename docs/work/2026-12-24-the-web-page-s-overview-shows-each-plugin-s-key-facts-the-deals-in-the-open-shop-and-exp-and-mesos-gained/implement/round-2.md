# Implement round 2

Branch `cards-next`, not pushed: main and `now-leftovers` (round 12 of "What is read") merged into the cards, and the mends of a review. Nothing changed in `leafpeek/platform/`, in the packages or in the share kit.

## The merge with "What is read"

- **What is kept while a picture is missing** lives in `Overview` now, once for the line beside the heading and for the card "What is read". The line would have blinked at each missed picture.
- Everywhere else both sides stand as they were. The local app was built anew.

## Mends

- **A minimised or closed game:** the rates and the time to the next level are those of the moment at which the game went away, on the card and on the overlay's panel. They sank to 0 before, while the session's time stood still.
  The card's numbers are made anew when the game goes away and when it is back.
- **A long error:** the kit cuts the text of an error that it shows to 500 letters, for the panel, the plugin's page and the card. The host refused the whole drawing before. A path that the cut goes through is left out, since the host
  would not know half a folder's name and so would not hide it. The log has the whole error.
- **A plugin that is turned off and on again** is back in its card's place at once, before it has drawn. The Debugger, which gives no card, never stands there. The test that expected the old way, and the spec's sentence, are changed.
- **Two rules have a test now:** the numbers per hour are made anew every 10 seconds, and the average leaves out minimised time.
- **The rate after a break** (criterion 12) already fitted main's `RateTracker`: nothing to do.
- **A crash moved the other card** at 1,000 and 700 pixels, since a card without a drawing was 165 pixels lower. Every card of the first group now has the least height itself, with a problem or without a drawing too.
  A test in the browser measures it after a crash of either or both, and after LeafPeek was started again while the page is open. The cards' order in that last case has a test too.

## Tests

- **Seen failing:** each new test for a mend, without it. The two for rules that held already were tried with 11 seconds, and with an average that counts the minimised time.
- **Near Python tests,** with four workers: 5,045 passed, none skipped, `tests/test_reader_in_browser.py` and `tests/test_overview_in_browser.py` among them. Their timing tests in one process: 125 passed. The full suite was not run.
- **After the last mend, of the cards' height,** the tests of the cards, the host, the built app and the page in a browser ran again: 253 passed, none skipped.
- **Node,** after it too: `npm test` in the root 1,016 and 14 passed, `npm run check:next` built. In `official-web-app`, after `npm run library`: `npm test` 747 passed, with the typecheck, which covers `test/browser/share.test.ts` and `test/real-reader.ts`.
- `check-rules leafpeek/` finds nothing, and `tcw validate` reports 0 errors and 0 warnings.
- **Not run:** `npm run test:full` in `official-web-app`, and anything on Windows. The README's picture was not made again, since the page looks the same in it.

## Left as it is

- An error's text with half a letter in it (a lone surrogate, as in a file name that is not valid text) still makes the host refuse the drawing.
