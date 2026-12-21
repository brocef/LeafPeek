---
verdict: accepted
judges: 1
---
# QA round 1

This is a bug fix, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**What was checked:**
- **This report's frame is gone,** so only its committed crop remains. The crop reads the item's name in `tests/test_description_reports.py`, which passed in the full runs at 7dbda370 and after main was merged.
- **The branch's other fix was checked on the PC** on 2026-12-21: Cromi (+5) reads on the kept report frame. That fix shares this branch and the reader's name path.

**Not tested:** play on Windows. The owner was not playing. The QA plan's scenarios are left for the next time a made item, a name with "-", or a long scroll name is hovered on Windows.
