---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at fc5076cb (80f07d4e..fc5076cb) by a separate, read-only agent (`layout-defects3-review`). Its verdict: NOT DONE
("merge after the fixes below"); no blocking code defect. The orchestrator checked each finding and accepted the two that
belong to this change. Everything else is filed as a separate item.

## Checks the reviewer ran

- `tests/test_overlay_layout.py` in the worktree: 91 passed, 3 skipped.
- Each new test fails with its own change taken out (mutants of `widest`, `drop_empty`, `went_back`, the column top, "whole
  bar before the end" and the last resort). The changed hold test still fails with `_hold` reduced to "return natural".
- fuzz5 on fresh seeds 1000 to 1999, and a generator of its own (seeds 0 to 799): no overlap, nothing past the end, nothing
  undimmed over the band, and fewer flips, A-B-A moves and dimmed pictures than on `main`.
- Not run: the full suite, `check-rules`, `tcw validate`, Windows.

## Findings and decisions

1. **Defect 1's claim goes further than the code (significant): accepted, narrowed.** A card with no place, drawn dimmed in
   one column, now counts in that column's width. But where its place, when it has one, is in another column, the next
   column's x still changes with it (the reviewer's case: c at 116 and 316 by turns, with no change of column index for the
   hold to count). Not a regression: on `main` c was drawn dimmed over the band at those times. Decision: narrow design
   12.8's decision-log line and spec criterion 1 to the case the fix covers now; the fuller fix (draw a dimmed card in its
   held column) is a separate item.
2. **A term in `_hold` never decides anything (note): accepted.** `(column < current and not went_back)`: a natural place
   that did not go back was found from `current` rightwards, so it is in a later column than the held one, which `k >
   column` already covers. Replacing the condition with `k > column` gives byte-identical fuzz5 output on seeds 0 to 299.
   Decision: drop the term and rewrite the comment to say what the code does.

## Filed separately

- Notes 3 and 4: a last-resort title bar and a went-back place each leave the other at once; and the dimmed path cuts a held
  height back to the real height rather than 8 u above what it meets, so a later title bar can flip with it.
- The full fix for finding 1.
- Note 5 (a wide dimmed card can push the next column past the picture's right edge) follows from the intended rule; no
  finding.
