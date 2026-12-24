# Plan: covered rows stay visible

Three steps. Each goes into `main` by itself, with its tests and its documents. Every new test is seen failing first.

## Step 1: the helper

Nothing the player sees changes.

- **`leafpeek/helpers/remembered.py`** (new): `Remembered` with `rows(state, name)` and `seller`, and the frozen `RememberedRow` (`entry`, `place`, `read_at`, `remembered`, `page`).
  - `player_shop`: the spec's rule. Six places; those past the end are held as empty and are not given as rows.
  - The item under the mouse is the first entry of `equipment_numbers`, or of `descriptions` where that has no name. Only its name is used, and only when it is visible.
  - `inventory`, `shop.stock`, `shop.own`: `covered.remember` with the keys, comparison and shifts that the Debugger has now (`_same`, `_complete`, `_slot_read`, `_picture`, `_remembered` in its `main.py`).
  - Out of sight: 2 seconds and two pictures by `state.picture_time`, or 2 seconds alone where no picture comes.
  - Asking twice for one state gives the same rows, since a plugin draws more often than pictures come.
- **`leafpeek/helpers/__init__.py`**: exports both names.
- **`tools/count_remembered.py`** (new): plays folders of pictures as `tools/count_hovers.py` does. It counts the rows read before and covered now: kept, lost, wrong. The true page comes from the bar, else from the rows of all pictures of the shop. It prints counts only, never a name.

**Tests:** `tests/test_remembered.py` (new): each of the rule's six points, alike rows, the empty places, a changed list, a count that falls, out of sight for one picture and for good, a pause, the same state twice, a value from an older LeafPeek without `covered`. `tests/test_count_remembered.py` (new), in the way of `tests/test_count_hovers.py`.

**Done when:** criteria 1 to 6 hold for the helper's rows, and the tool says 287 of 287 and 117 of 117 for the helper alone, none wrong.

## Step 2: the Debugger

- **`leafpeek/plugins/debugger/main.py`**: its own `Remembered` and the functions moved in step 1 go; it asks the helper. Colours, words and ages stay.

**Tests:** `tests/test_debugger.py`. The tests for the inventory and an NPC's shop stay unchanged. Those for a player's shop change only where the rule does:

- `test_a_one_row_list_covered_keeps_nothing`: seller and bar read, so the row is kept.
- `test_a_covered_row_is_not_remembered_once_the_list_may_have_moved`: the cases "a shift comparing read rows matches" and "no row read both times", for the same reason.
- `test_a_shop_not_drawn_is_forgotten`: only after 2 seconds and two pictures without it.

**Done when:** criterion 11 holds.

## Step 3: the Market Analyzer

The riskiest step, alone and last. Before it, the five tables and what `tools/count_hovers.py` prints are kept for the 495 pictures, in the scratch folder.

- **`leafpeek/plugins/market_analyzer/main.py`**
  - `_shop` asks the helper in place of `covered.remember`; `_all_covered` and `_memory` go.
  - A remembered row's slot is `(row.page, k)`, so that its check, group and percent stay.
  - `strict` becomes "the bar reads in this picture". `_seller`, `step`, `_check` and `_boxes` do not change.
  - `_beside_row` takes whether the row is remembered: every label is then `canopy` on the look's `remembered`.
  - `DIALOG_COVERS` holds in every shop for remembered rows. In the own shop it stops every label, as today.
  - `_page_shop` gives each row its age in the spec's steps, so that the section is not built anew each second.
  - Seller unread with no visit open, while `Remembered.seller` is the page's: the page stays, all rows remembered.
  - The panel's last row says how many rows are covered, and the age of the oldest.
- **`leafpeek/plugins/market_analyzer/page.py`**: `shop_section` draws the tone and the note.
- `checks.py`, `hovers.py`, `visits.py` and `store.py` are not touched.

**Tests:**

- `tests/test_market_remembered.py` (new): criteria 1 to 8 through page and drawing. Criterion 9 with a helper that makes up rows: the five tables are equal.
- `tests/test_market_deals.py`: these say the opposite of the new rule and are turned round, each with its reason:
  - `test_a_single_covered_place_keeps_no_label`
  - `test_a_scroll_the_scroll_bar_does_not_show_withholds_the_covered_row_s_label`
  - `test_a_position_that_is_no_longer_known_is_a_change`
  - `test_nothing_read_both_now_and_before_keeps_no_label`
  - `test_the_market_analyzer_has_no_copy_of_the_rule`: the shared rule is the helper now
- Tests that compare a covered row's labels with the ones before compare the words, and look for the new colour.
- `tests/test_market_row_values.py`, `tests/test_market_two_values.py`, `tests/test_market_checks.py`: the "To sell" window as today.
- `tests/hidden_drawings.py` and its stored drawings, if a covered row is among them.

**Done when:** criteria 1 to 10 hold. The five tables and `tools/count_hovers.py` are equal before and after over the 495 pictures.

## Documentation Sync

| Document | Step | What |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | 1, 3 | The helper, with an example of four lines, beside `covered`; the Market Analyzer no longer passes `unknown_differs` |
| `docs/design.md` [Design-Decision] | 1, 3 | Section 8.4: the rule and its numbers. Section 7.3: names the helper. Section 12.5: remembered rows, the "To sell" window, `_all_covered` gone |
| `docs/compatibility.md` [Compatibility] | 3 | The Market Analyzer from a browser, if its row speaks of covered rows |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | 1, 2, 3 | One file: "For plugin authors" first, then what changed for players |
| `docs/capabilities/`, `docs/taxonomy/` | 1, 2, 3 | As `capabilities.yaml` says; the Market Analyzer's gap about covered rows losing their labels goes |
| `README.md` | 3 | Only if its line on the Market Analyzer speaks of it |

Not fired: `CONTRIBUTING.md`, `AGENTS.md`, `docs/displays.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `examples/`.

## Verification that tests cannot do

- **The 495 pictures** are on the owner's Mac alone, so criteria 9 and 10 are run there by hand and their counts go into `implement/round-N.md`.
- **On Windows:** the overlay's violet labels beside a real shop, after step 3.
- **In play:** the QA plan in the spec, above all whether the violet disturbs as the hand passes over the rows.
- `leafpeek/platform/`, the dependencies and `web/` do not change.
