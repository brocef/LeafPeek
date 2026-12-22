# Plan

The rule is one constant and two comparisons. Most of the work is in the tests, whose made rows begin 4 columns too far left.

## Steps

1. **Draw made rows at the game's column.** No product code changes, and the tests pass before and after, since today's code reads a line wherever it begins.
   - `tests/test_player_shop_browser.py`: `drawn` writes both lines 4 columns further right. In `test_what_is_nearly_the_background_is_seen_over_a_name` the strip moves with them.
   - `tests/test_shop_row_covered.py`: `draw_row` takes the column its text begins at, 0 by default; `players` gives 4. The NPC shop's rows stay as they are.
   - `tests/test_descriptions.py`: the helper that draws a player's shop draws its rows with `start=4`.
   - Done when these three files pass with the product code as it is (they did in a copy: 732 passed, 33 skipped).

2. **A price line must begin there** (criteria 1, 3 and 4).
   - `tests/test_player_shop_browser.py`: a test for the strips over "690 for 49 mesos" and "11 for 386 mesos", every way; one for the game's own pictures; one with a visible cover over the line's end.
     See each fail: they read 90 and 1 per bundle.
   - `tests/test_player_shop_browser.py`, for criterion 2: the strips over "Mana Elixir" and "Forked Spear", every way, and "Mana Elixir" in the game's own pictures. See them fail with "Elixir" and "Spear".
   - `leafpeek/builtin/player_shop.py`: `ROW_PEN = 4` beside `TITLE_PEN`, with what was measured. `_row_text` passes it to `_only` as `start`; `_complete` returns None when the text begins elsewhere. One check serves
     both kinds of line, so they are not split.
   - The same file's opening text and the docstrings of `_row_line` and `_complete` say so.
   - The three test files use `player_shop.ROW_PEN` instead of 4.
   - Done when the new tests pass, and so do the test files that name the player's shop.

3. **Compare the real pictures** (criterion 5).
   - Run `tools/measure_browser_player_shops.py` with `--out` on each of the three folders, on main and on the branch. Done when each pair of files is the same.

4. **Records** (criterion 7).
   - `docs/capabilities/reading/player-shops/tcw-capability.yaml`: in the Gaps, a cover of the row's own colour over a line's beginning leaves the row unread; it can still make a 3 of an 8, and can cut a name's end so
     that another item is read (487 of 5,250 names could give one).
   - Done when `tcw validate` has no errors.

## Documentation Sync

- `docs/design.md`: the player shop in section 6 [Design-Decision].
- `docs/compatibility.md`: the row for player shops from Chrome on Windows says what a cover of the row's colour can still do [Compatibility].
- `docs/release-notes/upcoming/2026-12-22-player-shops-from-a-browser-a-pale-strip-can-hide-the-first-digits-of-a-price-line-so-a-price-reads-too-low.md`: a note under `## Fixed` [User-Visible].
- No other entry fires: no command, setting, message or interface changes.

## Verification

- The test files that name the player's shop with `-n 2`, `check-rules leafpeek/`, and `tcw validate`.
- Tests cannot show that LeafPeek's own capture on Windows begins at the same column: QA looks at it there.
