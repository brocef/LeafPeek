# Plan: a mark beside shop rows whose stats need a hover

"Criterion N" is the spec's. `MA` stands for `leafpeek/plugins/market_analyzer`. Work in the worktree `hover-mark`, after the code of the sold rows' item is merged into it.
Names of players in tests are made up.

**Two parts, each reviewed and merged by itself.** Part 1 gives the owner the marks, the tie, the panel's hint, the storing and the setting. Until part 2, a later visit asks
again. Part 2 finds the checks part 1 stored, so no hover is lost by the order, and brings the web page.

## Part 1: the mark

1. **Tests first, seen failing:** `tests/test_market_checks.py`, new, with the stand-ins of `test_market_analyzer.py` and `test_market_scroll_overlay.py`.
   - The mark's words, place and colours, and which rows have one (criteria 1, 2, 10); the contrast with `contrast` from `tests/test_look.py`.
   - The tie: two pictures, repeats, no name, alike rows (3, 4, 8). Every height, the hovered row for sale and sold (5), and those of the list that grew (7), through `Analyzer.rows`, not
     `pair` alone. Rules 5 and 6 (criteria 6 and 7) as the table below says.
   - Section 4's table (9, without the later visits), the setting, open descriptions and hints (11), the database and the refused write (12).
   - **Tests that something is absent** first assert that it is there, or have a partner that differs in one thing and shows it.

   | Rule | The test's case | Fails without the rule, since |
   |---|---|---|
   | read again, not only before | rows read, then covered in both hover pictures, never read again: no check; the partner reads them again | the row read before would make one |
   | the wait's end | never read before: read after 3.0 and after 3.1 seconds, by the test's clock, other rows hovered meanwhile | 3.1 would make one |
   | the longer wait | lists of six and of eight, every row read, then hovered from the bottom up without a maker's line, 3 seconds each, and the mouse leaves: six checks. The partner: row 6 not read before, five checks | only the last hover counts |
   | the longer wait's end | the same row 6, read again 3.0 and 3.1 seconds after the list's last description | 3.1 would make one |
   | only the list's descriptions prolong it | rows 1 and 2 read, a window over the others with a Blue Avenger over row 3; then for 4 seconds another of its pieces, once on row 3, once on row 5 with that row's name; the window goes: no check | the window's piece is tied to row 3 (tried: it is) |
   | the same place of the list | a list of eight, row 6 never read: hovered at the top, then scrolled by two, where that place shows it at 900,000: no check; scrolled back within 3 seconds: a check | the wait would end on 900,000 |
   | another price since | read at 1,200,000, covered, read again at 900,000: no check, soon after the hover and after other rows were hovered for 10 seconds | 900,000 would get one |
   | forget when a list once whole is not | Blue Avenger ×3 at 1,200,000, then at 900,000, and two others: seen whole with rows 1 and 2 read. A seventh is added; row 3 is hovered with the bar unread; the list goes down one, the bar and rows 1 to 3 are read | the wait would end on 900,000 (tried: it does) |
   | forget at a new seller, a new title | the hover in shop A on a row never read, then shop B, alike in the rows read, with a Blue Avenger at that place; the same with only the title new | the wait would end on B's row |
   | no unread row well above | all six rows covered, a Blue Avenger hovered over row 3, all read again a second later: no check; the partner has rows 1 and 2 read | the wait would end on row 3 |
   | `needs_hover` in `pair` | Hero's Gladius, given without a category: a check | `pair` gives no row |
   | a sold row is a row like any other | Blue Avenger sold, hovered: a check with `sold` 1; beside one for sale at the same price: its own, at the heights that give one | `pair` gives no row |
   | sold in place | the checked row, single, turns sold at the same place: the same check, `sold` 1, no mark; the same after the own shop's visit went into its next part | it is ended, or the mark is there |
   | never to an alike row, near | two alike rows in sight, one checked, either turns sold: ended | the check goes to the sold one |
   | never to an alike row, far | a list of 12, row 1 checked, then scrolled to row 12, alike and sold: ended. The partner's row 12 is another item; scrolled back, row 1 turns sold: holds | the check goes to row 12 (it does in a model of the rule) |
   | a sold row's check stays | it leaves a list in sight whole; an alike row sells: no end, then `1 of 2 checked` | it has an end |
   | ended, not deleted | a second row of the item and price turns sold; the price is lowered: `checks` keeps the row, with its end only for the sale | the row is gone, or has no end |
   | a replaced check | a second hover on a single row reads other stats: `checks` has both, the older with its end | the older is gone, or has no end |
   | one voice on the panel | Bazlud with `equipment` None in `descriptions` and numbers in `equipment_numbers` | "its stats were not read" is there |

