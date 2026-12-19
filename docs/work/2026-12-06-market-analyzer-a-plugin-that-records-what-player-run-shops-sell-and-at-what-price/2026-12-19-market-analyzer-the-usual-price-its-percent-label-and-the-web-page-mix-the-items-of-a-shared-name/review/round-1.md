---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read all of the change. No second reviewer.
- **What was looked for.** Whether a name that is one item loses its label, whether a name of different items can still get one, and whether the page's numbers stay as they were.
- **Tests.** One full suite on the Mac on f1c61e2e, which holds the three items of this run and main: 5812 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

None to fix.

## Acceptance criteria

All met, as corrected for the rule below.

## Autonomous decisions

- **No label only where the tables show different items** (12 names). The builder proposed to take it from 33 more, of which the tables show nothing. Not taken: Red Potion, Blue Potion and Elixir would have
  lost a useful label, against a fault that nobody has seen.
- **The web page says it** for all 105 names that are not shown to be one item. Its numbers and history stay.
- **Filed:** find out from the tables' source whether the 33 names are one item each.
