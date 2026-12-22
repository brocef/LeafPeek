---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only agent that did not write the code, at 8bf0146c: NOT DONE. The orchestrator read the code, decided on the findings and wrote this round. It wrote none of the code.

**What holds:** in the reviewer's 6,000 series of made-up visits, old and new code gave the same visits, listings, sales, item figures and labels. In 400 databases written by new, old, then new code, nothing was left over. On the Windows PC the recorded shop lists 24 rows. The full suite was not run.

## What implement must do

1. **A price changed during the visit counts as proof that two pages are different** (`pages.py`, `against`). In lists moved by 1 to 5 rows, 43 of 468 visits where pages added rows were too high after one price changed, and 108 of 557 after an item's price changed on all its rows. Moved by whole pages: 0 of 3,189 and 7 of 2,513.
   - Try treating a difference in price alone like a sold row: evidence that needs two pairs. Measure it, with price changes in the trial.
   - Keep it if it lowers these without losing the recorded shop or many exact counts. Otherwise leave the rule and name the risk, with these numbers, in the spec.
2. **Criterion 17 has no test.** Add the first review's example as two visits through the store.
3. **A window closed for under 2 seconds keeps its pages.** The spec says that a reopened shop drops them. If the plugin cannot tell a short closing from a covered window, say so in the spec instead.
4. **`more_rows` with a missing column is not reported as damaged.** Check it where the table exists.
5. **`shop_pages.py` has its own `even` and `NEAR`.** Take them from `pages.py`.

## Not for this item

- **A failed write can store two shops under one number** (`store.py`, `write` sets `visit.number` before the commit). It is older than this change, and the new join would multiply such rows in "Average listed". Filed as an item of its own, to be fixed before this one is merged.

Criteria are judged one by one in the next round.
