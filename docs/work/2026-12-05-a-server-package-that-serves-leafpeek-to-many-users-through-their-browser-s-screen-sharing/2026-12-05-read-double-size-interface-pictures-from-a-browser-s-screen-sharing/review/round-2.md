---
verdict: rejected
judges: 2
---

# Review round 2

Reviewer: a second, separate read-only agent, not the author. Its verdict: "Merge, with notes", ending DONE, with
nothing blocking or significant. Written up by the author. It is recorded as rejected only because two of its minor
findings belong to this change and were fixed after it (implement round 3).

## Acceptance criteria

1. Suite passes: met (597 passed, 4 skipped).
2. Browser-like doubled pictures at row 0 and 1: met; the reviewer forced each block start in turn and only the right
   one reads.
3. Tall normal-size picture at scale 1: met.
4. Areas at the picture's own coordinates: met, for rows and columns.
5, 6. The owner's pictures and the Mac capture: not checkable by the reviewer; the author's runs are in implement
   rounds 1 and 2.
7. check-rules, tcw validate: met.

Round-1 findings 1, 2, 3, 5, 6 and 7: each confirmed fixed. Exact pictures: the right start's spread is 0.0, others
7 to 19. Plugins get exactly the six promised `Area` fields; no other consumer of `ReadArea` is affected.

## Findings, and what the author made of each

1. Accepted, belongs to this change: no test covered the learner's fix; the corner formula was copied into a test.
2. Accepted, separate change: the learner halves the frame again. Added to the filed speed item as a comment.
3. Accepted, belongs to this change: exact Mac pictures that the exact test turns down (odd start, odd size, black
   bars along the bottom) are now read at double size, an improvement the design did not say.
