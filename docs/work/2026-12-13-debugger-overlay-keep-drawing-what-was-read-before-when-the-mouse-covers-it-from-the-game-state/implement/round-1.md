# Implement round 1

Answers no rejection: this is the first round. The spec and plan are those revised after spec and plan review round 1 (comment
20261214T001500Z). Branch `overlay-game-state`, one commit per plan step. The Windows crops (step 6) came on the branch
`overlay-crops` (821fdcc), merged in c64527c.

"Seen red" below means the new tests were run against the code as it was before the step (the step's own files put back from
the previous commit, then restored), or against a deliberate break of the step, and failed as listed.

## What was done, step by step

1. **The rule moves to `leafpeek/helpers/covered.py`; the Market Analyzer uses it** (62c11e9). New module with `Memory`,
   `pairs`, `unmoved`, `remember` and `unchanged`, and the conditions (a) to (e) in its docstring, with decisions 2 and 3 (a
   shift comparing nothing is no match; a key field None on either side is no difference) and the weak case. `leafpeek.helpers`
   imports it as the module `covered`. The Market Analyzer's `Memory`, `_matches` and `_unmoved` are gone; `rows()` calls
   `covered.remember(memory, (seller, first, last, scroll), picture, state.time, _same)`. Only the two tests the spec names
   failed after the move, and they are turned round with their reasons:
   `test_a_shift_that_compares_no_rows_neither_keeps_nor_refuses` and `test_a_position_no_longer_known_lets_the_rows_decide`.
   New: `tests/test_covered.py` (21 tests), `test_the_market_analyzer_has_no_copy_of_the_rule`,
   `test_labels_kept_by_the_new_rule_do_not_change_the_sales`.
   Seen red: with the old rule put back into the module (vacuous shifts match, an unknown key field differs), 9 fail: the three
   "shift that compares nothing" cases, the two-place list, both "unknown key field" cases, the shifts-given case and the two
   turned-round Market Analyzer tests. With the old Market Analyzer, `test_the_market_analyzer_has_no_copy_of_the_rule` fails
   too. The sales test is a guard of the spec's claim (sales use rows read only) and passes with the old code as well, as it
   should. The entry-in-part, refusal and time tests of `test_covered.py` describe behaviour the old rule had or that needs the
   new `complete` argument; without the module they cannot be imported.
2. **Player-shop rows** (4b7d6de). `REMEMBERED = "#e080ff"`, `Remembered` (`keep`, `forget`, `clear`), `_same` and `_complete`
   (a None field is no difference; a read-in-part entry is filled), `_age`, `_since` (", from N s ago", or ", count from N s
   ago"), `player_shop(..., kept, now)`, and `items(..., memory)` forgetting a value it does not draw. `draw` passes the module's
   `seen`; the tests' `fresh` fixture empties it. Eight tests (25 cases). Seen red: with the step 1 Debugger, all fail; with the
   key left out of the memory, the five key cases fail; without `forget`, the four forgetting cases fail.
3. **NPC shops and the inventory** (65cce61). `shop(..., kept_stock, kept_own, now)` with two memories keyed `(buy_back,)` and
   `(own_tab,)`; `inventory(..., kept, now)` keyed `(tab,)`, a slot read when empty or named, shifts by whole rows of 5. Four
   tests (5 cases). Seen red: with the step 2 Debugger all 5 fail; with every shift allowed for the inventory, the whole-rows
   test fails; with one memory for both shop lists, the NPC shop test and the NPC hidden-count case fail.
4. **Read areas' labels from the game state** (1b5f36e). `LABELS` gains each label's value names; `boxes()` draws decision
   10's three cases. Three tests (9 cases). Seen red: all 9 fail with the step 3 code; with `hp_max` left out of `hp_text`'s
   names, its case fails.
5. **A value not visible** (46c4a54). `items()` draws a value with `visible` False through `_all_remembered` (everything
   known in violet, each row with its age, red stays red) and leaves the memory alone. One test, red with the step 4 code.
6. **The owner's real pictures** (4840e75). `tests/test_remembered_on_real_pictures.py`: each of the 24 Windows crops in
   `tests/fixtures/windows/covered/` is pasted at its region into a black window and read with the `windows` font set; its
   reading and its places not read match `crops.json`. The pairs give exactly the Windows re-simulation's answers (plan step 6,
   "As received"), for the key as read, no key and a made-up full key; all 156 pairs of different shops are refused, with each
   of the three keys; every shop list moved by 1 to 5 rows either way and the inventory moved by 1, 5 or 10 slots either way
   are refused. Mac: the NPC-shop window of `sweatbottom-shop` frames 13, 15, 27, 28, 29, 31 and 49 to 52, cut on the Mac into
   `tests/fixtures/remembered/sweatbottom-shop/` (the window only, its mesos line painted over; it shows the owner's own
   character, no name, no chat), read with the Mac's font set, keep the rows the planner's check found. All 80 cases passed at
   their first run. Seen red: with the old rule in `covered.py`, 21 fail (every shop pair t5/t6/t7 to t8/t9, and the all-pairs
   test with each key); with a None field counted as a difference in the Debugger's `_same`, 12 fail (the inventory pairs t4
   to t6, t9 to t8 and t6 to t8, and the all-pairs test).
7. **Nothing remembered looks read now; the records** (this round's last commit).
   `test_nothing_remembered_is_drawn_as_read_now` over eight cases (player shop, the player's own shop, NPC shop, inventory, a
   hidden count, a covered label, a label not visible, a value not visible). Seen red: without the age on a remembered NPC-shop
   row, and with a remembered player-shop row drawn in its usual colour. `all-on.json` is unchanged and its test passes.
   Records: the term `overlay/remembered-part`; the overlay capability's sentence; design 6.5 (the Debugger's line), 7.3 (the
   game state keeps whole values only, and why keeping parts is a program's work) and 8.4 (`covered`); `docs/plugins.md` (the
   Debugger's row, and a line for `leafpeek.helpers.covered` beside `same_name`); the Debugger's and the Market Analyzer's
   docstrings; a comment on the sibling item (the thumb rule) saying the rule now lives in the shared module. The spec's
   criterion 16 and the plan's step 6 name the crops' folder, `tests/fixtures/windows/covered/`, and the results asserted.

## Checks

The whole suite: 2691 passed, 45 skipped (6 min 48 s, on the Mac). `leafpeek check-rules leafpeek/`: no forbidden names. `tcw
validate`: 0 errors. No test writes in the data folder: the crops were cut into the repository by a
script run once by hand, reading the recording; the tests read only the repository's fixtures.

## Deviations from the plan

- `remember`'s `complete` argument defaults to `covered.unchanged` (the plan called the Market Analyzer's own `_unchanged`):
  the Market Analyzer passes nothing, which is the same.
- Step 5 draws a value that is not visible by recolouring what the per-kind functions draw (`_all_remembered`) rather than by
  passing them a merged list marked remembered: the result is the one the plan asks for (header and entries violet with the
  age, red kept red), and it covers item descriptions too, which have no merged list.
- Step 6's Mac test asserts its frames by row number (stock first, then the player's own list), not by list.
- The plan's step 7 and step 8 are one commit, since step 8 adds no code.
