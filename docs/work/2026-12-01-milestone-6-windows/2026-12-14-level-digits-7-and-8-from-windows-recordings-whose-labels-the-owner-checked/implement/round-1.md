# Implement round 1

## What was done (a4b08b9)

1. The owner checked both labels in chat on 2026-12-14, from enlarged pictures of the badge alone:
   auto-new-level-digit-20261212-195503 frame 000020 is level 47, and auto-new-level-digit-20261213-164329 frame 000001 is
   level 48. Both were written into the recordings' labels and marked as checked by the owner.
2. `leafpeek build-templates --levels-only` with both frames printed "level digits added: 7, 8; confirmed: 4".
   `level.json` only gained lines; 0 to 6 are unchanged. Both recordings are described with the category
   `new-level-digit`.
3. Crops `tests/fixtures/status_bar/level-47.png` and `level-48.png`: the status bar only, 568x34. The level-47 one was cut
   from a 2560x1440 frame halved by taking every second pixel, as the badge is an exact double. The level-48 one is from a
   1366x768 frame. In both, the name's line is painted with level-40's empty one.
4. `test_the_level_digits_seen_on_windows_are_read` reads both crops at two window sizes with the windows set, because the
   job's letters are Windows'. Its 4 cases fail with the old `level.json`.

## Test results (Windows, a4b08b9)

- Criterion 3: over the ten auto-new-level-digit recordings, every frame whose level reads gives 47 or 48, as its label
  says. In the frames left unread (21, 18 and 25 in three recordings), the badge is covered.
- `test_status_bar`, `test_build_templates` and `test_status_bar_recordings`: 181 passed, 14 skipped.
- Whole suite: 2656 passed, 271 skipped, 0 failed.

## What the plan or spec got wrong

The new crops could not join the shared `EXPECTED` table: those tests read with the crossover set, and Windows' job letters
differ, so the job read as None. They got a test of their own that reads with the windows set.

## Autonomous decisions

None beyond the above. The labels are the owner's.
