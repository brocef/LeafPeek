# Implement round 1

Branch `last-price`, worktree `.claude/worktrees/last-price`, from origin/main at 8f50145e. Not merged with `player-shop-browser`. Nothing changed in `leafpeek/platform/`, the dependencies, `web/` at the repository's top, or what the store
keeps.

## What was done

- **The rule:** `Store.own_listings` gives the rows of the newest record of the player's own shop that lists an item, and `prices.own_last` the last price from them. What may be equipment gets none.
- **The page:** a box "Your last price" above the six boxes, with the price, the bundle, the age and the date, or why there is no price.
- **The game:** beside a row of another player's shop, after the percent or in its place. When room is short the age goes first, then the own price.
- **The setting:** `show_own_prices`, on at the start. With `show_deals` off, the own prices stay, and the panel names the shop without counting deals.
- **In `main.py`** nothing in `step` or `_verdict` was touched, as agreed with the branch `player-shop-browser`.

## Tests

- **Before the code,** 31 of the 33 new tests failed. The other two check what must not be drawn or change (rows that get no own price, the count of deals).
- **Broken on purpose, 17 rules one at a time:** 16 made at least one test fail, among them the two that the tests passing at first are about. The 17th, equipment known only by the stored category, broke none, because that test stored both
  categories for each name. The test now stores one at a time, and fails without the rule.
- **Now:** 1046 passed, 0 failed, in one process: the Market Analyzer, its deals, overlay, hover, verdict, scrolling and price command, the game tables, the player shop's capital I, plugins, settings and their window, the look and the web page.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings. The full suite was not run; the orchestrator runs it.

## Looked at

- **The label,** worked out by the plugin for an invented shop and drawn by the Mac overlay's own code, at the usual text size and at the largest (2.5). Nothing is cut off, and the percents are the same shapes as with the setting off. At
  2.5 a price of 1,050 fits after the percent without its age; 900-1,200 and 1,300,000 do not, and are left out.
- **The page,** with made data in frames sandboxed as LeafPeek's, in the Claude Chrome profile without a window: one price, two prices, equipment, and an item never listed. Nothing is cut off. The chart and the other boxes are as before.
- **Copies of the owner's two databases:** opened for reading only, the file is the same to the last byte; opened as usual, all tables, rows and indexes are the same. The answers: Mokbi Throwing Stars 429, and the two pieces of equipment
  without a price.

## Records and documents

- `plugins/market-analyzer`: its description and gaps. The branch `player-shop-browser` changes the same record, so whoever merges second joins the two.
- `docs/design.md`, `docs/plugins.md`, the Market Analyzer's part of `README.md`, and a release note.

## What the plan or spec got wrong

- **Small prices.** The first spec did not say how a price below 1 is shown; rounded, 45 for 100 would have read 0. It now keeps two decimals below 100. The page's other numbers are still rounded to whole mesos.
- **The list of who reads the look.** `tests/test_look.py` names every file that takes colours from `leafpeek.look`. The plan missed it. The Market Analyzer is the first plugin on that list.
- **The settings' test** in `tests/test_market_deals.py` names every setting, so it changed too.

## Not checked

- The running game, and the Windows overlay's drawing of the label.
- The pictures of the owner's own shop on the Windows computer.
- The QA plan is in the spec and not posted as a comment, since this run's rules leave comments to the orchestrator.
