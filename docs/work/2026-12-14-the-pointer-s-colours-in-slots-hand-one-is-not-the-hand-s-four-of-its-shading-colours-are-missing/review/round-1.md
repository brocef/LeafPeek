---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: the lists are the same values as before, moved
  to one place, and the rest under `leafpeek/` is comments.
- **The measurements.** The orchestrator compared the recorded pictures' results itself, for each candidate: creams lose no recorded count, all ten
  colours lose 504. The sweeps' figures are as the implement round gives them.
- **Tests.** Full suite on the Mac on b978123d, with main merged in: 5,295 passed, 117 skipped, none failed. `check-rules` exit 0,
  `tcw validate` 0 errors. Not run on Windows: no value a reader uses has changed, and the new tests use only pictures in the repository.

## Findings

None to fix.

## Acceptance criteria

1. Met as amended: the hand's colours are written once, in `slots.py`, and a test holds them against the pictures of all forms. (204, 204, 187) is not
   among them. The colour checks still count it, for the measured reason in its comment.
2. Met: 0 counts read short with the hand found, in 892,080 places of the game's pictures and 1,784,160 of a browser's.
3. to 5. Met as amended: nothing a reader uses has changed.
6. Met, with a test for the browser copy.
7. Nothing to time, for the same reason.
8. and 9. Met.

## Autonomous decisions

- **What the readers count as the hand stays as it is** (implement round 1). The spec's own rule ruled out every other list. No advisor was asked, because
  the rule left nothing open.
- **The browser's comparison of the four candidates was stopped.** The game's pictures had already ruled them out.
