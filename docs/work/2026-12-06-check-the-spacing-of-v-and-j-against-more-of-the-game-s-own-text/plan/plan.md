# Plan: Check the spacing of V and J against more of the game's own text

The measurement is already done (spec, Design). The plan is three small steps; the tests pass after each, apart from the
one expected row in `tests/test_player_shop.py`, which this item may not edit (another change is editing that file).

## Steps

1. **Pin the measured gaps in tests.** Create `tests/test_names_font.py` with the gaps of spec criterion 2, the
   one-column-off check of criterion 3, and a check that `texts` reads back "Pet Equip Jump Scroll", "Bronze Viking
   Helm", "Jump" and "Vi". Done when the J cases fail against the current font (proving they test the J's spacing) and
   the V cases pass (proving the V is already right).
2. **Correct the J.** In `leafpeek/builtin/templates/names.json`, change the J's `"before": -1, "after": 2` to
   `"before": 0, "after": 1`. Done when `tests/test_names_font.py` passes, and reading `capture-20261208-123013` with
   `player_shop.read_window` gives the row of spec criterion 4 and a title of None.
3. **Run every reader's tests.** `.venv/bin/pytest -q` (in the background; about 4 minutes) and
   `.venv/bin/leafpeek check-rules leafpeek/`. Done when the only failure is
   `test_the_rows_of_the_owner_s_captures[capture-20261208-123013]`, at row 5, with the reading of criterion 4; that
   reading goes to the lead, who updates the test. The two gains recordings now also read the item "Milk Jug": add it to
   `ITEMS` in `tests/test_gains.py` (spec criterion 7), after checking that it is in the item table and that the EXP and
   meso totals checked before that line still pass.

## Documentation Sync

- `CLAUDE.md` has no documentation entries and `tcw work docs` reports none declared.
- `docs/capabilities/reading/player-shops`: its Gaps lose the "(a J after a space, for one)" example, with
  `tcw capabilities set reading/player-shops --field Gaps=...`, keeping the rest of the text exactly as it stands then
  (another change is editing the same record, so read it just before setting it).
- `docs/design.md` and `docs/recordings.md` say nothing about the V's or J's spacing (searched for "spacing", "Viking"),
  so they do not change.

## Verification

- The tests cannot use the capture (recordings stay out of the repository), so criterion 4 is checked by hand with
  `read_window` on the capture, and through the expected failure in step 3.
- The sweep of all recordings for V and J (spec, Design) was a one-off script in the session's scratch folder; its result
  is in the spec. No crop of any recording was written to disk.
