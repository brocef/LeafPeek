# Plan

1. `leafpeek/builtin/player_shop.py`, `read_window`: drop the early return for fewer than six rows; read the bar always;
   `first` from the bar alone; `last` True for an empty row, else from the bar. Add the empty-row rule to the module's
   docstring (its end only; no short list recorded). Touch nothing else in the file: the working tree holds another
   item's change there (the own shop, the BUY ITEM check removed).
2. `tests/test_player_shop.py`: replace `test_a_list_shorter_than_the_window_is_seen_whole` with a helper that empties
   rows from a given one down, and tests for spec criteria 2-4; add a test on `m0-p2-dell-2-2026-12-03` frame 304
   (criterion 1), skipped when the recording is absent. No seller name or title in any test.
3. `tcw capabilities set reading/player-shops --field Gaps=...`, and the description's sentence on the scroll bar.
4. Run `.venv/bin/pytest -q tests/test_player_shop.py tests/test_debugger.py`, the full suite, `leafpeek check-rules
   leafpeek/`, `tcw validate`. Delete any crops made while measuring.
