# Plan: the Debugger keeps drawing what was read before when the mouse covers it

Follows the spec in this item (`spec/spec.md`); "decision N" and "criterion N" refer to it. One item, not split: the shared
rule (step 1) is small, and the Debugger's use of it (steps 2 to 5) cannot be tested without it.

Every step ends with `.venv/bin/pytest` passing. Each test named below fails without its step (said for each).

## Step 1: the rule moves to `leafpeek/plugins/covered.py`; the Market Analyzer uses it (criterion 1)

Done first and alone, so that any change to the Market Analyzer's behaviour shows in its own unchanged tests before the
Debugger depends on the module.

- New module `leafpeek/plugins/covered.py`, with a docstring saying what it is for, that it is shared by the built-in
  plugins and not part of the plugin kit (decision 2), and naming both work items:
  - `Place = tuple[Any | None, Any, float]`: an entry (None where it is not read), where it is, when it was read.
  - `@dataclass class Memory: key: tuple; places: list[Place]`.
  - `matches(memory, picture, shift, same) -> bool` and `unmoved(memory, key, picture, same) -> bool`: the bodies of the
    Market Analyzer's `_matches` and `_unmoved` (lines 89-109), with its `(seller, first, last, scroll)` comparison
    replaced by `memory.key == key`, the length check kept, and `_same` replaced by the `same` given. The docstring
    keeps the Market Analyzer's explanation of conditions (a) to (e).
  - `remember(memory, key, picture, read_at, same) -> tuple[Memory, list[tuple[Any | None, Any, float, bool]]]`: when
    `unmoved`, each place not read now takes the memory's entry, place and time and is marked remembered (True) when that
    entry is not None; every place read now takes `read_at` and is marked False. Returns the new memory (the merged places,
    with the given key) and the merged list. `picture` is a list of `(entry | None, place)`.
- `leafpeek/plugins/market_analyzer/main.py`: `Memory`, `_same`'s use in `_matches`, `_matches` and `_unmoved` are removed;
  `_same` stays as the `same` it passes. In `rows()` (lines 181-201) the memory becomes
  `self._memory, merged = covered.remember(memory, (seller, first, last, scroll), picture, state.time, _same)`, and
  `judged` is `[(row, place) for row, place, _, _ in merged]`. The module docstring's `_unmoved` reference names
  `covered.unmoved`. `self._memory = None` at the top of `rows()` stays, so the memory is still dropped whenever no labels
  are drawn.

