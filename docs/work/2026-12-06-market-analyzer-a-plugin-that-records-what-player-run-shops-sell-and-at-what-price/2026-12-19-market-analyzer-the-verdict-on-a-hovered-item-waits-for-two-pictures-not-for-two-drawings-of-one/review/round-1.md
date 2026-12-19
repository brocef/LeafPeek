---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether the verdict can still stand at the wrong row, and whether it stays without flickering once shown.
- **Tests.** One full suite on the Mac on 07405e47, which holds this change, three others and main: 5649 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the running game. The builder's measurements were not repeated.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests.

## Autonomous decisions

- **Both the shop and the description must come from a newer picture**, since either can be one picture late.
- **The verdict comes later:** about a quarter of a second after the mouse rests, instead of a tenth.
- **Not filed:** the host reads the areas just before the values, so a label could stand wrong for one drawing, a tenth of a second, while the window moves.
