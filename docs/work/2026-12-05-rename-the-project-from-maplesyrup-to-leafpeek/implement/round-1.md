# Implement round 1: rename to LeafPeek

## What was done

1. `tcw work rename` on three items whose folder names carried the old name (`shut-leafpeek-down-…`,
   `a-server-package-that-serves-leafpeek-…`, and its part `the-rest-of-the-leafpeek-server-…`).
2. `git mv maplesyrup leafpeek`; the stale `maplesyrup.egg-info` deleted.
3. Text replaced in every tracked and untracked text file except this item's folder, in the spec's order, then
   `msy-server` → `leafpeek-server` (a planned taxonomy term in the server epic, missed by the first pattern).
   The TCW ID became `leafpeek` (`.tcw/tcw-config.yaml`). In this item's folder only the full-name prefixes changed.
4. Editable install redone: `.venv/bin/leafpeek` exists, `.venv/bin/maplesyrup` does not.
5. `~/MapleSyrupData` moved to `~/LeafPeekData`: 6696 files, 9206276 KB before and after.
6. Outside the repository: Claude's memory notes for this project now say LeafPeek.

## Test result

- Criterion 1: `git grep --untracked -Ii 'maple *syrup\|\bmsy\b'` outside this folder prints nothing.
- Criteria 2-4: `leafpeek --version` → `leafpeek 0.0.1`; `import maplesyrup` fails, `import leafpeek` works;
  `data_folder()` is `~/LeafPeekData`, or `LEAFPEEK_DATA`; `MAPLESYRUP_DATA` is ignored.
- Criterion 6: the first run, before the data folder moved, gave 530 passed, 49 skipped: the 45 extra skips are
  tests that use real recordings and found no `~/LeafPeekData`. After the move: 575 passed, 4 skipped (384 s), the same as before the rename.
- Criterion 7: `leafpeek check-rules leafpeek/` exits 0; `tcw validate` 0 errors.
- By hand: `leafpeek read gains-2560` reads level 42, EXP, HP, MP, name and job from the moved folder.

## What the plan or spec got wrong

- `tcw work rename` leaves the moved folders untracked, so a replacement over `git grep` (tracked files only)
  missed them; it needed `--untracked`.
- The plan ordered the data folder move after the test run; tests that use real recordings need it first.
- The spec's grep for criterion 1 also matches `msy-` inside names, which the plan's patterns did not cover.

## Rejections answered

None (first round).
