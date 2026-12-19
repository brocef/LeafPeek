---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who did not write it, read every changed line, and compared the old picture, the new one and the recorded slot. No second reviewer.
- **What was looked for.** Whether the replaced corner is used for naming anywhere, and whether the tool can still keep a covered picture or stop with an error.
- **Tests.** One full suite on the Mac on 8e6522aa: 5659 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows. The sweep of the hand's places was not repeated.

## Findings

None to fix. The two pictures differ in 143 pixels, all in rows 20 to 31. Naming compares rows 2 to 17 only.

## Acceptance criteria

All met.

## Autonomous decisions

- **No new rule for counts.** The request took the hand in our picture for the item's own colours. Counts of 100 or more beside this item are read.
- **A new shop item seen only under the hand is not added to the table,** since the hand may lie over the part that names it.
- **Filed:** counts beside Processed Cloth and White Dye in a browser's pictures, which is the fault the request describes.
