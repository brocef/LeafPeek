# Implement, round 1

## What was done

1. **Measured** (spec, Design). In `capture-20261208-123013`, row 5 of the player shop, the J of "Jump" has 4 empty
   columns after the "p" of "Equip" (across the space) and 2 before the "u": the J keeps 0 columns on its left and 1 on
   its right. Of the twelve spacings tried (before -2..1, after 0..2), only 0 and 1 read the line, and it reads it whole.
   A sweep of all 6,741 frames in `~/LeafPeekData/recordings` found 1,455 J's with a measurable left side and 1,465 with
   a measurable right side, every one at 0 and 1; and 10 V's after a space (before 0) and 729 V's before a letter or a
   hyphen (after 1), every one matching the V's current spacing. The V is not changed.
2. **Tests** — `tests/test_names_font.py` (new): the measured gaps for ten short pieces ("p Ju", "k Ju", "n Je", "nJa",
   "hJo", "JR", "h Va", "Ve", "Vi", "V-"), read-back of four texts with V and J, a J moved one column either way leaving
   the text unread, and the spacing values themselves. The six J gap cases fail with the old spacing (checked by drawing
   them with `before -1, after 2`).
3. **The fix** — `leafpeek/builtin/templates/names.json`: the J's `before -1, after 2` becomes `before 0, after 1`.
4. **A newly read gain** — `tests/test_gains.py`: "Milk Jug" added to `ITEMS`. The full suite showed that the recordings
   gameplay-2026-12-03 and gains-bright now read that item's gain lines, which were left unread before. It is in the item
   table (ID 4031149, Etc), and the EXP and meso totals checked in the same test are unchanged.
5. **Capability** — `docs/capabilities/reading/player-shops`: the Gaps no longer give "(a J after a space, for one)" as
   an example; the rest of the text is as it was.

## Results

- `capture-20261208-123013`, row 5, read with `read_window`: "Pet Equip Jump Scroll: Intermediate", count 0, per bundle
  1, price 49999, sold. The title still reads as None.
- First full run (`.venv/bin/pytest -q`): 3 failed, 1131 passed, 4 skipped. The failures were the two gains recordings
  ("Milk Jug", fixed in step 4) and `tests/test_player_shop.py::test_the_rows_of_the_owner_s_captures[capture-20261208-123013]`,
  which expects None for row 5. This item may not edit that file (another change is editing it); the lead updates it to
  the reading above.
- `tests/test_gains.py` and `tests/test_names_font.py` after step 4: 43 passed.
- Second full run, after step 4: 1 failed (only the player shop row above), 1133 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Left open

- The expected row in `tests/test_player_shop.py` (for the lead).
- The sweep script and its output stayed in the session's scratch folder and were deleted; no crop of any recording
  was written.
