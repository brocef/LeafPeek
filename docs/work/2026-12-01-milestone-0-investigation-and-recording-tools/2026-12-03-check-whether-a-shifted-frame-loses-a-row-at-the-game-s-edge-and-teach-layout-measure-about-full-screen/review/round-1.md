---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read the spec before the build and all of the change after it, and wrote neither. No second reviewer.
- **The tool on Windows.** `layout_measure.py` now takes the list of game sizes from `leafpeek/platform/mac/windows.py`, and its tests run on Windows too. With every macOS
  package made missing, the tool still loads, since that module needs none of them to load.
- **Tests.** Full suite on the Mac on 56aae697, with main merged in: 5,516 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate` 0 errors. Not run on
  Windows.

## Findings

None to fix.

## Acceptance criteria

All six met, by implement round 1 and the full suite. The measurements on the recordings were made by the builder and not repeated here.

## Autonomous decisions

- **No change to the capture, and no new recording.** Nothing is read wrongly in a shifted frame, and the shift comes from CrossOver or macOS.
- **The tool is corrected, not removed.** `filter_measure.py` needs it, and LeafPeek's own finder does not measure a scale.
