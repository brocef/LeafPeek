---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at cd60959c by the orchestrator, who is separate from the implementer. The change is three lines: `frames()` halves a frame when `_scale(pixels) == 2`, where it used to halve whenever the frame was 1440 or more pixels tall.

The full run (`tools/test.py`): **8381 passed, 154 skipped**; timing 20 passed, 2 skipped; exit 0.

## Confirmed
- **It decides as the engine does.** The engine halves a frame for its readers exactly when `_scale` returns 2 (`analysis.py`, `_analyse`), so the tool now does the same.
- **One change for real recordings:** a tall frame with no status bar in sight is now kept whole, where it used to be halved. That is how the engine reads it too. On the owner's Mac recordings this is 5 of 1,871 tall frames (the halved-pictures item's measurement).
- **The test covers the bug.** Its tall frame at normal size failed before the fix. The exact double and the small frame passed before and after, so they guard against a change.
- **The other tools that halve** were checked by the implementer, and none does this tool's job without `_scale`.
- **The browser's near copies** (`_doubled`) are a listed non-goal: the tool is not meant for browser recordings.

## Findings
None.
