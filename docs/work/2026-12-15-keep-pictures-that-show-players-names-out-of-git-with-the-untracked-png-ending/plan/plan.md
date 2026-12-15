# Plan: keep pictures that show players' names out of Git with the `.untracked.png` ending

The spec is beside this file. Each step leaves the suite passing. README.md, CONTRIBUTING.md and LICENSE are not touched
(another item is changing them in the same working tree); AGENTS.md and docs/recordings.md also carry that item's
uncommitted edits on other lines, which this item keeps as they are.

## Steps

1. **Tests first** (creates `tests/test_untracked_pictures.py`, `tests/untracked_pictures.py`). Write:
   - `test_no_tracked_file_ends_in_untracked_png`: skips without `git`, or when `git rev-parse --show-toplevel` is not the
     repository's folder; otherwise asserts `tracked_untracked_pictures(ROOT)` is empty, listing any found.
   - `test_a_forced_picture_is_found`: in a new Git repository under `tmp_path`, writes `a/b.untracked.png` and `c.png`,
     runs `git add -f`, and asserts the check returns exactly `["a/b.untracked.png"]`.
   - `test_the_ending_is_ignored_everywhere`: `git check-ignore` exits 0 for `x.untracked.png` and
     `tests/fixtures/deep/x.untracked.png` (neither file exists), and exits 1 for `tests/fixtures/x.png`.
   - The helper's three tests: an existing picture is returned; a missing one skips with its name in the reason; another
     ending raises `ValueError`.
   Done when the ignore test fails (red) before step 2, and the rest pass.
2. **`.gitignore`**: add `*.untracked.png` with a comment, under the recordings comment. Done when step 1's ignore test
   passes and `git check-ignore -v tests/fixtures/x.untracked.png` prints that line.
3. **Documents**: docs/design.md section 14.5, docs/recordings.md step 4, AGENTS.md "Working here" (CLAUDE.md is a link
   to it). Each says: a picture that shows players' names may sit inside the repository's folders only if its name ends in
   `.untracked.png`, which Git ignores and a test checks; whole frames stay in the data folder; a test using such a
   picture calls `untracked_picture` in tests/untracked_pictures.py so it skips where the picture is absent. Done when
   `grep -n untracked.png` finds the rule in all three files.
4. **Checks**: `.venv/bin/pytest -q`, `tcw validate`, `.venv/bin/leafpeek check-rules leafpeek/`.

## Documentation Sync

AGENTS.md has no Documentation Sync section and the project declares no `work.documentation` (`tcw work docs`), so no
entry fires. The documents this change must update are step 3's, named by the request.

## Verification

- Step 1's forced-file test proves the tracked-file check would catch a `git add -f`; it is run in a temporary repository
  so this repository's index is never changed.
- That the documents read clearly is checked by review, not by a test.
