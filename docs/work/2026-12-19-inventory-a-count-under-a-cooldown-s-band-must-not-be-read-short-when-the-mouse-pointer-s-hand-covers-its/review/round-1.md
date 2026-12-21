---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether a count can still be read short under a band, and whether a count read rightly before could be lost with no hand near.
- **Tests.** One full suite on the Mac on 07405e47, which holds this change, three others and main: 5649 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game. The builder's measurements were not repeated.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests: 588 wrong counts in 76,290 made-up places before, 0 after.

## Autonomous decisions

- **A digit cut off at the window's edge is repaired here too** (2000 read as 200 in the last column), though the request is about the hand. It is the same wrong count from the same line.
- **Some right counts are given up.** With the hand reaching into the place after the last digit, 759 counts that were read rightly are now left out, since nothing tells them from short ones.
