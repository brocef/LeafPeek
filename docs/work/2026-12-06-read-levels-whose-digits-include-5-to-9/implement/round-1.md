# Implement, round 1

## What was done, by plan step

1. `tests/test_build_templates.py` (new, the tool had no tests): with generated frames, a temporary recording and a
   temporary copy of the templates lacking the "1": the digit is added from a 1× frame and from a doubled one, keeping
   every other digit and the other template files byte for byte; a digit unlike the stored one is refused with nothing
   written; an unchecked label is refused; a tall frame whose badge is not an exact double is refused; a label whose level
   does not fit the badge's tiles is refused. All six failed before the option existed.
2. `leafpeek/tools/build_templates.py`: `--levels-only` (`add_levels`), as spec Design 1. All six tests pass.
3. The label: `auto-new-level-digit-20261206-003202` frame `000073`, `level: 45`, drafted by claude, `checked_by: brian`
   after the owner confirmed the badge picture in chat ("Yes, 45").
4. `leafpeek build-templates --levels-only auto-new-level-digit-20261206-003202:000073` printed "level digits added: 5;
   confirmed: 4". `git diff` of `level.json`: 15 lines added (the "5"), none removed.
5. The recording described: category `new-level-digit`, with notes naming frame 000073.
6. `tests/test_status_bar_recordings.py`: `test_the_level_reads_44_then_45_through_the_level_up` (skipped without the
   recording): 14 frames read 44, then 57 read 45, in order, none unreadable; 3 frames have no status bar. It fails with
   the old `level.json` (checked by stashing the file) and passes with the new one.
7. Capability records `reading/status-bar` (digits 6 to 9 now the gap) and `tools/label-and-build`; `docs/recordings.md`
   ("A new level digit"); `docs/design.md` (the tool's list).

## Tests, run just now

- `.venv/bin/pytest -q`: 754 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found."
- `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The data test had to leave out frames whose reason is `unsupported_display_mode` (3 frames where the status bar is not
  found), besides `not_found` and `covered`.
- The plan's step order put the label (step 3) after the tool; it was made first, during spec, because the owner's check
  was needed in chat.

## Records changed

`reading/status-bar`, `tools/label-and-build`, as `capabilities.yaml` declares.

## Rejections answered

None; the first round.
