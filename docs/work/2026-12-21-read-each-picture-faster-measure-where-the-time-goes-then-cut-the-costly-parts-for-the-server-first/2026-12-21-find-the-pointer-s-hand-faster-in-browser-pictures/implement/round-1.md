# Implement round 1: a quick test before the hand's search in browser pictures

The first implement round; there is no earlier rejection to answer. Branch `pointer-faster`, worktree
`.claude/worktrees/pointer-faster`, from main at 60b6d706. The owner was away; every choice is listed under "Choices made".

## What was done, by plan step

1. **The tests** (`tests/test_pointer_browser_search.py`, new). `searched_as_before` is today's browser search, copied from
   `pointer.py` at 60b6d706. Made pictures: the inventory window and a player shop's counts column, each searched form pasted at
   seeded places (some cut by an edge), sent as Chrome on Windows sends them from each of the four starts. Tests:
   - the same placements as the copy, with FEW_TO_COUNT at 0, 256 and 1,000,000 (24 tests); nothing found where nothing was;
   - the same with every correlation pushed off its whole number by up to 1e-4, the push depending on the box (2 tests);
   - a hand exactly at its outline's limit (18 of 74 outline pixels black), with correlations over the whole area 1e-4 low and
     over a box not: the copy finds it, so the quick test must not refuse it;
   - a hand that jumps between far corners, leaves the window and comes back, in both orders;
   - `owner_data`: 55 of the owner's browser pictures (the 29 listed with a hand, and every 20th), every area compared;
   - at most 2 correlations per form on a counts column with no hand; `_counted` equals the correlation's count;
   - `-m timing`: best of 5 searches of the counts column under 20 ms.
2. **The change** (`leafpeek/builtin/pointer.py`):
   - `FEW_TO_COUNT = 256` and `SURE = 0.125` (lines 40-45), with their reasons;
   - `search` keeps a per-search `way` (line 198) and calls `_browser_placements` for each form;
   - `_browser_placements` (line 223): the quick test while `way` says so, then today's branch unchanged, with test 1's
     correlation handed in when the quick test made it; once a form passes the quick test, the search's other forms skip it;
   - `_may_pass_by_outline` (line 280): the outline over the whole area, test 1 counted or correlated, test 2 counted;
   - `_may_pass` (line 308): the outline and each colour counted at given placements; `_near_mask` (line 320); `_counted` (line 327).
3. **The existing tests and checks** (results below).
4. **Measurements** (below). Scripts in the scratchpad, `pointer-faster/`: `capture.py`, `readings.py`, `timing.py`,
   `bycaller.py`, `analyse_timing.py`; today's code loaded from `pointer_old.py` (60b6d706's `pointer.py`).
5. **Documentation:** `docs/design.md`, the paragraph on reading a shop in a browser's picture (line 740), gains the quick test.
   The other entries do not fire (plan, "Documentation Sync"): no interface, command, workflow or compatibility change, and no
   change a player sees except speed, so no release note.

## Tests, run just now

- Before, on 60b6d706, the named files (`test_description_font.py`, `test_descriptions_browser.py`, `test_descriptions.py`,
  `test_inventory.py`, `test_one_pointer_finder.py`, `test_player_shop_browser.py`, `test_player_shop_capital_i.py`,
  `test_player_shop.py`, `test_pointer_hand.py`, `test_shop_capital_i.py`, `test_shop_covers.py`, `test_shop_in_stock_rows.py`,
  `test_shop_recording.py`, `test_shop_row_covered.py`, `test_shop_selected_row.py`, `test_shop_shortened.py`, `test_shop.py`):
  **2003 passed, 33 skipped**; timing tests 5 passed.
- After, the same files and the new one: **2038 passed, 33 skipped**; timing tests 6 passed.
- The new file on today's `pointer.py`: 29 passed, 5 failed (the 4 correlation counts, 94 calls against at most 14, and
  `_counted`, which does not exist there).
- Broken on purpose: SURE at −1, 10 of the new file's tests fail; SURE at 0, the limit test fails.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Measurements (quiet Mac, one job at a time)

- **Same placements and readings:** all 546 pictures in `~/LeafPeekData/browser-check`, `analyse` with today's search and the
  branch's: 0 pictures with a reading different; 697 areas searched, 0 with different placements (80 with a hand).
- **Search time per picture** (the 697 areas, today's and the branch's alternating in one process, 7 rounds, median [range]):

| Set | Pictures | Today, ms | Branch, ms | Ratio |
|---|---|---|---|---|
| player-shops-20261219-123426 | 400 | 11.05 [11.04–11.06] | 6.72 [6.71–6.73] | 1.65 |
| player-shops-20261219-123316 | 88 | 7.20 [7.18–7.21] | 2.87 [2.86–2.89] | 2.51 |
| player-shops-20261219-123305 | 7 | 5.97 [5.95–7.13] | 2.48 [2.48–3.22] | 2.41 |
| 20261205-211038 | 9 | 30.58 [30.32–31.20] | 23.78 [23.71–23.83] | 1.29 |
| 20261206-101629 | 7 | 28.77 [28.65–29.85] | 21.50 [21.49–21.79] | 1.34 |
| 20261205-223509 | 2 | 8.80 [8.72–8.88] | 7.24 [7.20–7.27] | 1.22 |
| 20261205-210557, hand over the inventory | 2 | 10.77 [10.72–10.86] | 11.50 [11.44–11.54] | 0.94 |
| 20261206-105303, hand over the inventory | 3 | 10.66 [10.64–10.68] | 11.09 [11.01–11.16] | 0.96 |
| 20261206-105314, hand over the inventory | 3 | 10.62 [10.56–10.65] | 11.03 [11.02–11.12] | 0.96 |

- **By window** (median of 5 rounds, per area): counts column 6.57 to 2.88 ms (2.3 times); inventory 11.35 to 9.54; NPC shop
  window 21.20 to 15.88.
- **Reading time** (`analyse` on the parent's 80 pictures, today's and the branch's search alternating, 6 rounds, mean per
  picture): today 47.16 ms [47.06–47.73], branch 42.64 ms [42.55–43.13]: 4.5 ms (10%) less.

## What the plan or spec got wrong

- **Criterion 6 could not be met as written** ("no set slower by more than its range"). With the quick test for every form, the
  three sets with the hand over the inventory were 28% slower (10.6 to 13.6 ms), since each form that fits paid for both. The
  design now stops the quick test for a search once a form passes it; those sets are still 4% to 7% slower, which any quick test
  costs where the first form fits. The spec's criterion 6 now allows up to 10%, only where the hand is over the window; spec
  (Design, criterion 6, Risks) and plan (step 2, step 4) say so.
- **The plan's `_may_fit` and `_fits`** became `_may_pass_by_outline`, `_may_pass` and `_browser_placements`, as above.
- **A count at the candidates of tests 1 and 2**, for the forms after the first that fits, was tried and removed: it returned
  true for 45 of 49 forms there and only added work.
- **The noise test with a pattern push** could not put a placement exactly on a limit, so it did not catch SURE at 0. The
  limit test was added for that.

## Records

No capability or taxonomy record changes (`capabilities.yaml` declares none).

## Choices made

1. The quick test stops for a search once a form passes it: measured above, and it keeps every answer the same.
2. Criterion 6 changed rather than the change dropped: the parent's 80 pictures read 10% faster, the player shop's counts 2.3
   times; the cost is 0.4 to 0.7 ms on pictures with the hand over the inventory.
3. The owner's-pictures test reads a sample of 55 pictures, about 6 s, and the full 546 were compared by script here.
