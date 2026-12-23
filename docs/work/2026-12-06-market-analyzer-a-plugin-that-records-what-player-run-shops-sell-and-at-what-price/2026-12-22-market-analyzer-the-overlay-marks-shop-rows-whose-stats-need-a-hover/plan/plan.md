# Plan: a mark beside shop rows whose stats need a hover

"Criterion N" is the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. Work in the worktree `hover-mark`, after the code of the sold rows' item is merged into it.
Names of players in tests are made up.

**Two parts, each reviewed and merged by itself.** Part 1 gives the owner the mark, checks and their storing. Until part 2, a later visit asks again. Part 2 knows the
shop again and finds the checks part 1 stored, so no hover is lost by the order.

## Part 1: the mark

1. **Tests first, seen failing:** `tests/test_market_checks.py`, new, with the stand-ins of `test_market_analyzer.py` and `test_market_scroll_overlay.py`.
   - The mark's words, place and colours, and which rows have one (criteria 1, 2, 10); the contrast with `contrast` from `tests/test_look.py`.
   - The tie: two pictures, repeats, every height, the edge, the bar, no name, alike rows (3 to 8). The heights go through `Analyzer.rows`, not `pair` alone.
   - Section 4's table (9, without the later visits), the setting and open descriptions (11), the database (12), the page and the hints (13).
   - **Tests that something is absent** first assert that it is there, or have a partner that differs in one thing and shows it.

2. **`MA/checks.py`, new,** which knows nothing of drawing. Tested by itself in the same file.
   - `needs_hover(name)`: any piece of `equipment.of(name)` with `slots != 0`.
   - `Check`, frozen: `stats` as (name, total, added), `slots`, `improved`, `gender`, `type`, `read`. A key is (name, price, per_bundle).
   - `Places`: the rows known at each place of the list, by the bar's position, or for the whole list once it was in sight whole (spec section 3, rule 5).
   - `tie(points, places, numbers)`: the row's number and whether the numbers fit, or why there is no row: "edge" or "not certain".
   - `Checks`: the checks, the tried rows, how many alike and how many sold were seen of each key. `see(rows, whole)`, `add(key, check, spot)`, `state(key)` and `copy()`.

3. **Storing.**
   - `MA/visits.py`: `Visit.checks`, a `Checks`; `_at_top` gives the next part a copy.
   - `MA/store.py`: the table `checks` and an index on its name in `SCHEMA`; `Store.write` deletes and writes a visit's checks with its listings, naming the columns,
     only for keys the visit lists for sale. `stats` is JSON text. `REQUIRED` stays as it is, so that a database without the table is still whole.

4. **The plugin,** `MA/main.py`.
   - `_check(state, area, value)`, called in `rows` once the seller is known and before any early return: it feeds `Places` and `Checks` once for each new look, and keeps the last
     tie until a second look agrees. `Places` is dropped where `_memory` is. The verdict's own pairing is not touched.
   - `MARKS`, the colours by the look's names. `_beside_row` takes `mark` and draws it before the values, on one line. It gives way to `boxes`; the percent still does not.
   - `rows`: the early return also asks `show_checks`; the "To sell" dialog turns marks off too. The hint is a grey row on the panel.
   - `_boxes` takes the places from `equipment_numbers` when `descriptions` is not read, at the largest size where the numbers are not read either.
   - `plugin.yaml` and `DEFAULTS`: `show_checks`. Its text: "Show beside each row of a player's shop, your own too, whether LeafPeek still has to read the stats of its
     equipment: hold the mouse on the row. Prices are recorded either way."

5. **The page,** `MA/page.py`: `_page_shop` adds each row's checks and state, and the hint. `shop_section` shows the stats as the note under the item's name, the state as the
   note in "Market value", and the hint below the table.

6. **Tests that change, and why.** Tried in a copy outside the repository: these four assert equipment's labels, which now begin with a mark.
   - `tests/test_market_row_values.py`: `test_equipment_shows_its_recorded_value_and_no_percent`, `test_a_row_under_the_mouse_keeps_its_values_while_the_list_has_not_moved`,
     `test_the_own_shop_s_rows_with_no_market_value_and_a_bundle`.
   - `tests/test_market_own_price.py`: `test_rows_that_get_no_own_price`.
   - `tests/data/market-drawings.json`: 11 of the 28 drawings gain one `hover to check` each and none loses a text; the values beside it move right. Compare old and new first, then
     write it again as the sold rows' plan says.

## Part 2: the same shop in a later visit

7. **Tests first, seen failing,** in the same file: criterion 9's later visits, each condition alone; a visit without checks in between (as an older LeafPeek or part 1 writes);
   a title read only later in the visit; the own shop.

8. **The code.** `Store.checked_before(visit, key, since)`: the newest visit of that seller and server with checks of the key, with its title, map, item names and sold rows, and the most
   sold rows in any visit after it. `checks.same_shop(...)` decides, with no database. `Analyzer._check` asks once for each new key of a visit. If the title or map is read only
   later and differs, the checks taken over go.

9. **Measure again:** run the finished code over copies of the two databases and the recorded pictures, and compare with the spec's counts. Say in the round what differs.

## Documentation Sync, with each part what it changes

- **[Public-API]** `README.md`, "Market Analyzer": the marks, `show_checks`, the stats on the page.
- **`docs/plugins.md`,** the Market Analyzer's row of the table.
- **[Design-Decision]** `docs/design.md`, after "Sold rows": the marks, the tie and its memory, how long a check holds, the table. The words "Sold rows" come with the item before.
- **[Compatibility]** `docs/compatibility.md`: a row for the marks on Windows (untested) and from a browser (page only, with the measured count).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover.md`, for players. It says that prices do not change yet.
- **Records:** the capability `plugins/market-analyzer` (description and Gaps), and the term `equipment-check`.
- Not fired: commands, the Python interface, the examples, displays, game data, item pictures, recordings, contributing and agent rules. `look.json` does not change.

## Checks and verification

- **Each part:** `tests/test_market_*.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `check-rules leafpeek/`; `tcw validate`. Each new rule broken once, and a test seen failing.
  The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **No test can say** whether the mark looks right: draw the made-up shop with the finished code and compare it with the picture the spec was judged by. It is not committed.
- **An older LeafPeek:** open a database with checks once with the code of commit bb8ec8c1, by hand, and see its counts unchanged. A trial of this passed.
- **In the game,** the owner, by the QA plan. How many hovers count there is the first thing to learn.
