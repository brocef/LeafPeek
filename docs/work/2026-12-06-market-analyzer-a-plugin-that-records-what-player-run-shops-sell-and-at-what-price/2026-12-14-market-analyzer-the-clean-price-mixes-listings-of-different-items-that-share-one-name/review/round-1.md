---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read all of the change. No second reviewer.
- **What was looked for.** Whether a price is still looked up for a shared name, whether one item listed twice loses its figure, and whether the overlay, the panel and the command all show the reason.
- **Tests.** One full suite on the Mac on f1c61e2e, which holds the three items of this run and main: 5812 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

None to fix.

## Acceptance criteria

All met.

## Autonomous decisions

- **No figure for a shared name,** since a wrong price shown as certain is worse than none.
- **All 18 names,** the 11 male and female pairs included: nothing recorded shows that both versions cost the same. They lose a figure that may have been nearly right.
- **Not taken:** telling the listings apart by the row's picture (a change of what the store keeps, for 18 names), and leaving the fault until hovered listings are recorded.
- **Found beside it:** the usual price, its percent label and the web page mix shared names too. That is an item of its own, done in the same run.
