# Implement round 1: keep a broken settings file with a move that never replaces a file

The first implement round; there is no earlier rejection to answer. The work is not committed yet (on top of d3cdedf).

## What was done, step by step

1. Plan step 1, the tests, in `tests/test_settings.py`: added `import errno`, `import re` and `from pathlib import Path`;
   added `test_a_broken_file_is_kept_under_the_next_name_when_one_appears_before_the_move` and
   `test_a_broken_file_on_a_disk_without_hard_links_is_left_where_it_is_and_not_written_over` as the plan gives them; and
   changed `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` to refuse `os.link` in `leafpeek.plugin`
   instead of `Path.rename`. Run before the code change, `.venv/bin/pytest -q tests/test_settings.py` gave
   `3 failed, 129 passed`, the three failing for the reasons the plan names:
   - the adjusted test: `len(problems) == 1` was false (0), because the rename still succeeded;
   - the new "appears before the move" test: the file made in between held the broken text instead of `"other"`, so
     `Path.rename` had written over it;
   - the new "disk without hard links" test: `len(problems) == 1` was false (0), because `os.link` was never called.
2. Plan step 2, the move, in `leafpeek/host/settings.py`: imported `_move` from `leafpeek.plugin` with the comment the
   plan gives; replaced the name loop and `self.path.rename(copy)` in `File._refresh` with the loop from the plan (same
   names, same message, the next number on `FileExistsError`); added the sentence to the docstring of `_refresh`.
3. Checked that `grep -n "rename" leafpeek/host/settings.py` prints nothing (acceptance criterion 1).

## Test result (run just now)

- `.venv/bin/pytest -q tests/test_settings.py tests/test_host_settings.py`: `161 passed` (criteria 2, 3 and 4).
- `.venv/bin/pytest -q`: `1818 passed, 4 skipped in 319.82s`.
- `.venv/bin/leafpeek check-rules leafpeek/`: `No forbidden names found.`, exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`, exit 0.

## What the plan or spec got wrong

Nothing found. The line numbers in the plan matched commit d3cdedf (the code had not moved since 5ef706a), the three
tests failed exactly as predicted before the change, and the code went in as written. Not tried, as the plan says: a
real second program making the name at the same instant, and a real FAT or exFAT disk; the tests stand in for both.

## Records changed

None. `capabilities.yaml` lists no capability or taxonomy change, and none was needed: the file names and the message
are the same as before. Documentation Sync: `AGENTS.md`, `CLAUDE.md` and `tcw work docs` name no entry this change
fires; `docs/plugins.md:80` describes the `<name>.broken-<time>.yaml` copy, whose names do not change.

## Rejections answered

None; this is the first round.