2. **`MA/checks.py`, new,** which knows nothing of drawing. Tested by itself in the same file.
   - `needs_hover(name)`: any piece of `equipment.of(name)` with `slots != 0`.
   - `Check`, frozen: `stats` as (name, total, added), `slots`, `improved`, `gender`, `type`, `read`, `ended`, `sold`. A key is (name, price, per_bundle), and whether the row is sold.
   - `Places`: what was read at each place of the list, by the bar's position, or for the whole list once it was in sight whole; `see(bar, rows)` says whether all was forgotten.
     "Not whole" forgets only in a list once seen whole, as a list of more than six rows always says it.
   - `Hover`: the two pictures' points, numbers, the rows read in them and what was read there before. `Places` keeps those that wait, one for each place hovered, and gives them
     each later picture. `WAIT = 3.0` seconds count for each row by itself: from the hover's last picture, or, for a row read before, from the last picture with a description of the list
     (spec 3, rule 5). A tie whose time is over is dropped before the picture is looked at, so a later description does not bring it back.
   - `tie(hover)`: gives `pair` every row as not sold. The row's number and whether the numbers fit, or why there is no row: "edge", "not certain" or "waiting".
   - `Checks`: the checks, the tried rows, how many alike and how many sold were seen of each key. `see(rows, whole, place)`, `add(key, check, spot)`, `state(key)` and `copy()`.
     Beside counts it keeps for each check the one place of the list where it was hovered, until `Places` forgets. More sold rows of a key: a single row's check whose place now reads
     sold gets `sold`; every other check for sale of that key ends, as counts cannot tell a row sold now from an alike one sold long ago. A check with `sold` ends only when replaced.
   - **In the own shop** a sale is seen one picture before the visit is cut, so the part before may have the check as sold too. It is one piece, known by its item, price, bundle and time read.

3. **Storing.**
   - `MA/visits.py`: `Visit.checks`, a `Checks`; `_at_top` gives the next part a copy.
   - `MA/store.py`: the table `checks` and an index on its name in `SCHEMA`; `Store.write` deletes and writes a visit's checks with its listings, naming the columns, those that
     ended too. `stats` is JSON text, `sold` 0 or 1. `REQUIRED` stays as it is, so that a database without the table is still whole.
   - The refused write: `begin immediate` on a second connection, as `tests/test_market_failed_write.py` does it, a hover meanwhile, then the lock let go.

4. **The plugin,** `MA/main.py`.
   - `_check(state, area, value)`, called in `rows` once the seller is known and before any early return: it feeds `Places` and `Checks` once for each new look, and keeps the last
     hover until a second look agrees. `Places` is dropped where `_memory` is, and at a new title. The verdict's own pairing is not touched.
   - `_verdict`: where `descriptions` has no `equipment` but `equipment_numbers` has stats at the same place, the sentence is the spec's other one.
   - `MARKS`, the colours by the look's names; a sold row's mark has `SOLD_TEXT` on `SOLD_BACKING`.
   - `_beside_row` takes `mark` and draws it before the values, on one line. It gives way to `boxes`; the percent still does not.
   - `rows`: the early return also asks `show_checks`; the "To sell" dialog turns marks off too. The hint is a grey row on the panel.
   - `_boxes` takes the places from `equipment_numbers` when `descriptions` is not read, at the largest size where the numbers are not read either.
   - `plugin.yaml` and `DEFAULTS`: `show_checks`. Its text: "Show beside each row of a player's shop, sold or not, your own too, whether LeafPeek still has to read the stats of its
     equipment: hold the mouse on the row. Prices are recorded either way."

5. **Tests that change, and why.** Tried in a copy of the sold rows' code (627948df) outside the repository: these five and the drawings' test fail, the
   other 570 market tests pass. They assert equipment's labels, which now begin with a mark.
   - `tests/test_market_row_values.py`: `test_equipment_shows_its_recorded_value_and_no_percent`, `test_a_row_under_the_mouse_keeps_its_values_while_the_list_has_not_moved`,
     `test_the_own_shop_s_rows_with_no_market_value_and_a_bundle`, and for sold rows `test_a_sold_row_with_no_market_value_and_a_bundle`.
   - `tests/test_market_own_price.py`: `test_rows_that_get_no_own_price`.
   - `tests/data/market-drawings.json`: 11 of the 28 drawings gain one `hover to check` each and none loses a text; the values beside it move right. Compare old and new first, then
     write it again as the sold rows' plan says.

## Part 2: the same shop in a later visit

