# Plan: a sold row has its price on the game too, in a dark label

"Criterion N" is the spec's. Work in the worktree `sold-rows`. `MA` stands for `leafpeek/plugins/market_analyzer`. Names in tests are made up.

1. **The tests first, seen failing.** In `tests/test_market_row_values.py`:
   - `test_rows_that_show_no_values` keeps only the unread row, in both kinds of shop.
   - New, under a heading that names this item: a sold row's words, place and colours, beside rows for sale that stay as they were (criteria 1 to 3); the
     counts of deals with sold rows at 10 and at 5,000 against 1,190 (4); the own shop, and its dialog (5); for sale, then sold (6); covered, and
     under a description (7); the three settings (8); text sizes 1, 1.32, 2 and 2.5, and the area's edges (9); the contrast and the look's names (10, with
     `contrast` from `tests/test_look.py`).
   - **Tests that nothing is drawn** (the dialog in 5, the description in 7, `show_values` off in 8) first assert that the dark label is there, and then that it goes.
   - Some parts pass without the change and guard it: the rows for sale beside a sold one (3), the counts of deals (4) and those three. See each fail by breaking
     its rule in step 2's code once.
   - `test_rows_with_nothing_to_show_get_no_label_and_the_others_keep_theirs` (`tests/test_market_deals.py:189`) says that a sold row gets no label. It would stay
     green only because its area is 300 pixels wide and the label does not fit. Take the sold row out of it.

2. **The code,** in `MA/main.py` only:
   - Beside `OWN_TEXT`: `SOLD_TEXT, SOLD_BACKING = look.colour("vellum").hex, look.colour("bark").hex`.
   - `Analyzer.rows`, the loop over `judged`: a sold row is no longer passed over. Its percent is None and its own words are `()`; its values are as for any row.
   - `_beside_row` takes `sold: bool = False` and draws the values in the sold colours when it is set. Nothing else in it changes, so a mark in the percent's
     place (the hover item) can be added without touching this.
   - The module's description at the top and `_beside_row`'s say what a sold row shows.
   - Done when step 1's tests and `tests/test_market_*.py` pass, but for the kept drawings of step 3.

3. **The kept drawings.** `test_the_game_s_drawings_and_the_panel_are_as_before_the_page_of_ui_parts` (`tests/test_market_deals.py`) compares with
   `tests/data/market-drawings.json`, which has sold rows in nine of its drawings.
   - Before writing it again, compare old and new: each of the nine gains one shape, `1,000, market 1,000` in the sold colours; no shape is lost and no panel
     differs. The trial copy gave exactly this: `git diff --numstat` must show 90 lines added and 0 removed for that file.
   - Write it again: `PYTHONPATH=<worktree>:<worktree>/tests /Users/brian/Projects/LeafPeek/.venv/bin/python <worktree>/tests/test_market_deals.py`.
   - Correct the comment at `BEFORE`: the file now also holds this item's sold rows.

4. **Documentation Sync,** in the same change:
   - `docs/design.md`, after "The same in the player's own shop": a paragraph "Sold rows" (decided 2026-12-22): what is shown, why no percent, the colours and why.
   - `README.md`, "Market Analyzer": one sentence. `docs/plugins.md`, the Market Analyzer's row of the table: the same in a few words.
   - `docs/capabilities/plugins/market-analyzer/description.md`: sold rows, in the part on the recorded price and the market value.
   - `docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-shows-a-sold-row-s-price-too-in-a-darker-label.md`: `## New`, for players.
   - Not needed: `docs/look.md` and `look.json` (no value changes), `docs/compatibility.md` (no limit changes), `plugin.yaml` (its words stay true).

5. **Checks:** `tests/test_market_*.py`, `tests/test_look.py` and `tests/test_web_panel.py`; `check-rules leafpeek/`; `tcw validate`. The orchestrator runs the
   full suite, and the Windows session runs it there before the merge.

## Verification

What no test can say is whether the label looks right.

- **On the Mac:** draw the made-up shop with the finished code and `sample_picture`, in memory, for both kinds of shop at text sizes 0.6, 1 and 1.5. Look at it
  beside the picture the spec was judged by. It is not committed.
- **On Windows:** the same drawing with Windows' own text, by the Windows session.
- **In the game:** the owner, by the QA plan's three steps.
