# Implement round 1

Answers no rejection (first round).

## What was done, step by step

1. **Tests first.** Added `tests/untracked_pictures.py` (`ENDING`, `ROOT`, `untracked_picture(path)`) and
   `tests/test_untracked_pictures.py` (tracked-file check, forced-file check in a temporary Git repository, ignore-rule check
   on three sample paths that do not exist, and three tests of the helper). Before `.gitignore` changed, the two "ignored"
   cases of `test_the_ending_is_ignored_in_every_folder` failed (`git check-ignore` exit 1) and the other 6 passed: the
   ignore test was red first. The forced-file test shows the tracked-file check finds a file added with `git add -f`.
2. **`.gitignore`**: added `*.untracked.png` with a comment (line 33). `git check-ignore -v tests/fixtures/x.untracked.png`
   and `git check-ignore -v x.untracked.png` both print `.gitignore:33:*.untracked.png`; no sample file was made.
3. **Documents**: docs/design.md section 14.5, docs/recordings.md step 4 ("What may enter the repository") and AGENTS.md
   "Working here" (CLAUDE.md is a link to AGENTS.md) state the rule, the test, the helper, and that whole frames still stay
   in the data folder. The other item's uncommitted edits in AGENTS.md and docs/recordings.md were left as they were.
4. **Checks**, run just now:
   - `.venv/bin/pytest -q tests/test_untracked_pictures.py`: 8 passed.
   - Whole suite, `.venv/bin/pytest -q --ignore=tests/test_price_command.py --ignore=tests/test_market_scroll_overlay.py`:
     1 failed, 3405 passed, 46 skipped. The failure, `tests/test_game_tables.py::test_every_pinned_equipment_description_fits_the_table`,
     passed when run again on its own; this change touches nothing it reads. The two files left out fail to collect
     under plain `pytest` (`ModuleNotFoundError: No module named 'tests'`) at HEAD too (checked on a copy of HEAD's tests/),
     which is unrelated to this change; `.venv/bin/python -m pytest -q` on them, with the failed test and this item's tests,
     gave 55 passed.
   - `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
   - `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.

## What the plan or spec got wrong

Nothing in the design. The plan's step 4 assumed the whole suite would run clean under plain `.venv/bin/pytest -q`; it does
not, for the unrelated reason above.

## Records changed

None: `capabilities.yaml` declares no capability or taxonomy change, and none was made.
