---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether a true reading could now be refused, what the narrower rounding changes at 0.5% and above, and the edges: 0.00%, an EXP of 0, and 99.99%.
- **Tests.** One full suite on the Mac on 9a680676, which holds this change, two others and main: 5572 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests. The replay of 86 recordings in five ways (430 replays, 9,842 events with each code) was made by the builder and not repeated here.

## Autonomous decisions

- **The flat 0.5% margin is kept.** With it 3,410 of 283,930 made-up changes of level pass, without it 3,321. Without it, an EXP misread 0.3% too low can cost true EXP.
- **The same rounding on Windows is assumed.** Every picture measured is from a Mac. The Windows session was asked for the numbers of its recordings.
- **A table of needs is left for later** (design section 11). Until then a level close by can still pass at 0.00% and 0.01%.
