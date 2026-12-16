# Plan

1. Scan every Windows recording and report in the data folder with the `windows` font set. List each player-shop row whose
   shortened name alone names nothing (`items.shown_anywhere(shown)` is None). Check that the list is the spec's 45 and that
   each now reads with one name. Write it to `tests/fixtures/windows/tier-icons/dropped-rows.json`.
2. Cut rows 1, 3 and 4 of report-item-20261214-081847's shop window at `player_shop.ROW_PLACE` into
   `tests/fixtures/windows/tier-icons/`. Check by eye that only the picture, name and price show.
3. Tests in `tests/test_tier_icons.py`:
   - `test_windows_rows_read_with_their_tier` (criterion 3) and `test_the_windows_sold_rows_show_the_computed_sold_icons` (4);
   - `test_the_dropped_rows_are_the_measured_45` (1), runs everywhere;
   - `test_each_dropped_windows_row_is_named_by_its_tier` (2) and `test_the_windows_crops_are_the_report_s_own` (5), both
     `owner_data`, skipped without the recordings.
4. Run the whole Windows suite.
