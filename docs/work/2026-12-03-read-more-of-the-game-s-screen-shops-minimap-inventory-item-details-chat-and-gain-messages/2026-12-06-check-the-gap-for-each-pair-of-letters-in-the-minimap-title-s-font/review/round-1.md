---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** A title that reads today and would stop: a gap is refused only when it is wider than measured, or than the other pairs settle, and
  a gap of 1 is never refused. A wrong name that stays possible: pairs that nothing settles may still have any gap, and a test hides every run of letters in
  every name of the table, for both font sets. The solver moved to `leafpeek/engine/spacing.py` with the same steps; it now also says which letters belong
  together.
- **Tests.** Full suite on the Mac on e6aff538: 5,318 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate` 0 errors. Not run on Windows;
  the Windows letters were read on the Mac over all 7,411 pictures, with no difference.

## Findings

None to fix. About a dozen titles that probably do not read, before this change too, are filed as
2026-12-19-minimap-read-the-map-titles-with-a-1-before-a-bracket-or-with-ff-or-ft, with a collection task.

## Acceptance criteria

All eight met, by implement round 1 and the tests.

## Autonomous decisions

- **Pairs that no picture measured stay readable,** held to the gap the other pairs settle. Refusing them would cost 294 of 377 titles.
- **Seven pairs that nothing settles may have any gap,** because no other name can come of it.