6. **Tests first, seen failing,** in the same file: criterion 13, each condition alone: a title not read in one visit; two shops of one seller, the older one matching; an ended
   check, which is not taken over; one that ended in the second part of the own shop's visit, while the first part matches and has it without an end; a visit without checks in between, as an older LeafPeek writes, with and without a sale in it; the title read only later in the visit; the own shop. The page (14).

   **Pieces sold since,** each case with its partner:

   | The visit before | Now | Expected |
   |---|---|---|
   | one for sale, checked | it is sold; the same in a third visit | no mark, `sold` 1, its first time; one piece by item, price, bundle and time |
   | one for sale, checked | one sold and one for sale | `hover to check` beside both |
   | the same, in a list of 12 | the sold row is read first, then, after scrolling, the one for sale | no mark, then both ask; the visit stores no check, and the check has no end |
   | one sold, one for sale, both checked | both sold | no mark, two checks with `sold` 1 |
   | two for sale, both checked, same numbers | one sold; both sold | no mark; one check `sold` 1 and one 0; two with 1 |
   | the same, other numbers, or only one checked | one sold | `hover to check` beside both |
   | two for sale, one checked | both sold | `1 of 2 checked`, `sold` 1 |
   | one for sale, checked | a second one for sale | `1 of 2 checked` |
   | one sold, checked, and one for sale | both sold | `1 of 2 checked`: the check stays with the sold rows |
   | one for sale, checked; a visit in between shows two | one sold | `hover to check` |
   | one for sale, checked, taken over | it is then seen to sell at its place | the check holds, as sold |

7. **The code.** `Store.visits_before(visit, since)`: the visits of that seller and server, newest first, with title, map, item names, the rows for sale and sold of each kind, and all checks.
   `checks.taken_over(before, between, now)`, with no database: the counts and checks of one kind, the most rows and sold rows seen since, and the counts now; it gives the checks by spec 4's
   table, the longest known first where any would do, so that later visits choose the same. It is asked again whenever a count of the kind grows. What it gave before and gives no more is
   removed, not ended, and the rule of part 1 that ends a check at any other sale does not touch it. `Checks` starts with the sold rows of the visit before as known, and a check given to a single row gets that row's spot.
   `checks.same_shop(...)` decides, with no database, and the first that matches and has a check of the kind is the visit before; left out are checks whose item, price, bundle and time read have an end in any of these visits, for sale or sold. `Analyzer._check` asks only once the
   title was read. If the title or map is read only later and differs, the checks taken over go.

8. **The page,** `MA/page.py`: `_page_shop` adds each row's checks and state, and the hint. `shop_section` shows the stats as the note under the item's name, the state as the
   note in "Market value", and the hint below the table.
   - **An item's details** (`item`, `prices.item`), where the item needs a hover: the column "Stats" in the table of listings; below it a table "Sold in the last 7 days" (price, stats,
     seller, where, seen), each shop's newest visit that shows them, the 15 seen last; and the sentence of spec 2. `Store.listings` gives each listing the checks of its visit, item,
     price, bundle and `sold` that have no end. Tests: a listing for sale and a sold one, each checked and not; an ended check; the sentence; no "Stats" for an item that needs no hover.

9. **Measure again:** run the finished code over copies of the two databases and the recorded pictures, and compare with the spec's counts. Say in the round what differs.

## Documentation Sync, with each part what it changes

- **[Public-API]** `README.md`, "Market Analyzer": the marks, `show_checks`; in part 2 the stats on the page, in an item's details too.
- **`docs/plugins.md`,** the Market Analyzer's row of the table.
- **[Design-Decision]** `docs/design.md`, after "Sold rows": the marks, the tie and its memory, how long a check holds, the table. The words "Sold rows" come with the item before.
- **[Compatibility]** `docs/compatibility.md`: a row for the marks on Windows (untested) and from a browser (nothing shown until part 2, then the page only; 33 of 88 recorded
  hovers count with one good picture).
- **[User-Visible]** `docs/release-notes/upcoming/2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover.md`, for players. Part 1's says that
  prices do not change yet, that sold pieces can be hovered too, that `market ?` stays after a check, and that a later visit asks again until the next part.
- **Records:** the capability `plugins/market-analyzer` (description and Gaps), and the term `equipment-check`.
- Not fired: commands, the Python interface, the examples, displays, game data, item pictures, recordings, contributing and agent rules. `look.json` does not change.

## Checks and verification

- **Each part:** `tests/test_market_*.py`, `tests/test_look.py`, `tests/test_web_panel.py`; `check-rules leafpeek/`; `tcw validate`. Each new rule broken once, and a test seen failing.
  The orchestrator runs the full suite, and the Windows session runs it there before the merge.
- **No test can say** whether the mark looks right: draw the made-up shop with the finished code and compare it with the picture the spec was judged by. It is not committed.
- **An older LeafPeek,** by hand, with a copy of a database that has checks and two folders outside the repository. The counts must be those of the new code. A trial of it passed.

  ```bash
  git archive bb8ec8c1 leafpeek | tar -x -C <old code>
  PYTHONPATH=<old code> <main tree>/.venv/bin/python -c 'import sys, leafpeek; from leafpeek.plugins.market_analyzer.store import Store; s = Store(sys.argv[1]); print(leafpeek.__file__, s.counts())' <copy>
  ```
- **In the game,** the owner, by the QA plan. How many hovers count there is the first thing to learn.
