---
verdict: accepted
judges: 3
---

# Review round 3

Reviewer: a third, separate read-only agent, not the author, on implement round 3 only. Its verdict: "Merge", DONE,
nothing blocking or significant. Written up by the author.

## Acceptance criteria

All seven stand as in review round 2. Round 3's changes, checked:
- `corner()` is right at scale 1 and 2 for every block start; no name clash in the learner; exact pictures unchanged.
- The new learner test fails when the learner's old pixel selection is swapped back in (by monkeypatching, without
  editing the repository) and passes now; its `ReadArea` matches what `analyse` stores for a start one row down.
- The design sentence on exact copies matches `_scale` and `_doubled`.
- Full suite: 598 passed, 4 skipped; the repository was unchanged by the review.

## Findings

1. Note, accepted: the round-3 record implied the corner formula mattered; it does not change results. The record now
   says the red came from the pixel selection.
