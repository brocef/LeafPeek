# Review round 8 (23 December 2026)

## The web page and the sold rule

A review of the code at 6f613a3e. All nine findings were accepted. `MA` stands for `leafpeek/plugins/market_analyzer`; a small letter is a sold piece, `|` a page break.

| Finding | Change |
|---|---|
| **Blocks.** `ABCDEF\|gHIJKL\|`, then `ABCDEF MN`, then all pages: g is two sales. The jump to the end reads as a whole list of two pages | A last page at `7?` clears nothing where a visit shows three pages |
| **Blocks.** A piece hovered when sold that is none of the sales known is counted again once both are in sight | It is a sale of its own, and uses up the next rise, unless rows were cleared in between |
| **Blocks.** A sale on page 2 of the own shop that nobody hovered is lost: only `slots` says it | Shops are found by their sold `slots` too |
| **Blocks.** In an own shop open for 10 hours, a sale that nobody hovered is dated 10 hours early | `Checks.before` sets back each row first seen sold since the next part began. Hovered ones were settled by the code review of the later visits |
| A sold piece hovered later takes the date of a newer sale | Its slot, where certain, says when it sold, while the item's rows stand where they stood |
| Two pieces with the same stats and another number of slots left are one | Slots left tell them apart in `MA/sold.py`, and in `name_of` of `MA/later.py` |
| When lines are cut, the whole page is built up to three times | It is built once, and its tables are cut |
| A piece that sells during a visit is also under "Listed now" | It is left out there |
| The order in which pieces take their sales can leave one unused | The pieces last seen for sale choose first |

**Decided too:** another title or map, or over 7 days without a visit, is another shop, also for what was sold (`same_shop` in `MA/store.py`).

## Otherwise than decided
- **Three pages are also shown by a visit after the one at `7?`,** not only by one before. A shop that grew by a page nobody looked at gave the same double sale. In made-up shops this took the sales too many from 36 to 21, and lost none.
- **A piece without a sale uses up the next rise only until rows are cleared.** After that, the next rise is a new sale.
- **The slot's date is not used** once the item's rows stand elsewhere, or a hover read something else there: another piece stood in that slot then.

## The last part of the own shop's visit
No part comes after it, so it says sold where its listing can say for sale. That sale counts once, hovered or not, also when the next visit lists the piece as sold, or no longer has it.

## Left open
**A sale past the first page of the own shop** ends no part. Not hovered, it has the time its part began: 10 hours early in a shop open for 10 hours. A hovered one has that of the next part, when there is one. The slot's first
sight as sold is known while the shop is open (`Checks._sold_at`). Stored in `slots`, it would give every such sale its own time.

## Measured
Made-up shops, ten kinds of 300 shops each, played through the plugin, 11,540 true sales:

| | Too many | Lost | Wrong date |
|---|---|---|---|
| before | 163 | 468 | 75 |
| after, with the later visits' own corrections | 14 | 476 | 39 |

- **With 1 row in 10 not read,** 5,733 sales: 73, 238 and 28 before, 4, 245 and 14 after.
- **The page,** with a year of records, a shop and three pieces of equipment open, and lines cut: 1,920 ms before, 711 after. With two rows open and none cut: 567 and 615. `Store.sold` takes 99 ms, 74 before.

## What would settle more
Most lost sales are alike rows of which one was cleared and another sold between two visits. A rule that follows each sold row by its slot, since rows only move up, loses 331 in place of 476. But where a seller's new row
stands between the others, it counts 662 of 7,455 sales too many, in place of 70. The QA plan's question 4 asks where new rows go. If they always stand last, that rule is the better and the simpler one.
