# Implement round 1

Branch `reader-fixes`, worktree `.claude/worktrees/reader-fixes`.

## What was done

1. Tests first: `tests/test_curly_apostrophe.py`. Without the change 20 of its 23 tests failed. The other three guard the tables
   themselves and a title with another mark in the apostrophe's place.
2. Code, as the plan says: the tables are looked up with both apostrophes taken as one, and give their own spelling back.
3. The collection task `tasks/minimap-curly-apostrophe.yaml`.

## Measured

- No two names become the same: 377 titles, and 5,261 item names with their category, stay as many.
- Replay of all 7,028 recorded frames: 195,716 values compared with the branch before this item, none different. No recording is in
  one of the two maps or shows one of the five items, so there was no difference to look at.

## Test results

The full suite on 9d71678f, the last commit that changes code (main merged in): 5,143 passed, 117 skipped, none failed, in
14 min 41 s. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has 0 errors.

## What the plan or spec got wrong

The first draft of the test drew "Zelya's Home" on the full minimap. The full title's letters have no Z yet, so that map can be read
only from the minimized bar for now. The spec says so.

## Records changed

`leafpeek.capabilities/reading/more-panels` (gaps), `leafpeek.capabilities/game-data/maps`, `docs/game-data.md` and a release note.

## Decided here

- The five items got the same fix, not only a check, since the fault and the place to fix it are the same.
- Still open: how the game draws the curly apostrophe. The collection task waits for the owner to be in one of the maps.

## Rejections answered

None: first round.
