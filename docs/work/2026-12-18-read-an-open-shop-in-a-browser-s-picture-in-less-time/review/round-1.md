---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: the change is one function, and its result
  can be compared with the old one directly.
- **Compared at every call.** All 7,028 recorded pictures were read as a browser's on the Mac. In 6,922 calls of the new way, over 135,025,544
  pixels, its copy was the same as the old way's every time.
- **Tests.** Full suite on the Mac on e4fe3d26, which also holds main and the overlay's dimmed card item: 5,289 passed, 117 skipped, none
  failed. On Windows on 82c1f874: 5,045 passed, 321 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

None to fix. Checked by reading: the cap at `limit + 1` cannot hide a tie, the first of two equal colours is kept as before, and the area given is
not changed.

## Acceptance criteria

- **1 to 5:** met.

## Autonomous decisions

- **Only the colour copy was made faster.** Two ways to make the search for the pointer's hand cheaper were measured and left: one saves nothing while
  the hand is over the shop, the other could change which of two equally good places is kept. The spec has the numbers.
