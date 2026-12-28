# Plan: the prices stand beside the game's window "To sell"

Paths are in `rust/` unless they begin with `docs/` or `leafpeek/`. Start when the two blocking items are merged. No Python file changes. The near tests run after each step, `cargo dev test` once before the merge.

## 1. The item at the hand

The riskiest step, and nothing uses it yet.

- `reader/src/pointer.rs`: the place of the dragged item from the hand's, 4 rows above and 5 columns left, as a constant of its own. At double size (`Context.start`) also one row more, one column more, and both (four places). `DRAGGED` with its margin stays, since it tells what may be covered.
- Create `types/src/dragged_item.rs`: `DraggedItem { hand, mouse, tab, part, fits, unknown }`: the hand's form, the slot under the mouse's point, the tab and its part, each slot that fits with its item's picture as text, and each slot of which it is not known. `types/src/lib.rs`, `types/src/readings.rs`.
- `reader/src/descriptions/mod.rs`: a second reader, `described_picture`: 64 × 64 pixels from 20 rows below the area's corner, every other one taken. They begin 5 columns in for equipment and 4 for other items; the right one is where each pixel stands twice.
- Create `reader/src/dragged_item.rs`: the panel, found by the inventory's title as `inventory.rs` does, and the reader. In a browser's pictures it answers `not_open`. For a slot's own pixels it uses rows 2 to 19 and columns 2 to 29, without the empty colour and without `slots::is_shadow`.
- `reader/src/analysis.rs`: at the end of `ALL`. `dev/tests/repository/private.rs`: the value, as one without a player's words. `web/src/proof/`: taken out of Rust's answers before the comparison, as `to_sell` is.
- Tests beside the code, with made slots and the hand's template blended as the game does: the right slot; two alike; a Red Potion beside an Orange one; another item; a slot under the hand; one under another window; an item with fewer than 30 pixels; one step of rounding; at double size each of the four places, and at normal size only the one; a closed hand with nothing.

**Done when** these tests pass and the books are equal.

## 2. The rule

- Create `market/src/to_sell.rs`: `Following`, with `take(picture)`, once for each picture, and `item()`, the item of the open window. A picture is a small struct: the time, the description with its slot, the hand, the slots that fit and are covered, and whether the window is open. It uses only values read in the newest picture.
- `market/src/lib.rs`: its name.
- Whether the box must be on: for equipment, and for what `stacks::whole_stack` names.
- `same_item(described, slot)`: whether the slot shows the described picture, at each pixel that is the slot's own.
- Tests beside the code: one for each line of "The rule" and of "The cases asked about", the seventeen sequences of `resources/rule.py`, the two potions, and criterion 10.

**Done when** these tests pass.

## 3. The recordings

- Create `market/tests/to_sell_recordings.rs`: the three recordings through the reader and the rule, at every picture, every second, third and fourth one, with each picture left out in turn, and with each stretch left out. Expected are the counts of the spec, with 6 of 6 and 11 of 12 openings as the least, and for each picture the slots in `resources/facts.jsonl` of this item. It is skipped, and says so, where the recordings are absent.
- On the Windows PC, before anything is built, the trial in Python: `PYTHONPATH=<tree> <Python> resources/pictures.py <recordings> <the eight names>` prints counts only. Then the same recordings through the Rust reader (criterion 11).
- Measure criterion 12.

**Done when** nothing is wrong anywhere. If an item is wrong once, stop and return to the spec. If the half colours on Windows need more than one step, count again, with that number, which of the 101 pictures that come with LeafPeek fit for another one, before taking it.

## 4. The lines

- Create `market/src/analyzer/to_sell.rs`:
  - `lines(...)`: the name and the texts, from `Analyzer::values` or `group`, with the same checks for a name of different items as `Analyzer::prices` and `own_words` have, `prices::value_words`, `own_words` and `npc::beside`. The own character is left out of the market values, as in the own shop.
  - `place(window, room, lines, size)`: the first of the four places with room. The width of a line is counted with `labels::wide`.
- `market/src/prices.rs`: the words of both market values without a row's own price, taken out of `value_words`, so that both use the same.
- `market/src/analyzer.rs`: the field for `Following`, fed once for each picture, before the shop is drawn and also when no shop is read. The lines are drawn with `labels::by_choice`, once two pictures had the window at one place.
- `leafpeek/plugins/market_analyzer/plugin.yaml`: `dragged_item` in `reads`; the descriptions of `values` and `own_prices` name the window.
- `market/tests/to_sell.rs`: criteria 4 to 10, through `plugin::Runner` on a store in a temporary folder.

**Done when** these tests pass and the market's books are equal.

## 5. Looked at

- Play the three recordings with the plugin on a canvas in a file, with made-up prices, and look at each opening: the lines are readable, and none lies on the window. No picture of it is committed.

**Done when** all six openings were looked at.

## 6. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": the lines beside the window, when there are none (also at fewer than 2 pictures a second), and what helps then: hold the mouse on the item for a moment before dragging it |
| `docs/plugins.md` [Public-Plugin-API] | The table of panels: `dragged_item` and `described_picture` |
| `docs/design.md` [Design-Decision] | The dragged item (half and half, its place, the test), the rule with its counts, that it does not work below 2 pictures a second, and why the typed price is not read |
| `docs/compatibility.md` [Compatibility] | The prices beside "To sell": the Mac, Windows as step 3 finds, a browser not supported |
| `docs/release-notes/upcoming/2026-12-28-market-analyzer-the-market-values-your-last-price-and-the-npc-price-stand-beside-the-game-s-window-to-sell.md` [User-Visible] | A note under "New", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

Looked at, and not touched: `docs/privacy.md` (nothing new is kept or sent), `README.md`, `docs/screenshots/`.

**Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial:

- In play the lines come soon enough to help, and the name is that of the item just dragged.
- Two pieces of one picture with different stats, dragged one after the other, each have their own name and prices.
- Throwing stars, which were not recorded on the Mac.
