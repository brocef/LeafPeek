# Implement, round 1 (2026-12-21)

Branch `windows-descriptions`, worktree `.claude/worktrees/windows-descriptions`, after items A and B (this item needs B's "-"). No
rejection to answer: this is the first round.

## What was done, by plan step

1. **Failing tests**, all seen red with B's letters and the old border rule:
   - `tests/test_description_reports.py`, `test_a_long_scroll_name_ends_at_its_box_s_border`: the scroll crop as its 1366 × 768 frame.
     Failed with `unreadable`.
   - Same file, `test_the_hand_over_the_end_of_a_long_name_never_changes_it`, one case per hand form (9): the hand at 120 places over the
     name's end and the border, read with `_name`. Failed in all 9 (the name did not read even without the hand).
   - `tests/test_descriptions.py`, `test_a_name_ends_at_the_border_of_a_box_wider_than_usual`: a made 1280 × 720 picture, the name in the
     Mac's letters ending 9 columns before a white border column at 318, white beyond. Failed: nothing read.
2. **The rule.** `leafpeek/builtin/descriptions.py`: `SEE_THROUGH = (228, 280)` became `BORDER_FROM = 228`, and `_first_line` takes the
   first column from there on that has the colour in every row, with the next column free of it, as the border. Comment and docstring say
   why. All tests of step 1 then passed.
3. **Documentation Sync.** Release note
   `docs/release-notes/upcoming/2026-12-21-windows-descriptions-find-a-use-item-s-description-a-scroll-no-stats-block-at-1366-768-whose-bold-name.md`.
   Not fired: `docs/compatibility.md` (no system, size or row changes), the capability's wording (see the spec), and the rest.

## Also checked, outside the suite

Every form of the pointer's hand at every place over the scroll's box top (left -32 to 344, top -31 to 13, so over the whole name and
the border): 48,751 readings right, 103,934 none, 0 wrong.

## Test results (run just now)

- `tests/test_description_reports.py tests/test_windows_bold.py tests/test_windows_bold12.py tests/test_descriptions.py
  tests/test_descriptions_browser.py tests/test_equipment_numbers.py tests/test_description_font.py tests/test_browser_names.py
  tests/test_tasks.py`, `-n 4`: **763 passed**; their timing tests, `-m timing -n 0`: **4 passed**.
- Every other test file that uses the description reader: `tests/test_bold_edge.py tests/test_curly_apostrophe.py tests/test_debugger.py
  tests/test_font_sets.py tests/test_game_tables.py tests/test_glyphs.py tests/test_inventory.py tests/test_learning.py
  tests/test_reading_privacy.py tests/test_samples.py tests/test_scroll_price_hover.py tests/test_scroll_verdict.py
  tests/test_shop_capital_i.py tests/test_windows_fonts.py tests/test_shop_covers.py tests/test_market_analyzer.py`, `-n 4`:
  **1051 passed**; their timing test: **1 passed**.
- The owner's data was present, so the `owner_data` tests ran. All on this Mac; not run on Windows.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0). `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec's criterion 3 put the made picture's border at 326; in the Mac's letters the name is narrower, so the test puts it 9 columns
  after the name's end (318), which keeps the case the same: beyond 282, and 9 empty columns from the name.
- The made-picture test cannot use the `picture()` helper for the name: it draws a name in 220 columns, too few for this one. It uses the
  helper for the scenery and draws the dot and the name itself.
- Nothing else.

## Records changed

None: `capabilities.yaml` declares no change.
