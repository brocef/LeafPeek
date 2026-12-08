# Implement, round 1

## What changed

- `leafpeek/builtin/player_shop.py`, `read_window`: the early return that set both ends True for a list with an empty row
  is gone. The bar is read always; `first_row_visible` comes from it alone (top: True, elsewhere: False, unread: None);
  `last_row_visible` is True for an empty row, else from the bar. The module's docstring states the rule and that no
  list short enough to need no scrolling has been recorded. Nothing else in the file was touched (the working tree holds
  another item's change there: the own shop, the BUY ITEM check removed).
- `tests/test_player_shop.py`: `test_a_list_shorter_than_the_window_is_seen_whole` replaced by a helper `_emptied` and
  `test_an_empty_row_shows_the_end_and_the_scroll_bar_the_start` (criteria 2 and 3),
  `test_an_empty_row_with_the_scroll_bar_covered_shows_only_the_end` (criterion 4), and
  `test_the_player_s_own_shop_scrolled_to_its_end_does_not_show_its_start` on `m0-p2-dell-2-2026-12-03` frame 304,
  skipped when absent (criterion 1). No seller name or title is written.
- `reading/player-shops`: Gaps (via `tcw capabilities set`) and the description's scroll bar sentence.

## Measurements

See the spec's Problem section: frame 304 has the thumb exactly at the bottom (186) with the pointer on track lines
106-126, so the bar is unread; the sweep of all 6,741 recorded frames found no other frame with an empty row and no bar
without a thumb. The crop made to look at frames 302-306 was deleted.

## Checks

- `.venv/bin/pytest -q tests/test_player_shop.py`: 38 passed (one run of it with `tests/test_debugger.py` had 3 failures
  in `test_the_player_s_own_shop_is_shown_as_theirs_in_another_colour`, another agent's Debugger change in progress;
  they passed in the full run afterwards).
- Full suite: 1156 passed, 4 skipped, 1 failed:
  `tests/test_status_bar_recordings.py::test_nothing_is_read_wrongly_when_part_of_the_status_bar_is_covered`,
  `KeyError: 'character_name_folded'`, from another agent's uncommitted change to `leafpeek/builtin/status_bar.py`; not
  this item's.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Open

- The Debugger has no wording for (None, True) and shows "part of the list unknown" (`PART_SHOWN` in
  `leafpeek/plugins/debugger/main.py`); left to the agent working there or a separate item.
