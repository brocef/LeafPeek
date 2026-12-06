# Plan

## Steps

1. **Tests first.** `tests/test_build_templates.py` (new, or added to the existing test of the tool if there is one):
   criterion 1 with generated frames (`test_status_bar.frame_with`), a temporary recording in `LEAFPEEK_DATA`, and
   `build_templates.TEMPLATES` pointed at a temporary copy of the templates. Seen failing.
2. **The option.** `leafpeek/tools/build_templates.py`: `--levels-only`, as spec Design 1. Proof: step 1's tests pass.
3. **The label** (done 2026-12-06, before this plan was written: frame `000073` labelled level 45, `checked_by: brian`
   after the owner confirmed the picture in chat).
4. **The digit.** Run `leafpeek build-templates --levels-only auto-new-level-digit-20261206-003202:000073`. Proof:
   `git diff leafpeek/builtin/templates/level.json` adds only "5".
5. **The recording** given the category `new-level-digit` (docs/recordings.md).
6. **Test over the owner's data**, criterion 3, in `tests/test_status_bar_recordings.py`.
7. **Records and documents.** `reading/status-bar` and `tools/label-and-build` capability records; `docs/recordings.md` or
   the design's templates section (section 10) gains how a new level digit is added.

## Documentation Sync

No Documentation Sync section in CLAUDE.md; the design (section 10) is kept up to date.

## Verification the tests cannot do

Live reading of level 45 and EXP gained, through the browser share and the Mac's capture (QA).

## Self-review

The spec was not reviewed by a separate agent: it is a small change to one tool option and one template file, and the code
review covers it.
