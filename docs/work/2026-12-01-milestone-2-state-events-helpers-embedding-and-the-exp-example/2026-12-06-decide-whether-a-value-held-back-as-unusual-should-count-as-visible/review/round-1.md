---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether the test asks for what design 7.3 says, and whether it can fail. The builder broke the state in five ways, and both cases failed each time.
- **Tests.** One full suite on the Mac on 9a680676, which holds this change, two others and main: 5572 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the test.

## Autonomous decisions

- **The design had decided the question already** (7.3, 2026-12-18): a value read but held back is visible, and `read_at` against `state.picture_time` tells whether it is current.
- **The fault found on the way**, EXP from a pause counted by the Progression Tracker, got an item of its own and is repaired there.
