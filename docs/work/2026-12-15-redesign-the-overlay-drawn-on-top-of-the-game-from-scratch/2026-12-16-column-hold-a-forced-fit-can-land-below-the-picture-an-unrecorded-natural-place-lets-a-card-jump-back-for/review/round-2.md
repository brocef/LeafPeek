---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed at 2b3ec2f2 (the changes since 06f112e8) by the orchestrator. The product change is the round-1 reviewer's own tried
fix: on the picture where a card folds for want of room or opens again, its column-hold record is set to its natural column
before `_hold` runs, so its new form is not held in the column its other form had.

- New test: the long card stays open when the inventory and shop open during play (1366 x 768, text size 1.5); it fails on
  06f112e8.
- Measured at 1366 x 768, text size 1.5: with the windows open from the start, Long opens at 3.5 s, as on main; windows opening
  at 10 s no longer fold it, as on main. With the windows closed at the start it opens at 6.5 s (main 3.5 s), because of round 1's
  cut-back to 8 u above what lies below; recorded in the spec and design 12.8 as a known trade.
- fuzz4 (seeds 1000-1299) about the same as round 1; overlaps and past-the-end 0.
- Full suite in the worktree: 4102 passed, 112 skipped; check-rules exit 0; tcw validate 0 errors.
