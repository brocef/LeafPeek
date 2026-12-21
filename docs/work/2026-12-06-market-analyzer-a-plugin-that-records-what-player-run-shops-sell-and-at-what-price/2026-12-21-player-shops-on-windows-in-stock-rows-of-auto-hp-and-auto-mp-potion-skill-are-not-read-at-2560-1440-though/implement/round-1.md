# Implement round 1

Branch `in-stock-rows`, worktree `.claude/worktrees/in-stock-rows`. It answers no rejection, since this is the first round.

## What was done

1. **Tests:** `tests/test_shop_in_stock_rows.py`, 20 tests.
   - Each crop is halved and placed one column right of `ROW_PLACE`, then read with `read_window` under the `windows` set.
   - `test_every_row_reads`: the three lists and two single rows, against spec criterion 1. For a single row, only its first
     row is compared; the black below it reads as None.
   - `test_the_crops_are_placed_where_the_reader_saw_them`: the boundary pair falls at window columns 40-41, as
     `row-bazlud.png`'s does at its own place.
   - `test_the_icon_s_cream_beside_the_count_is_not_the_hand`: 20 hand-coloured pixels, and `hand_hides` is False.
   - `test_the_hand_s_colours_touch_only_black_white_or_its_own`: one test for each of the 9 hand forms.
   - **Before the fix:** 5 failed and 15 passed.
     - The failures: thumb 124, thumb 62, both single rows, and the `hand_hides` test.
     - Each failing list read `None` for every in-stock row; thumb 62 kept its sold row 6.
   - I saw this twice: first with the hand-picture test spelling the colour list inline, and then with the final file against
     `slots.py` set back to `HEAD` (only `BESIDE_HAND` added from outside). Both runs printed `5 failed, 15 passed`.
2. **The rule:** in `leafpeek/builtin/slots.py`.
   - Added `BESIDE_HAND` and `_hand_like`.
   - `hand_hides` now counts only `_hand_like` pixels for `HIDES` and `HAND_BODY`, in the game's own pictures.
   - The browser branch is the old code, only moved.
3. **The wider tests:** all passed. The figures are under "Test results" below.
4. **README:** `tests/fixtures/windows/in-stock-rows/README.md` now says the crops are one column off, with the evidence, and
   that every row reads.
5. **Documentation:**
   - `docs/design.md`, line 862;
   - the shared gap sentence of the capabilities `reading/inventory`, `reading/shops` and `reading/player-shops`;
   - a `## Fixed` release note.
   - Compatibility, items and the rest do not fire, as the plan says.

## Test results (run just now, in the worktree)

- `pytest -q` on these files: 1363 passed, 33 skipped.
  - test_player_shop, test_player_shop_browser, test_player_shop_capital_i;
  - test_shop_covers, test_shop, test_shop_row_covered, test_shop_selected_row, test_shop_shortened, test_shop_capital_i,
    test_shop_recording;
  - test_inventory, test_learning and test_shop_in_stock_rows.
  - The skips are tests whose real pictures from Chrome or the Mac are not on this machine.
- The timing test in those files, `-n 0 -m timing`: 1 passed.
- The other files that use `slots`: 865 passed, 46 skipped.
  - test_browser_cooldown, test_cooldown, test_pointer_hand, test_items, test_tier_icons, test_learn_pictures;
  - test_engine, test_windows_fonts, test_browser_share, test_chrome_like, test_browser_names, test_font_sets.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- **The single-row crops.** The plan compared their whole reading. Below a single row the test window is black, which reads
  as None rather than "", so the test compares only the rows the crop holds.
- The spec held as written.

## Records changed

The Gaps of `reading/inventory`, `reading/shops` and `reading/player-shops`, as `capabilities.yaml` declares. No taxonomy
change.
