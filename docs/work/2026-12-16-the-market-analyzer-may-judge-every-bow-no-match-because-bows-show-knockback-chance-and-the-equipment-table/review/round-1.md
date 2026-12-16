---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed at c623f60 by the orchestrator (the change is 5 lines of product code and one test).

- `judge` drops a "Knockback Chance" line only when nothing was added to it; with something added the stats still don't match,
  so a misread or a new stat can only give no verdict, never a wrong one.
- `LEFT_OUT` is a named list rather than "any stat the table doesn't know", for the same reason.
- The test reads a drawn "Knockback Chance: 20%" line with the real description reader, and failed with NO_MATCH before the fix.
- The game's wording is confirmed: the Windows survey for the bold12 item (2026-12-16) saw "Knockback Chance" with "20%" (no
  "+") on a Magical Destruction Bow. So no collection task is needed.
- Full suite in the worktree: 4034 passed, 112 skipped; check-rules exit 0; tcw validate 0 errors.
