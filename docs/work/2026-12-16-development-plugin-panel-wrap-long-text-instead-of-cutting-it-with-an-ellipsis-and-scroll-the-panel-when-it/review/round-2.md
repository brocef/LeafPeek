---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed at dbaae5a5 by the orchestrator (the change is one test assertion).

- Round 1's one finding is answered: the bottom-of-card test now counts the rows the window shows before the card drops
  from 40 rows to 35 (`before`), and asserts `before < 35`, the last row is "row 34", and the window still shows `before`
  rows. It no longer compares a drawing with itself.
- The window holds 33 rows in this screen, not the 14 round 1 named (that figure came from the layout-level helper's height),
  so measuring it is right rather than hard-coding 14.
- Shown to fail when the behaviour breaks: with the layout's clamp (`overlay_layout.py:863`) loosened it fails `28 == 33`,
  where the old assertion passed.
- No product code changed. Full suite in the worktree: 4158 passed, 112 skipped; check-rules exit 0; tcw validate 0 errors.
