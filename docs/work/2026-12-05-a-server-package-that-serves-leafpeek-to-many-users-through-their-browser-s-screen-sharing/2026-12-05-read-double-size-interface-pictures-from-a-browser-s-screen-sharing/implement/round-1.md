# Implement round 1

## What was done

1. `leafpeek/builtin/status_bar.py`: three named limits, each with the reason. `WHITE` 170 (was 235) for the level's
   digits, `GREEN` 60 (was 90) for the brackets, `STEADY` 4 (was 2) for the bar behind a job or name.
2. `tests/browser_like.py` (new): Chrome-like pictures (BT.709 limited range, colour per 2 x 2 block, brightness with
   up to one step of noise), from `tools/measure_tolerant_reading.py`'s model.
3. `leafpeek/engine/analysis.py`: `analyse` keeps the exact-copy path. When a picture at least 1440 tall shows no
   panel at normal size, `_block_start` picks the row and column where the status bar strip's 2 x 2 blocks differ
   least, `_halved` averages the blocks from there, and that picture is used if a panel is found in it. `ReadArea`
   adds the block start. New tests in `tests/test_status_bar.py`: the four committed bars, doubled, made browser-like,
   at row 0 and row 1 (criterion 2); the areas of a row-1 picture (criterion 4); a tall picture at normal size reads
   at scale 1 (criterion 3). The first two sets failed before step 3 (9 failures) and pass after it.
4. Records: the status bar capability's gap; `docs/design.md`, a paragraph "Near copies from a browser" in the
   display mode section; the epic's `spec/browser-capture-findings.md`, a section on the owner's run.

## Test result

Run just now: `.venv/bin/pytest -q`: 587 passed, 4 skipped. `leafpeek check-rules leafpeek/`: exit 0.
`tcw validate`: 0 errors.

Criterion 5 (not committed pictures), run just now with `browser_check.read`: all five of the owner's pictures read
level 44, Bandit, the name, and EXP / HP / MP equal to the screen (001: 27,022, 6.31 %, 1082/1447, 377/1191; 010:
27,177, 6.35 %, 1226/1447, 537/1191). Criterion 6: the Mac capture picture gives exactly the same result before and
after (level 44, EXP 117,100, 27.34 %, HP 1447/1447, MP 561/1191, the name, Bandit, double size).

## What the plan or spec got wrong

- The spec's white limit of 200 was too strict: in the simulated picture whose content is one row lower, a corner of
  the digit 1 fell between 170 and 200. The limit is 170; the real pictures and the Mac capture read the same with it.
  The spec's Design item 2 and Problem item 3 say 200; this round is the correction.
- The plan's step 2 copied the simulation as is; a noise-free simulation produces exact copies when its blocks line
  up, so it could not reproduce Chrome at row 0. One step of brightness noise was added.
- The plan said to "split `analyse`"; a local function `located` inside it was enough.
- `tcw work advance` moved the item from plan to implement although the plan file had failed to write (its folder
  did not exist; TCW issue #85). It was moved back, the plan written, and advanced again.

## Records changed

`docs/capabilities/reading/status-bar/tcw-capability.yaml` (gap). `tools/browser-check` needed no text change: its
record describes the check, which is unchanged. `docs/design.md`; the epic's `spec/browser-capture-findings.md`.

## Rejections answered

None (first round).
