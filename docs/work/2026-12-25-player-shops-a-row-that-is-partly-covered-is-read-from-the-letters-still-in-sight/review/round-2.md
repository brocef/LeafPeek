---
verdict: accepted
judges: 2
---

# Review round 2 (25 December 2026)

The orchestrator read the code of implement round 2 in full (cdd08427) and accepts it. They wrote none of it.

- **The labels keep off the "To sell" dialog** as before the change: `_under_dialog` says the same in all 2,375 stored pictures. A list of its own, `price_end_covered`, says which rows were read with the end of their price covered, so `covered` keeps its meaning for plugins.
- **No wrong price** in the 59,240 covered lines of the review but for 3 under a cover in the row's exact colours with text of its own, which read wrongly before as well.

## The full runs at 7baeeaab

- **Mac:** 17,493 passed, 257 skipped; timing 152 passed, 2 skipped.
- **Windows:** 17,107 passed, 627 skipped; timing 150 passed, 5 skipped.
- **The Windows PC's 4,978 stored pictures,** read with both sets of rules against main c249780d: no row that read before changed (4,886 and 7,249), 167 and 291 rows are new, and the "To sell" dialog is told the same in all. The new rows agree with the same row or item read whole elsewhere, but for 18 with nothing to compare, which were looked at and are right.
