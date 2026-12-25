---
verdict: accepted
judges: 2
---

# Review round 3

By the orchestrator, who wrote none of the code. It judges dd6e90ef, the mend of finding 1 of round 2.

## What was looked at

- **The code of dd6e90ef, read in full.** What spoke against a check is kept in `UnderMouse` alone. No tie, check or stored thing uses it.
- **1,500 random games** (seeds 5000 to 6499: swapped and removed pieces, page turns, covered rows, a hidden bar, unread names and stats), played on 1196259b and on this code. The database was the same in all 1,500, and no two games had the same one.
- **What was said in them:** `This row is checked already` stood in about 34,200 pictures, 34,098 of them over a row with just that check. In 12 the row had the check of another piece, 11 of these under an old description after a page turn.
  In 117 the row had no such check any more and in 2 the row was gone, since the shop had changed unseen. These are the spec's known risks.

## The criteria

All 18 are met. 14, which round 2 left open for dd6e90ef, is met by the games above.

## Before the merge

The full suite on Windows, on 4a82c70b. It passed there on 87dff88b, before the last mend.

Not tried: the game itself, and pictures from a browser. The first is the owner's round of qa.
