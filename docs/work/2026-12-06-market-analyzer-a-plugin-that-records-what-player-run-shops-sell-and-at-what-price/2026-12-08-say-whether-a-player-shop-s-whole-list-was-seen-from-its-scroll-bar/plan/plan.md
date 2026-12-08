# Plan: say whether a player shop's whole list was seen, from its scroll bar

Spec: `../spec/spec.md`. Every step ends with `.venv/bin/pytest -q tests/test_player_shop.py tests/test_debugger.py` passing.

## Steps

1. **Templates.** Cut, from `capture-20261208-123008` frame 1 (window corner (422, 152)), the empty track's one row
   (window x 204 to 228, y 200) and the thumb (x 204 to 228, y 168 to 192). Save them as
   `leafpeek/builtin/templates/player-shop-track.png` (25 by 1) and `leafpeek/builtin/templates/player-shop-thumb.png`
   (25 by 25). They hold only the bar's grey and blue pixels, no text. Done when both files exist with those sizes and the
   thumb's rows differ from the track's row.
2. **Reader.** In `leafpeek/builtin/player_shop.py`: a constant `TRACK = (204, 168, 25, 211)` (x, y, width, height); a
   function `_scrolled(window)` returning the thumb's height on the track (0 to 186) when the track is exactly the empty
   track with one thumb at that height, else None; two fields `first_row_visible` and `last_row_visible` on
   `PlayerShop`, both `bool | None = None`, set by `read_window` as plain Python booleans; the module's description of the
   value form updated. Tests in `tests/test_player_shop.py` for acceptance criteria 1 to 7. Done when they pass.
3. **Debugger.** In `leafpeek/plugins/debugger/main.py`, the `player_shop` drawer's first line gains which part of the
   list is shown ("start and end of the list shown", "start of the list shown", "end of the list shown", "middle of the
   list shown", or "part of the list unknown"), read with `.get` so a value without the fields still draws. A test in
   `tests/test_debugger.py` for criterion 8. Done when it passes.

## Documentation Sync

4. `docs/design.md` and `docs/plugins.md` do not describe the player shop value's fields (checked with grep), so they do
   not change. The capability `docs/capabilities/reading/player-shops` changes with `tcw capabilities set`: its body
   names the new fields, and its gaps name a list of six rows or fewer (never captured, read as unknown) and a thumb that
   might stop short of an end. `tcw validate` passes.

## Verification

5. `.venv/bin/pytest -q` (whole suite, in the background) and `.venv/bin/leafpeek check-rules leafpeek/`. Any failure of
   `-123013`'s rows from the font's J work done at the same time is named, not fixed here.
6. Not checkable by tests: a shop with six rows or fewer, and the pointer actually over the bar in the game. Both are in
   the QA plan.