Tests:
- New `tests/test_covered.py`, plain functions over lists of small tuples, `same` being `==`:
  - each of conditions (a) to (e) on its own withholds (a different key, one place fewer, nothing read both times, a read
    entry that differs, a match at another shift), and all of them met keeps the covered place;
  - `remember` keeps a remembered place's original time over two calls (the second picture with the same place covered
    again), marks it True, and marks places read now False with the new time;
  - a place remembered as covered (None) and read now is no difference (the Market Analyzer's plan decision 3).
  All fail without the module (it cannot be imported).
- `test_the_market_analyzer_has_no_copy_of_the_rule`: `leafpeek.plugins.market_analyzer.main` has no `_unmoved` or
  `_matches`, and with `covered.unmoved` replaced (monkeypatch) by one that always answers True, a covered row whose list
  has moved keeps its label (so the Market Analyzer really asks the shared rule). Fails before the move.
- Every existing test in `tests/test_market_deals.py` and `tests/test_market_analyzer.py`, unchanged (the guard, not a new
  test).

## Step 2: the Debugger remembers player-shop rows (criteria 2, 3, 4, 7)

`leafpeek/plugins/debugger/main.py`:
- `HELD = "#e080ff"` beside the other colours, with a comment giving decision 6's reason.
- `class Remembered`: a dict from a memory's name (`"player_shop"`, later `"shop.stock"`, `"shop.own"`, `"inventory"`) to a
  `covered.Memory`; `forget(prefix)` drops the memories of one value; `clear()`.
- `_entry(raw)`: the entry without its `place`, as a tuple of sorted items, for comparing (decision 3); `same` is `==` on it.
- `_age(now, read_at) -> str`: `f", from {max(0, now - read_at):.0f} s ago"`, `now` being `state.time`.
- `player_shop(area, value, player=None, held=None, now=0.0)`, where `held` is the merged list from `remember` and `now`
  is `state.time` for the age (`held` None: everything as read now, which is how the existing tests call it). A merged place marked remembered draws `_outline(area, place, HELD, number)` and its
  usual row text plus `_age`, in `HELD`; other places are drawn as today.
- `items(state, *, shown=..., memory: Remembered | None = None)`: for `player_shop`, when `memory` is given, builds the
  picture `[(row, row["place"] if row else None) for row in value["rows"]]`, the key `(title, seller, first_row_visible,
  last_row_visible, scroll_position)` (decision 3), calls `covered.remember` with `state.values["player_shop"].read_at`,
  stores the new memory, and passes the merged list on. When the value is not drawn (any of the conditions in the `if` at
  line 129 fails, or its setting is off), `memory.forget("player_shop")` (decision 5).
- `draw` passes a module-level `seen = Remembered()`.
- `tests/test_debugger.py`'s `fresh` fixture also calls `main.seen.clear()` before and after (decision 10).

Tests (in `tests/test_debugger.py`, through `items(..., memory=Remembered())` with `State`s made as `_state` does, and one
through `drawn()` so that `draw` is covered):
- `test_a_covered_player_shop_row_is_remembered_in_violet_with_its_age`: six rows read at time 1, then row 3 `None` at time
  4 with `read_at` 4: row 3 has a `HELD` box at its remembered place and number 3, and its panel row is the remembered text
  plus ", from 3 s ago" in `HELD`; the other five as before. Fails today (row 3 is "unreadable or covered" in red).
- `test_a_covered_row_is_not_remembered_once_the_list_may_have_moved`, parametrized over: another row differs, title,
  seller, `first_row_visible`, `last_row_visible`, `scroll_position`, one place fewer, a match at another shift
  (`[x, x, x, y, y, y]` then `[x, x, None, y, y, y]`), no row read both times: row 3 drawn as today. Fails if any part of the
  key or rule is left out (the "match at another shift" and key cases fail with a rule that checks only shift 0 or only
  the rows).
- `test_a_remembered_row_keeps_the_time_it_was_read`: three pictures at times 1, 4 and 9 with row 3 covered in the last
  two: ", from 8 s ago" at time 9. Fails if the memory stores the merged row with the picture's time.
- `test_the_pointer_moving_down_a_row`: row 3 covered, then row 4 covered: row 3 green again, row 4 violet.
- `test_a_shop_not_drawn_is_forgotten`, parametrized over: the value missing for one drawing, older than `OLD`, its area
  with a reason, `show_player_shops` off: after it, the same shop with row 3 covered draws row 3 as today. Fails without
  `forget`.

## Step 3: NPC shops and the inventory (criteria 5, 6)

- `shop(area, value, held_stock=None, held_own=None, now=0.0)`: the same as step 2 for each list, numbered as today (stock first,
  then own). In `items()`: two memories, `"shop.stock"` with key `(buy_back,)` and `"shop.own"` with key `(own_tab,)`.
- `inventory(area, value, held=None, now=0.0)`: a slot is read when `empty` or `name`; the picture's entry for a slot not read is
  None. Key `(tab,)`. A remembered slot draws its outline and number in `HELD` and its row with `_age`; an empty remembered
  slot draws nothing, as an empty slot does now.
- `forget("shop")` drops both shop memories; `forget("inventory")` the inventory's.

Tests:
- `test_an_npc_shop_remembers_each_list_by_itself`: stock and own lists read; then a stock row covered while the own list
  changes (a count): the stock row is violet. Then an own row covered with a different `own_tab`: drawn as today. Fails
  without the separate memories (one memory for both lists would refuse after the own list changed).
- `test_a_covered_inventory_slot_is_remembered`: slots `[Red Potion 44, Blue Potion 3, empty, Leaf 2]`, then the second
  covered (`Slot()` with no name, not empty): it is violet "3 × Blue Potion, from N s ago"; a slot that was never named
  stays red "unknown or covered"; with the tab changed, nothing remembered. Fails today.

## Step 4: read areas' labels from the game state (criteria 8, 9)

- `LABELS` entries gain, first, the tuple of value names each label uses (`("level",)`, `("character_name",)`, `("job",)`,
  `("hp", "hp_max")`, `("mp", "mp_max")`, `("exp", "exp_percent")`, `("map",)`). Every use of `LABELS` (only `boxes()` and
  the tests) is updated.
- In `boxes()`, for an area with a label: `known = all(n in state.values for n in names)`; `age` from the oldest `read_at`
  among them; then decision 7's three cases. The box's colour does not change.

Tests:
- `test_a_covered_value_shows_its_last_accepted_value_with_its_age`: `mp_text` with reason "covered", `mp` 5 and `mp_max`
  20 accepted at time 1, state time 4: one Text in `HELD`, "5/20, 3 s ago (covered)", and the box red. Without `mp`, the
  red "covered" as today (the existing `test_the_values_are_printed_above_their_places` still passes). Fails today.
- `test_a_value_not_visible_is_drawn_as_remembered`: `hp_text` read (no reason), `hp` and `hp_max` with `visible` False:
  the label in `HELD` with its age, the box green. Fails today (green label).
- `test_every_label_names_the_values_it_uses`: for each entry of `LABELS`, its formatter given exactly those names works,
  and given one fewer raises `KeyError`. Fails if a name is missing from the tuple.

## Step 5: an item value that is not visible (criterion 10)

- In `items()`, a value whose `Value.visible` is False is drawn with every entry and its header in `HELD` with `_age` of its
  `read_at`, by passing the per-kind functions a merged list in which every read entry is marked remembered with that
  time; its memory is left as it is.

Test: `test_an_item_value_not_visible_is_drawn_as_remembered`: a player shop, an NPC shop and an inventory with `visible`
False at state time 1.5, `read_at` 1: every box and row is `HELD`, and every row ends ", from 0 s ago" or starts with the
header's age. Fails today (green).

## Step 6: nothing remembered looks read now (criteria 11, 12)

- `test_nothing_remembered_is_drawn_as_read_now`: goes over every case of steps 2 to 5 (made by one helper each) and checks
  that every shape and row that comes from a remembered part or value is in `HELD` and that its text carries an age, and
  that no `HELD` shape or row appears in the drawing of `everything()`. Fails if any path in steps 2 to 5 draws a
  remembered thing in another colour or without its age.
- `test_with_everything_on_the_drawing_is_as_before` stays as it is: the stored `all-on.json` is not regenerated. It fails if
  the drawing with nothing covered changes.

## Step 7: the records

- `tcw taxonomy add` the term `game-state/remembered-part` with the spec's description.
- `docs/capabilities/tools/overlay/description.md`: the spec's added sentence.
- `docs/design.md`: in 6.5's Debugger line (line 747), add that the Debugger remembers a covered shop row or inventory slot
  while its list has surely not moved, by the rule it shares with the Market Analyzer (`leafpeek/plugins/covered.py`), and
  draws it in violet with its age, and shows a covered status-bar value's last accepted value the same way; and in 7.3, one
  sentence saying that the game state keeps whole values only, and that keeping parts of a value (a covered row) is the
  plugins' work, for the reason in decision 1.
- `docs/plugins.md` line 9 (the Debugger's row): "… and what was read before, in violet with its age, where the mouse covers
  it now".
- The Debugger module's docstring: one sentence on remembered parts.
- A comment on the sibling item (`tcw work comment` on
  `2026-12-06-market-analyzer-…/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved`):
  the rule now lives in `leafpeek/plugins/covered.py` (`unmoved`), so its change applies to the Debugger too, and its tests
  should include one through the Debugger.

## Step 8: checks

`.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. On Windows the same tests run with
`.venv\Scripts\pytest` (nothing in them depends on the platform); the Windows session runs `tests/test_covered.py`,
`tests/test_debugger.py` and the two Market Analyzer test files once before review.

## Verification beyond the tests

At qa, batched with the owner's other checks: open a player's shop and an NPC shop with the Debugger on, on the Mac and on
Windows, rest the pointer on a row for a few seconds and move it down the list: the covered row stays outlined in violet
with a growing age, the others green; scrolling the list with the pointer on it drops the violet row. Open the inventory and
hover an item: the slots its description covers stay outlined in violet. Put the pointer on the HP numbers: the violet last
value with its age, the red box.

## Traceability

| Criterion | Step | Tests |
|---|---|---|
| 1 | 1 | `tests/test_covered.py`; `test_the_market_analyzer_has_no_copy_of_the_rule`; the Market Analyzer's existing tests |
| 2 | 2 | `test_a_covered_player_shop_row_is_remembered_in_violet_with_its_age` |
| 3 | 2 | `test_a_covered_row_is_not_remembered_once_the_list_may_have_moved` |
| 4 | 2 | `test_a_remembered_row_keeps_the_time_it_was_read`; `test_the_pointer_moving_down_a_row` |
| 5 | 3 | `test_an_npc_shop_remembers_each_list_by_itself` |
| 6 | 3 | `test_a_covered_inventory_slot_is_remembered` |
| 7 | 2 | `test_a_shop_not_drawn_is_forgotten` |
| 8 | 4 | `test_a_covered_value_shows_its_last_accepted_value_with_its_age` |
| 9 | 4 | `test_a_value_not_visible_is_drawn_as_remembered`; `test_every_label_names_the_values_it_uses` |
| 10 | 5 | `test_an_item_value_not_visible_is_drawn_as_remembered` |
| 11 | 6 | `test_nothing_remembered_is_drawn_as_read_now` |
| 12 | 6 | `test_with_everything_on_the_drawing_is_as_before` (unchanged) |
| 13 | 7 | `tcw validate` |
| 14 | 8 | the three checks |
