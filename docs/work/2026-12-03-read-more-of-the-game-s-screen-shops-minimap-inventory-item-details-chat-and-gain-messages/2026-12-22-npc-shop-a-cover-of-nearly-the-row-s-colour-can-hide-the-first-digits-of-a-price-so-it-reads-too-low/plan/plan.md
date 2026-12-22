# Plan

The rule is one constant and one changed line. Most of the work is in the tests, whose made rows begin one column too far left. Every step was tried in a copy outside the repository.

## Steps

1. **Draw made rows at the game's column.** No product code changes. The tests pass before and after, since today's code reads a line wherever it begins.
   - `tests/test_shop.py`: `write` draws with `start=1`.
   - `tests/test_shop_row_covered.py`: `npc` gives `draw_row` `start=1`; its default of 0 then has no user, so the argument loses its default.
   - `tests/test_shop_selected_row.py`: `rewrite` writes one column further right.
   - `tests/test_shop_capital_i.py`: `window_of` draws both lines with `start=1`, and `fits` measures with the same.
   - `tests/test_font_sets.py`: the text whose reading is kept (`test_the_text_caches_are_kept_apart_by_set`) is drawn with `start=1`.
   - Done when these five files pass with the product code as it is.

2. **A line must begin there** (criteria 1 to 4).
   - First the tests, and see each one fail:
     - `tests/test_shop.py`: a helper that hides a line's beginning; the strips over "24," and "Mana ", in four shades, on both sides, every way; the same in the game's own pictures, on a plain row and
       on the player's chosen one; and over "1," of a rechargeable star's price. Draw and read with the same set of letters.
     - `tests/test_shop_selected_row.py`: the same over the white text of the row chosen in the stock.
     - Today they read 500 and "Elixir". A trial version failed in all 138 cases, and passed with the rule.
   - Then `leafpeek/builtin/shop.py`: `ROW_PEN = 1` beside `WIDTH`, with what was measured. `_text` calls `font().texts(pixels, start=ROW_PEN, limit=2)` and no longer cuts off the empty columns.
     It also refuses a text that begins with a space (added while building: the font's space can explain a hidden beginning), with a test that draws a name at every
     other column in both sets of letters.
   - The same file's opening text and the docstring of `_text` say so.
   - The five test files use `shop.ROW_PEN` instead of 1.
   - Done when the new tests pass, and so do the 59 test files that name the shop.

3. **Compare the real pictures** (criterion 5).
   - Compare the `shop` value of every recorded frame and browser picture on main and on the branch. The trial's script did it in 70 seconds a tree, with two worker processes.
   - Done when none of the 7,078 differs.

4. **Records** (criterion 7).
   - `docs/capabilities/reading/shops/tcw-capability.yaml`: in the Gaps, a cover of the row's own colour, or in a browser's pictures of nearly it, over a line's beginning leaves the row unread; it can still
     make a 3 of an 8, and hide a name's end. A total whose beginning or end is hidden by white still reads too low.
   - Done when `tcw validate` has no errors.

## Documentation Sync

- `docs/design.md`: the NPC shop in section 6 [Design-Decision].
- `docs/compatibility.md`: the row for NPC shops from Chrome on a Mac says what a cover of the row's colour can still do [Compatibility].
- `docs/release-notes/upcoming/2026-12-22-npc-shop-a-cover-of-nearly-the-row-s-colour-can-hide-the-first-digits-of-a-price-so-it-reads-too-low.md`: a note under `## Fixed` [User-Visible].
- No other entry fires: no command, setting, message, plugin interface or way of learning changes.

## Verification

- The test files that name the shop with `-n 2` (about 7 minutes), `check-rules leafpeek/`, and `tcw validate`.
- Tests cannot show that every kind of row in LeafPeek's own capture on Windows begins at this column; five kept rows do. QA looks at the others there.
