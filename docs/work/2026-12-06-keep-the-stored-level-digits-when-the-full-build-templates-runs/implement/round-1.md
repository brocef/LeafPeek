# Implement, round 1

## What was done

1. Three tests at the end of `tests/test_build_templates.py`; all three failed with the code before this item ("3 failed,
   22 passed").
2. `_build` starts from the stored `level.json`, refuses a digit unlike the stored one, takes a null `exp_format` as number
   and percentage. The design's tools list says the digits are kept, and what to do if the game redraws them.

## Tests, run just now

`pytest -q`: 778 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: run at the move.

## What the plan or spec got wrong

Nothing.

## Records changed

None.

## Autonomous decisions

Made during an unattended run; no advisor consulted (the rule copies `--levels-only`'s). Replacing stored digits on purpose is
left to editing `level.json` by hand, as the design now says.

Note: this item's change is in the same two files as two other uncommitted items at qa (the build-templates messages, and the
full build's checks); only the three new tests, the `stored`/`levels` start of `_build`, the `exp_format` default and the
"stored" wording of the differs message belong to this item.
