# Implement, round 1

Follows `../plan/plan.md` step by step.

## What changed

1. Templates: `leafpeek/builtin/templates/player-shop-track.png` (the empty track's one row, 25 by 1) and
   `leafpeek/builtin/templates/player-shop-thumb.png` (the thumb, 25 by 25), cut from `capture-20261208-123008`
   frame 1 at window x 204 to 228, y 200 and y 168 to 192. Only grey and blue bar pixels; no text.
2. Reader, `leafpeek/builtin/player_shop.py`: `TRACK = (204, 168, 25, 211)`; `_bar()` loads the two templates;
   `_scrolled(window)` returns the thumb's height on the track when the track is exactly the empty track with one thumb,
   else None; `PlayerShop` gains `first_row_visible` and `last_row_visible` (`bool | None`, default None), which
   `read_window` sets as plain booleans (height 0 and height 186). The module's description of the value form names
   them.
3. Debugger, `leafpeek/plugins/debugger/main.py`: `PART_SHOWN`, and the `player_shop` drawer's first line ends with
   "start of the list shown", "end of the list shown", "middle of the list shown", "start and end of the list shown" or
   "part of the list unknown". It reads the fields with `.get`, so an older value still draws.
4. Capability `reading/player-shops`: description names the new reading; gaps name the uncaptured short list, the thumb
   that might stop short of an end, and that the rows' place in the list is not known.

The Market Analyzer is not changed; `rows_of` reads only `"rows"` and gives the same rows (tested).

## Tests

- `tests/test_player_shop.py`: the four captures (criteria 1 and 2); the pointer's own pixels (those that differ between
  -123018 and -123008 beside the buttons) pasted over the track at seven heights (criterion 3); the thumb moved to height
  93 (criterion 4); a track with no thumb (criterion 5); `plain` and `rows_of` (criterion 6); a `PlayerShop` built
  without the fields (criterion 7).
- `tests/test_debugger.py`: the drawer's lines for all five cases (criterion 8).
- `.venv/bin/pytest -q tests/test_player_shop.py tests/test_debugger.py`: 45 passed.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- Whole suite (`.venv/bin/pytest -q`, with other agents' changes in the tree): 1115 passed, 4 skipped, 3 failed, none
  from this change. `test_the_rows_of_the_owner_s_captures[capture-20261208-123013]`: its last row is now read as
  "Pet Equip Jump Scroll: Intermediate" because of the font's J work done at the same time, where this test expects None.
  `test_gains.py::test_the_messages_of_a_recording_are_counted_once[gameplay-2026-12-03]` and `[gains-bright]`: an extra
  item "Milk Jug", most likely from the same font work (an uncommitted change to a letter's spacing in
  `leafpeek/builtin/templates/names.json`); neither test reads player shops.

## Left open

- A shop with six rows or fewer has never been captured (QA scenario 5). Read as unknown unless its bar shows a thumb.
