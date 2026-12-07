# Implement, round 1

## What was done

1. Four tests in `tests/test_build_templates.py`; all four failed with the code before this item ("4 failed, 18 passed").
   The differing-digit test counts the calls of `_rows` and changes exactly the third (the second frame's "4"), and asserts
   that three calls were made, so it cannot pass by refusing the first frame (a first version of it did; found and fixed).
2. `_build`: no frames, `exp_format`, the tile count, and each level digit kept from its first frame (`_rows` called once per
   digit).

## Tests, run just now

`pytest -q`: 775 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: run at the move.

## What the plan or spec got wrong

Nothing.

## Records changed

None.

## Autonomous decisions

Made during an unattended run; no advisor consulted (the checks copy `add_levels`'). A label without `exp_format` is taken as
number and percentage, as every label made so far is.

Note: this item's change is in the same two files as
`2026-12-06-give-build-templates-clear-messages-instead-of-tracebacks-and-handle-large-frames-at-normal-size` (at qa,
uncommitted): only `_build`'s four checks and the last four tests belong to this item.
