# Plan: the Debugger keeps drawing what was read before when the mouse covers it

Follows the spec in this item (`spec/spec.md`); "decision N" and "criterion N" refer to it. Revised on 2026-12-13 with the
spec, after the two reviews (comment of that date): the rule's three changes go into step 1, the module is in
`leafpeek.helpers`, `HELD` is `REMEMBERED`, and step 6 adds tests on the owner's real pictures.

One item, not split: the shared rule (step 1) is small, and the Debugger's use of it cannot be tested without it.

Every step ends with `.venv/bin/pytest` passing. Each test named below fails without its step (said for each).

## Step 1: the rule, revised, in `leafpeek/helpers/covered.py`; the Market Analyzer uses it (criteria 1, 2)

Done first and alone, so that the Market Analyzer's tests show what the rule's change does to it before the Debugger
depends on the module.

- New module `leafpeek/helpers/covered.py`, imported in `leafpeek/helpers/__init__.py` as the module `covered` (not its
  names, which are too general for `leafpeek.helpers`' namespace). Its docstring says what it is for, that any plugin may use
  it, that it is unstable until 1.0, that the memory is the program's own and not the game state's (decision 1), and names
  both work items.
  - `Place = tuple[Any | None, Any, float]`: an entry (None where nothing is known), where it is, and when it was last read
    whole.
  - `@dataclass class Memory: key: tuple; places: list[Place]`.
  - `pairs(memory, picture, shift)`: the pairs of places read both now and in the memory at that shift.
  - `unmoved(memory, key, picture, same, shifts=None) -> bool`: (a) every key field known on both sides is equal (decision
    3); (b) same number of places; (c) `pairs(..., 0)` is not empty; (d) `same` holds for every pair at shift 0; (e) no
    other shift in `shifts` (default: every shift from -(n-1) to n-1) has a non-empty `pairs` for which `same` holds for
    every pair (decision 2). The docstring explains each condition and the weak case of decision 3.
  - `remember(memory, key, picture, read_at, same, complete, shifts=None) -> tuple[Memory, list[Kept]]`, with
    `Kept = (entry, place, read_at, remembered: bool)`. When `unmoved`: a place not read now takes the memory's entry,
    place and time, remembered when that entry is not None; a place read now goes through `complete(now, remembered)`, which
    returns the entry with its None fields filled from the memory and whether it filled any (decision 4); a filled one keeps
    the memory's time and is remembered; one not filled takes `read_at`. When not `unmoved`: every place is as read now, a
    place not read stores None (decision 7). The new memory is the merged list with the given key.
- `leafpeek/plugins/market_analyzer/main.py`: `Memory`, `_matches` and `_unmoved` are removed; `_same` stays as its `same`,
  and its `complete` is `_unchanged`, which returns the row as it is and fills nothing (its rows never have a None
  field). In `rows()` (lines 181-201):
  `self._memory, merged = covered.remember(memory, (seller, first, last, scroll), picture, state.time, _same, _unchanged)` and
  `judged = [(row, place) for row, place, _, _ in merged]`. `self._memory = None` at the top of `rows()` stays. The module
  docstring names `covered.unmoved`.
- The two Market Analyzer tests named in the spec ("What changes for the Market Analyzer") are turned round, each docstring
  saying the old rule and why it changed (the Windows review): `test_a_shift_that_compares_no_rows_is_not_ruled_out` becomes
  `test_a_shift_that_compares_no_rows_neither_keeps_nor_refuses` (the five covered rows keep their labels), and
  `test_a_position_that_is_no_longer_known_is_a_change` becomes `test_a_position_no_longer_known_lets_the_rows_decide`.
  If any other Market Analyzer test fails, stop and report: the spec allows only these two.

Tests:
- New `tests/test_covered.py`, plain functions over small lists, `same` being `==` unless said:
  - each condition alone refuses: a known key field differing; one place fewer; nothing read both times; a read entry that
    differs; another shift, comparing read places, that matches. All of them met keeps.
  - **a shift that compares nothing neither keeps nor refuses**: six places, the first covered, the others unchanged, kept;
    the same with the last covered; a two-place list with one covered, kept. Fail with the old rule.
  - **an unknown key field is no difference**: key `(None, None, None)` now against `(True, False, 0)` in the memory, and the
    reverse, kept; `(True, False, 0)` against `(True, False, 93)` refused. Fail with the old rule.
  - **an entry read in part**: with a `same` and `complete` that treat None fields as unknown (the Debugger's, step 2), an
    entry `{name: A, count: None}` against a remembered `{name: A, count: 14}` is no difference, comes back with count 14,
    remembered, with the memory's time.
  - **shifts given**: with `shifts=range(-25, 30, 5)`, a one-place shift that would match does not refuse.
  - **after a refusal the covered place stores None**: memory `[A, B, C]`, then `[A, None, D]` (refused: C differs), then
    `[A, None, D]` again: place 2 is still unknown, not B (decision 7).
  - **times**: a covered place keeps its original time over three calls (times 1, 4, 9: 1 each time); a place read whole
    now takes the new time.
  - a one-place list covered keeps nothing.
  All fail without the module.
- `test_the_market_analyzer_has_no_copy_of_the_rule`: `market_analyzer.main` has no `_unmoved` or `_matches`, and with
  `covered.unmoved` replaced (monkeypatch) by one that always answers True, a row covered after the list moved keeps its
  label. Fails before the move.
- `test_labels_kept_by_the_new_rule_do_not_change_the_sales`: the same shop shown with all rows, then with its first row
  covered and the scroll bar unread, then with all rows: the store's visits and sales are those of the same shop shown
  without the covered picture. Guards the spec's claim that sales use rows read only.
- Every other test in `tests/test_market_deals.py` and `tests/test_market_analyzer.py`, unchanged.

## Step 2: the Debugger remembers player-shop rows (criteria 3 to 7, 11)

`leafpeek/plugins/debugger/main.py`:
- `REMEMBERED = "#e080ff"`, with a comment giving decision 8's reasons, including why the name is not "held".
- `class Remembered`: a dict from a memory's name (`"player_shop"`, `"shop.stock"`, `"shop.own"`, `"inventory"`) to a
  `covered.Memory`; `forget(prefix)`; `clear()`.
- `_same(a, b)` and `_complete(now, then)` on entries as dicts without `place`: a field None on either side is no difference;
  `_complete` fills now's None fields from then and says whether it filled any (decision 4).
- `_age(now, read_at) -> str`: `f"{max(0, now - read_at):.0f} s ago"`.
- `player_shop(area, value, player=None, kept=None, now=0.0)`: `kept` is the merged list (None: everything as read now). A
  remembered place draws `_outline(area, place, REMEMBERED, number)` and its row text plus `, from {age}` in `REMEMBERED`.
- `items(state, *, shown=..., memory=None)`: for `player_shop`, when `memory` is given, the picture is
  `[(row, row["place"] if row else None) for row in value["rows"]]`, the key `(title, seller, first_row_visible,
  last_row_visible, scroll_position)`, and `covered.remember(..., state.values["player_shop"].read_at, _same, _complete)`.
  When the value is not drawn (a condition of the `if` at line 129 fails, or its setting is off),
  `memory.forget("player_shop")` (decision 9).
- `draw` passes a module-level `seen = Remembered()`; `tests/test_debugger.py`'s `fresh` fixture calls `main.seen.clear()`
  before and after (decision 14).

Tests (in `tests/test_debugger.py`, through `items(..., memory=Remembered())`; one through `drawn()` so `draw` is covered):
- `test_a_covered_player_shop_row_is_remembered_in_violet_with_its_age`, parametrized over row 1, row 3 and row 6 of six,
  and row 2 of a two-row list: read at time 1, covered at time 4: the row has a `REMEMBERED` box at its remembered place,
  its number, and its text plus ", from 3 s ago" in `REMEMBERED`; the others as before. Fails today; the row 1, row 6 and
  two-row cases also fail with the old rule.
- `test_a_one_row_list_covered_keeps_nothing`.
- `test_a_covered_row_is_not_remembered_once_the_list_may_have_moved`, parametrized over: each of the five key fields known
  and different; another row differs; one place fewer; `[x, x, x, y, y, y]` then `[x, x, None, y, y, y]` (shift 1 compares
  read rows and matches); no row read both times. Each draws the row as today.
- `test_unread_key_fields_let_the_rows_decide`, parametrized over: the scroll bar's three fields None now; None in the
  memory; the title None; the seller None; all five None both times (the weak case): the covered row is remembered. Fails
  with the old rule.
- `test_a_remembered_row_keeps_the_time_it_was_read` (times 1, 4, 9: ", from 8 s ago").
- `test_the_pointer_moving_down_a_row` (row 3 green again, row 4 violet).
- `test_a_shop_not_drawn_is_forgotten`, parametrized over: missing for one drawing, older than `OLD`, its area with a
  reason, `show_player_shops` off. Fails without `forget`.

## Step 3: NPC shops and the inventory (criteria 8 to 10)

- `shop(area, value, kept_stock=None, kept_own=None, now=0.0)` and two memories (`"shop.stock"` keyed `(buy_back,)`,
  `"shop.own"` keyed `(own_tab,)`), numbered as today.
- `inventory(area, value, kept=None, now=0.0)`: a slot's picture entry is None unless it is empty or named; key `(tab,)`;
  `shifts=range(-25, 30, 5)` (whole rows of 5, decision 2). A remembered slot draws outline, number and row in `REMEMBERED`;
  an empty one nothing.
- A partly remembered entry (a count filled from the memory) draws its outline and row in `REMEMBERED`, the row ending
  `, count from {age}`.
- `forget("shop")` drops both shop memories; `forget("inventory")` the inventory's.

Tests:
- `test_an_npc_shop_remembers_each_list_by_itself`: a stock row covered while an own-list count changes: the stock row is
  violet. Fails with one memory for both lists.
- `test_a_covered_inventory_slot_is_remembered`: slots `[Red Potion 44, Blue Potion 3, empty, Leaf 2, ...]` (30 slots), then
  slot 2 covered: violet "3 × Blue Potion, from N s ago"; a slot never named stays red; a changed tab keeps nothing.
- `test_the_inventory_considers_only_shifts_by_whole_rows`: slots that match the memory shifted by one slot (but not by a
  row) still keep the covered slot. Fails with every shift allowed.
- `test_a_hidden_count_is_remembered`, parametrized over an inventory slot and an NPC-shop own row: read with count 14,
  then with count None and another place covered: the entry is violet with "14 ×" and ", count from N s ago", and the
  other covered place is remembered too. Fails today (green without a count; the list refused).

## Step 4: read areas' labels from the game state (criterion 12)

- `LABELS` entries gain, first, the value names each label uses (`("level",)`, `("character_name",)`, `("job",)`,
  `("hp", "hp_max")`, `("mp", "mp_max")`, `("exp", "exp_percent")`, `("map",)`); every use is updated.
- In `boxes()`, decision 10's three cases; the box colour does not change.

Tests:
- `test_a_covered_value_shows_its_last_accepted_value_with_its_age`: `mp_text` reason "covered", `mp` 5 and `mp_max` 20
  read at 1, state time 4: one `REMEMBERED` Text "5/20, 3 s ago (covered)", red box. Without `mp`: red "covered" as today.
- `test_a_value_not_visible_is_drawn_as_remembered`: `hp_text` read, `hp` and `hp_max` not visible, read at 1, time 3:
  violet "13/20, 2 s ago", green box.
- `test_every_label_names_the_values_it_uses`: each formatter works with exactly its names and raises `KeyError` with one
  fewer.

## Step 5: an item value that is not visible (criterion 13)

- In `items()`, a value with `visible` False is drawn with its header and every read entry in `REMEMBERED` with its age, by
  passing a merged list in which every read entry is remembered with the value's `read_at`; its memory is not changed.

Test: `test_an_item_value_not_visible_is_drawn_as_remembered`: a player shop, an NPC shop and an inventory with `visible`
False, `read_at` 1, state time 2 (a whole-number gap, inside `OLD`): every box and row is `REMEMBERED`, every row ends ",
from 1 s ago", the headers carry "1 s ago". Fails today (green).

## Step 6: the owner's real pictures (criterion 16)

Only cropped panel areas are committed (design 14.5, CLAUDE.md): never a whole frame, never a title or seller strip, never
another player's name. Each crop is a lossless PNG at the interface's own size (`leafpeek.engine.analysis.interface` at the
area the core gave, so scale 2 pictures are halved as the readers halve them), with a line in a `crops.json` beside them
giving the source picture, the panel, the region in the window, what was painted over, and the reading on the source
computer (item names and numbers only; title and seller never written).

Tests (`tests/test_remembered_on_real_pictures.py`), reading each crop with the font set of its computer (as
`tests/test_shop_covers.py` does, through `extend._FONT_SET`), pasted into a blank window of the panel's size at its region
(so the title and seller read as None, the weak case of decision 3, which the tests therefore cover):
- **As received (2026-12-13).** The Windows session sent the crops on the branch `overlay-crops` (821fdcc), merged here: the folder
  is `tests/fixtures/windows/covered/` (that name is kept), with 14 player-shop crops (`ps-184020`, `-184209`, `-184227`, `-184236`,
  `-184311`, `-184541`, `-184550`, `ps-t5` to `ps-t11`) and 10 inventory crops (`inv-t1` to `inv-t6`, `inv-t8` to `inv-t11`), and no
  NPC shops. `crops.json` gives each crop's source, region, reading, places not read, its before, what is kept and the counts filled
  in. The inventory window is 174 wide, so its crops include 6 columns of the screen beside it. The test asserts exactly the Windows
  re-simulation of the revised rule: kept from real pairs, the shop t5, t6 or t7 to t8 or t9: row 3; the inventory t4 to t5: slots
  19, 24 and 25; t4 to t6: the same and slot 20's count; t9 to t8 (backwards in time): slots 20 and 25 and slot 15's count; t1 to
  t2: slot 27; t6 to t8: slot 20 and slot 15's count; every same-shop pair in `crops.json` as listed there; refused: all 156 pairs
  of different shops (184311 to t10 and t11 among them), each shop list moved by 1 to 5 rows either way, the inventory moved by 1,
  5 or 10 slots either way; the same answers with no key, the bar only, or a full key. The weak case is common there: the bar is
  None in 7 of the 14 shop pictures. Rows 1, 2, 4 and 6 of t5 to t9 are never read on Windows even uncovered: a limit of the reader,
  not of the rule.
- **Windows** (`tests/fixtures/windows/covered/`), from the crops the Windows session sends (list below): for each
  before-and-after pair, the Debugger's `items()` on the two readings in order remembers exactly the covered rows or slots
  the Windows review found kept once shifts that compare nothing are ignored and unknown fields are no difference: 184541
  row 6; task captures 7, 9 and 10; 184311, t10 and t11 (title or seller covered); t6 slot 20 and t8 slot 15 (count hidden,
  pairs t4 to t6 and t9 to t8). The pairs and expected places come from the Windows session's `crops.json`.
- **Mac** (`tests/fixtures/remembered/sweatbottom-shop/`, `frame-NNN.png`), cut on the Mac by the implementer from the recording
  `sweatbottom-shop` in the data folder: the NPC-shop window area (461 × 376) of frames 13, 15, 27, 28, 29, 31, 49, 50, 51
  and 52, with the mesos line painted over (it is the owner's own, but not needed). Read in this order (each picture given straight after the one
  before, as the Debugger would see them), the planner's check of the revised rule on 2026-12-13 gave: 13 to 15, own rows 3, 5 and 6 remembered; 27 to 28, stock row 1; 28 to 29,
  stock and own rows 3 to 6; 29 to 31, stock rows 3 to 6 and own rows 4 to 6; 49 to 50, own row 1; 50 to 51, own rows 2 to
  5; 51 to 52, the own list refused (rows 1 and 6 read with other counts, same tab). The test asserts exactly these. No Mac pair exists
  for a player shop (the 2026-12-08 captures with covered rows, 123013 and 123018, have no earlier picture of the same shop),
  so player shops are covered by the Windows crops only.

The crops needed from the Windows session (to be asked for by the coordinator; the step waits for them, and steps 1 to 5
do not):
1. From each of reports 184020, 184209, 184227, 184236, 184311, 184541 and 184550, and task captures t1 to t11, for every
   **player shop** in the picture: the window's region x 0 to 232, y 150 to 400 (the six rows at `ROW_PLACE` and the scroll
   bar's `TRACK`), at interface size. Anything else in that region that shows another player's name or chat is painted over.
2. For every **inventory** in those pictures (at least t4, t6, t8 and t9): the inventory window's tab row (y 33) and slot
   grid (x 0 to 180, y 44 to 248), at interface size; the mesos line left out.
3. For every **NPC shop** in those pictures, if any: the window area (461 × 376) with the mesos line painted over.
4. A `crops.json` naming, for each crop: the source picture, the panel, the region, what was painted over, the font set,
   the reading on Windows (rows or slots, the scroll bar's three fields), and **which crop is its "before"** (the same shop
   or inventory, earlier, as the Windows review paired them), with the places it found kept.

## Step 7: nothing remembered looks read now; the records (criteria 14, 15, 17)

- `test_nothing_remembered_is_drawn_as_read_now`: over every case of steps 2 to 5 (one helper each), every shape and row
  from a remembered part or value is `REMEMBERED` and its text carries an age; no `REMEMBERED` shape or row appears in the
  drawing of `everything()`. Fails if any path draws a remembered thing otherwise.
- `test_with_everything_on_the_drawing_is_as_before` stays as it is (`all-on.json` is not regenerated).
- `tcw taxonomy add` the term `overlay/remembered-part` with the spec's description.
- `docs/capabilities/tools/overlay/description.md`: the spec's added sentence. The Market Analyzer's capability is checked
  and, as the spec says, left as it is.
- `docs/design.md`: in 6.5's Debugger line (line 747), what the Debugger remembers, that it is the plugin's memory by the
  rule in `leafpeek.helpers.covered` shared with the Market Analyzer, drawn violet with its age, and the status-bar labels
  from the game state; in 7.3, one sentence: the game state keeps whole values only, and keeping parts of a value is the
  programs' work (decision 1); in 8, a line for `covered` beside `RateTracker`.
- `docs/plugins.md`: the Debugger's row (line 9) adds "and what was read before, in violet with its age, where the mouse
  covers it now"; beside `same_name` (line 66), a line for `leafpeek.helpers.covered`: what `remember` and `unmoved` do,
  and that the memory is the plugin's own.
- The Debugger's and the Market Analyzer's module docstrings: one sentence each on the shared rule.
- A comment on the sibling item (`tcw work comment` on
  `2026-12-06-market-analyzer-…/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved`):
  the rule now lives in `leafpeek/helpers/covered.py` and takes a scroll position that is unknown on either side as no
  difference; its change applies to the Debugger too, and its tests should include one through the Debugger.

## Step 8: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. The Windows session runs
`tests/test_covered.py`, `tests/test_debugger.py`, `tests/test_remembered_on_real_pictures.py` and the two Market Analyzer
test files with `.venv\Scripts\pytest` once before review.

## QA plan (for the owner, batched with the other checks)

What to know first: the rows and slots kept on screen come from **the Debugger's own memory of earlier pictures**, not
from LeafPeek's game state, which keeps only whole values (spec decision 1). Anything shown from that memory is violet and
says how many seconds ago it was read.

On the Mac and on Windows, with the Debugger on:
1. Open another player's shop. Rest the pointer on a row, then on the first row, then on the last row, a few seconds each:
   the covered row stays outlined in violet with a growing age; the others green. Hover an item so its description hangs
   over the scroll bar: the covered rows stay violet.
2. Scroll the list with the wheel while the pointer is on it: the violet row goes (red or green at its new place), never a
   violet row from the old page. Report any violet row that shows the wrong item.
3. Open an NPC shop and do the same on each list.
4. Open the inventory and hover an item: the slots its description covers stay violet; a slot whose count the pointer hides
   shows its count in violet with ", count from N s ago".
5. Put the pointer on the HP numbers: the red box with the last HP in violet and its age.
6. Market Analyzer: with the pointer on the first or last row of another player's shop, or on a row while hovering an item,
   the row keeps its deal label; scrolling drops it. Report a label beside the wrong row.

## Traceability

| Criterion | Step | Tests |
|---|---|---|
| 1 | 1 | `tests/test_covered.py`; `test_the_market_analyzer_has_no_copy_of_the_rule` |
| 2 | 1 | the Market Analyzer's tests, two turned round; `test_labels_kept_by_the_new_rule_do_not_change_the_sales` |
| 3 | 2 | `test_a_covered_player_shop_row_is_remembered_in_violet_with_its_age` |
| 4 | 2 | `test_a_one_row_list_covered_keeps_nothing` |
| 5 | 2 | `test_a_covered_row_is_not_remembered_once_the_list_may_have_moved` |
| 6 | 2 | `test_unread_key_fields_let_the_rows_decide` |
| 7 | 1, 2 | `test_a_remembered_row_keeps_the_time_it_was_read`; `test_the_pointer_moving_down_a_row`; the refusal test in `test_covered.py` |
| 8 | 3 | `test_an_npc_shop_remembers_each_list_by_itself` |
| 9 | 3 | `test_a_covered_inventory_slot_is_remembered`; `test_the_inventory_considers_only_shifts_by_whole_rows` |
| 10 | 3 | `test_a_hidden_count_is_remembered` |
| 11 | 2 | `test_a_shop_not_drawn_is_forgotten` |
| 12 | 4 | `test_a_covered_value_shows_its_last_accepted_value_with_its_age`; `test_a_value_not_visible_is_drawn_as_remembered`; `test_every_label_names_the_values_it_uses` |
| 13 | 5 | `test_an_item_value_not_visible_is_drawn_as_remembered` |
| 14 | 7 | `test_nothing_remembered_is_drawn_as_read_now` |
| 15 | 7 | `test_with_everything_on_the_drawing_is_as_before` (unchanged) |
| 16 | 6 | `tests/test_remembered_on_real_pictures.py` |
| 17 | 7, 8 | `tcw validate` and the checks |
