# Implement round 2

Part 2, step 5 of the plan, the web page, done on the Mac on 2026-12-23 on branch `later-visits-page` (worktree `.claude/worktrees/later-visits-page`), from 92c2e0d7. `checks.py`, `later.py` and
`hovers.py` are as round 1 left them. No rejection is answered.

## What was built (bef3fb1c)
- **"Shop open now":** the stats and slots left under the name of each piece that needs a hover, or `not checked` (`_held` in `MA/main.py`).
- **An item's details:** the column "Stats", a line for each checked piece with its slot, one line for the other alike rows, the new sentence, and the table "Sold in the last 7 days".
- **The rule for sold pieces:** `MA/sold.py`, with no database and no drawing. `Store.sold` reads the records for it, and market prices can ask the same.
- **The limits:** `LINES`, 10 and 5, then 5 and 5, then 3 and 3 lines. With names, titles and maps of 60 letters and ten stats, three items open give 23,457, 20,245 and 16,393 letters (the spec: 19,283,
  16,283 and 12,683, with real names); the last is taken then.

## Tests
- `tools/test.py`: 11,698 passed and 156 skipped, then the timing tests, 141 passed and 2 skipped; exit code 0. After it only the capability's Gaps and this file changed.
- The new tests were seen failing first. Then 32 conditions of the new code were taken out, one at a time, and a test failed each time. The first try showed ten that nothing guarded: nine got tests, and one
  could decide nothing and was removed.
- **Looked at** in a browser without a window, through LeafPeek's local page, with made-up shops.

## Measured
A made-up year: 36,500 visits, 368,000 listings, 213,000 checks, a tenth of the visits in the own shop. The time to build the page again after a write, before and after this step, for the most listed equipment:

| The page | Before | After |
|---|---|---|
| nothing opened | 493 ms | 500 ms |
| the item searched | 427 ms | 513 ms |
| and two more rows opened | 444 ms | 566 ms |
| nothing changed since | 0 ms | 0 ms |

`Store.sold` takes 74 ms of it. The half second from before this step grows with the records and is not touched here.

## What the plan or spec got wrong
- **The date of a piece that was sold when it was hovered.** By the text it was the day of the hover, so a piece seen sold ten days ago and hovered today was "sold today". It has the date of the sale whose place it takes.
- **Which sale a piece takes the place of:** also not one as early as the last sight of the piece for sale. Else it hid the sale of an alike piece before it.
- **"A list read to its end" is never certain in a shop of two pages,** nor for a full last page, so a cleared row was never noticed there and the next sale was missed. A list read as far down as any visit before it counts too.
- **`Store.listings` stays as it was.** The usual prices ask it for every item; `Store.checked_listings` is asked for an opened item only.
- **A listing counts alike rows on one page only.** The line `not checked` takes the number from `slots` where that is more.

## Left open
- **`checks.py` has no way to ask which check a row has,** only whether it has one (`state`). `_held` in `MA/main.py` looks for it among all. A method there would be simpler, once the review is done.
- **An open visit is written on its first picture, before its checks are worked out,** and again after 10 seconds. Until then an item's details say `not checked` where "Shop open now" has the stats.
- **A shop that sold every piece of an item** still stands under "Listed now", with its newest visit that had one for sale. That is from before this item, and changing it changes prices.
- For equipment that takes no scrolls the new sentence says "clean and scrolled pieces" too, as the old one did.
- Not tried on real hovers, nor on Windows.

## Records changed
The capability `plugins/market-analyzer` (description and Gaps) and the term `equipment-check`. Documents: `README.md`, `docs/plugins.md`, `docs/compatibility.md`, `docs/design.md`, the release note, spec section 2 and plan step 5.
