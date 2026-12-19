---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer: the change is one function of a few
  lines, and its result can be compared with the old one directly.
- **Compared at every search.** All 7,028 recorded pictures were read as a browser's on the Mac. In 11,895 searches with 73,141,530 candidates, the
  new list never differed from NumPy's in content, order or type.
- **Tests.** Full suite on the Mac on b901c8a9, with main merged in: 5,269 passed, 117 skipped, none failed. On Windows on 616e3451:
  5,040 passed, 321 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

None to fix. One weakness in the evidence: the new tests were seen failing only because the function did not exist yet. The comparison above makes up
for it.

## Acceptance criteria

- **1 to 5:** met.

## The request's two halves

- **Searching large pictures faster:** done. The request measured 15 ms at 1366 x 768 and 104 ms at 3840 x 2160 for the level badge. Measured again
  on 2026-12-18, on a Mac that was also doing other work, that search takes about 1 ms at every size: earlier items had already solved it. What was
  left was the search for the inventory and the shop in a browser's pictures, which this change makes about twice as fast.
- **A covered status bar:** not done. Filed as 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting.

## Autonomous decisions

- **Only the listing was changed.** Looking first where a window was last saves nothing while a title found twice must be noticed, and searching a
  smaller picture first could miss a window. The spec has the numbers.
