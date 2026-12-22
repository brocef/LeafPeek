# Implement round 2

Branch `identical-pages`, worktree `.claude/worktrees/identical-pages`. Answers review round 1 (`review/round-1.md`), its five points and nothing else.
**Still not to be merged before `tasks/shop-scrolling.yaml` has a result and it is read**, nor before the item on two shops under one visit number.

## What was done

1. **A changed price** is now weaker evidence: like a sold row, it needs two pairs of pages (`pages.against`, `Pages.apart`). Another item or bundle, or a
   missing row, is full evidence as before.
2. **Criterion 17 has a test**: the first review's example as two visits through the analyzer and its store.
3. **A window closed for under 2 seconds** cannot be told from a covered one: the reader finds the window by its coin, and says "no shop" for both. The spec
   says so, with the risk in numbers, and a test holds what happens. The code is as it was.
4. **`more_rows` with a missing column** is reported as damaged, opened for writing or for reading only. A database without the table is still an older one.
5. **`shop_pages.py`** takes `even` from `pages.py`, so it also has the limit of 18 steps now.

## Point 1 in numbers

Both rules judged the same made-up visits, in each of which one price change was made. The script gave the reviewer's own figures again (43 of 468, 108 of 557, 0 of 3,189
and 7 of 2,513). Here all rows of an item are counted, as "Listed" does.

| Lists | Rule | Too high | Exact | Too low | Most rows too high |
|---|---|---|---|---|---|
| Moved by 1 to 5 rows (127,856) | as built | 356 | 7,342 | 120,158 | 91 |
| | price weaker | 142 | 7,344 | 120,370 | 91 |
| Moved by whole pages (79,836) | as built | 1,655 | 10,963 | 67,218 | 9 |
| | price weaker | 1,631 | 10,556 | 67,649 | 9 |

- The recorded shop lists 24 rows by both rules.
- Taken: 60% fewer numbers too high where pages share rows, for 4% fewer exact ones in lists moved by whole pages. The worst case is no better.
- Where no price changed, 2% of the exact counts in lists moved by whole pages are lost.

## Tests

- 1,789 passed, 80 skipped: the files that name the Market Analyzer, the player-shop reader's, `test_investigate_shop_pages.py` and `test_no_fixed_sleeps.py`.
  Among them is the test that visits, listings and sales are the same with the pages as without.
- Six timing tests are left out of a run with workers, and were not run. Nor was the full suite.
- `check-rules`: exit 0. `tcw validate`: 0 errors.
- The tests for points 1, 4 and 5 were seen failing first. Those for point 2, for the short closing and for another bundle passed at once, so the code was
  broken to see each fail.

## What the plan or spec got wrong

- The spec took another price for proof as strong as another item. A seller can change it while the shop is open.
- The spec said that a shop "closed and opened again" drops its pages. That holds only from 2 seconds on.
- Criterion 17 is held by two conditions, not one: every place read is held, and the pages count only where they show more rows. With either one alone the
  example still makes up no sale; with both taken out, and sales worked out from the pages, it makes up one.

## Not done

- A row seen at its old and at its new price is counted at both. This is most of what stays too high in lists moved by whole pages, and no part of the review.

## Records changed

None. The capability's gap already says that the number can be too high when the seller changes the list while it is open.
