---
verdict: rejected
judges: 1
---

# Review round 1

Reviewer: a separate read-only agent (adversarial code reviewer), not the author. Its verdict: "Merge after the fixes
below", ending NOT DONE. Written up here by the author, who checked each finding against the code.

## Acceptance criteria

1. Suite passes with existing tests unchanged: met (587 passed, 4 skipped, run by the reviewer).
2. Browser-like doubled pictures at row 0 and 1: met; the reviewer confirmed the row-1 cases fail when the block start
   is forced to (0, 0).
3. A tall normal-size picture reads at scale 1: met, but the test never reaches the new code (finding 5).
4. Areas of an odd-row picture: met; the arithmetic was checked for rows and columns.
5. The owner's five pictures: not checkable by the reviewer (not in the repository); the author's run is in
   implement round 1.
6. The Mac capture unchanged: not checkable by the reviewer; the author's run is in implement round 1.
7. check-rules and tcw validate: met.

## Findings, and what the author made of each

1. Accepted. Double size was tried only when no panel of any extension was found, so any extension whose panel is
   always found turned it off (confirmed with the test extension `Corner`). Belongs to this change.
2. Accepted. The block start was measured on the picture's bottom 48 rows, which are black when full screen leaves
   black bars below the game; a one-row-lower picture then read nothing. Belongs to this change.
3. Accepted. The item learner took every other pixel of the raw picture from row 0, one row off when the blocks start
   on row 1. The offset belongs to this change; learning from browser pictures as such is a non-goal of the spec.
4. Accepted as real, moved out: about 8 ms more per frame when the halving is tried. Filed as
   `2026-12-05-remember-where-a-browser-picture-s-doubled-blocks-start-so-each-frame-is-not-searched-four-times`.
5. Accepted. Missing tests: a covered tall picture, a column offset, the criterion-3 test not reaching new code.
6. Accepted. A picture 1 or 2 pixels wide and 1440 tall crashed `analyse`.
7. Accepted. `docs/design.md` still said "every pixel is repeated exactly".
