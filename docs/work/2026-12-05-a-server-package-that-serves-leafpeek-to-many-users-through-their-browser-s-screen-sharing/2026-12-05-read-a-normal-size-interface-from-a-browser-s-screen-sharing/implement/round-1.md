# Implement round 1

## What changed

- `leafpeek/builtin/status_bar.py`:
  - new `brightness(area)` (BT.709 luma);
  - `number_ink` marks pixels brighter than `INK` = 140, and clears columns whose ink reaches the area's top or bottom
    row (the EXP bar's edge);
  - `level_tiles` finds the tiles as columns brighter than `TILE` = 90, and a digit pixel is one whose lowest channel
    is above `WHITE` = 170 or whose brightness is above `DIGIT` = 215 (see the spec's "Changed during
    implementation");
  - `GREEN` is removed; `_text_ink` is unchanged.
- `tests/test_status_bar.py`:
  - normal-size browser pictures, at 4 block starts and 3 seeds, read the numbers and the level, and the job is never
    wrong (48 cases);
  - the game's own pixels are inked exactly as by the colour rules, which are kept in the test as reference (16 cases).
- `tests/test_status_bar_recordings.py`: the 5 frames the templates were built from are inked exactly as before.
- Records: `docs/design.md`, the capability's gap text, the epic's findings, and the spec (job criterion, level digits).

## Checks

- Criterion 3, every frame of every recording (6,397 frames), colour rules against the new rules:
  - no value read by both differs;
  - none lost;
  - level 5,871 → 5,871; EXP 5,471 → 5,473; HP 5,475 → 5,870; MP 5,474 → 5,476; name and job 5,476 → 5,476.
  - The newly read HP comes from smoothed recordings whose digits are dimmed. Four of them were cut out and checked by
    eye (1381/1381, 933/1381, 1381/1381, 1123/1381): all right. One is labelled, and it is right.
- Criterion 5, the owner's Chrome pictures:
  - 21:06 at normal size, 7 of 7: level 44, EXP 232,836 (54.37%), HP 1447/1447, MP right; name and job covered.
  - 21:11 at double size, 9 of 9, and 17:07, 5 of 5: every value right.
  - `native.png` reads as before.
- `.venv/bin/pytest`: 667 passed, 4 skipped, with the recordings present.
- `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.

## Found on the way

A first version told level digits by brightness alone. It lost the level in 393 smoothed recorded frames; the
recordings comparison caught it.
