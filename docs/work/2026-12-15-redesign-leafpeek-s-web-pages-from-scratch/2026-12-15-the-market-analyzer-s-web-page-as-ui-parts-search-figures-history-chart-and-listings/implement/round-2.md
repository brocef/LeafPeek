# Implement, round 2: steps 5 and 6 of the plan

All steps are built. Branch `market-page`, worktree `.claude/worktrees/market-page`. No rejection is answered: none was made.

## What was done

**Main merged in.** The branch now has `row-values`. The drawings kept in `tests/data/market-drawings.json` were taken anew by main's own code (commit
d706da87, exported to a folder of its own), with four more cases: values off, nothing beside the rows, and a piece whose stats are not read, twice.

**Step 5, the open shop.**
- "Shop open now" is the page's third part. It has its table also while no shop is open, so typed text and open rows stay.
- `_page_shop` gives rows, prices and reasons. The page makes the words.
- `data`, `clicked`, `SEARCH`, `prices.search`, `prices.stream`, `Store.names` and `web/index.html` with its test are gone. Tests that read them ask the page's parts.
- The code that places the labels on the game is as on main.

**Two lines of the panel are kept on the page** (the orchestrator's decision): the verdict in words under the shop's table, and "Can't price …: its stats were not read" as a
problem. Both show while the mouse is on the item.

**Step 6, in a browser.** `tests/data/market-page.json` holds the page after each of seven events. `tests/test_market_page.py` writes and compares it, and
`web/library/test/pages/market-page.test.tsx` draws it.

**The web library's style:** what opens under a row no longer widens the row's table. At 700 pixels an open item had pushed "Deal" out of view.

## Tests

The new tests of step 5 were seen failing before the code. The browser tests passed at once, so rules were broken for them. 22 rules were broken one at a time in the
page and the plugin, and a test noticed each.

Run on the finished code:

- Python, the host, host process, UI parts, web panel, Market Analyzer, kit, web page, built app, hiding, item icons and overlay files: 2,590 passed, 1 skipped; their timing
  tests, in one process: 122 passed, 2 skipped.
- `npm test`: 524 and 6 passed. `npm run check:next`, `check-rules` and `tcw validate`: no faults.
- The full suite was not run, nor anything on Windows.

## Criteria

| | How it is proved |
|---|---|
| 1 | `test_host.py`: `own_page` is false. The folder is gone |
| 2 | `test_market_deals.py`: 21 drawings, the same as main's |
| 3, 4 | round 1's tests |
| 5, 8, 10, 11 | `test_market_page.py`, 10 with all five parts |
| 6 | `test_market_page.py` with six rows, and `test_market_row_values.py` through the plugin |
| 7 | `market-page.test.tsx`, and seen in Chromium with the real plugin |
| 9 | `test_market_page.py`: at most 16,766 of 20,000 letters and 550 of 1,500 entries, with a shop, a verdict, two open rows and a search |
| 12 | measured in headless Chromium at 700 pixels, in six states: the page does not scroll sideways, and Deal ends at 484 of the 647 where its table ends |

About 3,200 letters are left at the worst. The panel and the labels on the game count against them too. To keep that room, item names are cut at 60 letters, not 80. The
item table's longest has 54, and a test says so.

## Size and time

| Records | Drawing | Building |
|---|---|---|
| made up, 71 visits | 14 KB; 24 KB with two items open | 4 ms; 7 ms |
| made up, 3,001 visits in a week | 14 KB; 40 KB with two open | 35 ms; 43 ms |

Measured without an open shop. In the browser a shop showed on the page 64 to 273 ms after it opened.

## What the plan or the spec got wrong, or left out

- **An item opened in the player's own shop** listed other shops' prices in green and red. It has no colour there now.
- **"Usual price" beside "Market value"** can look back over other days. The opened item's figures are therefore titled "The last 7 days, prices for one".
- **The width of an opened row** was not foreseen in criterion 12.
- **What is lost:** the spec's table now names the two lines of the panel as kept.

## Known fault left

When a window is made narrower with an item open, Chromium sometimes leaves a scroll bar out of the row's height, and the bar then lies over the next row's first line until the
row is folded and opened. It was so in 5 of 60 changes of width, and only where scroll bars take up room, as on Windows. Twelve ways of writing the style were measured; each
that lets the inner table scroll had it.

## Records changed

`plugins/market-analyzer`. The other two were changed in round 1. No taxonomy term.
