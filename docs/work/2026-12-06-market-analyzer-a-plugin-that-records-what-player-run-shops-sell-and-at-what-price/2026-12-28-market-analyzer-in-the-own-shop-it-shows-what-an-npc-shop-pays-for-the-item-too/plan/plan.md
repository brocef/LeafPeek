# Plan: the own shop shows what an NPC shop pays

**Waits for** the item "The switch: Python leaves main", which is recorded as a blocker. No step changes a Python file.

The near tests run after each step, the whole run (`cargo dev test`, in `rust/`) once before the merge. Paths without a folder are in `rust/market/src/`.

## 1. The scrolled piece

- Look at the result of the collection task `tasks/npc-shop-scrolled-piece.yaml` (added with this plan) in the data folder. Compare the price in the picture with the `price` of that item at OSMS.
- Write the answer in the implement round, and take the matching rule of the spec, "Equipment that was scrolled". With no picture, take the rule for "no picture yet".
- Remove the task file once its result is used.

**Done when** the implement round names the rule and the numbers it rests on. No picture and no player's name goes into the repository.

## 2. The tables of today, brought up to date

A commit of its own, so that OSMS's own changes do not mix with ours.

- Run `cargo dev tables update`, which changes `leafpeek/tables/items.json`, `maps.json` and `equipment.json`. OSMS changed its maps on 2026-12-17, so the maps and the generation id can differ.
- Read the changes it prints.

**Done when** the tests of `rust/reader` pass. If nothing changed, there is no commit.

## 3. The price comes into the item table

- `rust/dev/src/making/tables.rs`: first the tests of criterion 13, with small made-up files. Then a function that reads an OSMS `price` (a whole number above 0, or the same as text; none for a missing one, null and 0; else an error that
  names the record). `build` sets `npc_price` for records of `items.json` alone. The head of the file and `ABOUT`'s "changes" name the price.
- `rust/dev/src/making_book.rs`: for the cases whose name begins with `tables`, take `npc_price` and the new words of "changes" out of Rust's answer before comparing. Print once that this is done, and why.
- Run `cargo dev tables update` again and commit the table with the code.

**Done when** the new tests pass, the making book is equal, and the difference of `items.json` shows only `npc_price` and the `about` block.

## 4. The program knows the price

- `rust/reader/build.rs`, `items`: write `npc_price` for each `Item`: the price when all its records have the same one, else `None`.
- `rust/reader/src/tables/items.rs`: the field `npc_price: Option<u32>`, and `pub fn npc_price(name: &str) -> Option<u32>`, which answers only when all items of the name, in every category, have the same price.
- Tests beside the code: Brown Skullcap 300, Pink Jester 1,800, Red Potion has one; Arrows for Bows, Leaf, Blue Moon and an unknown name have none.

**Done when** the tests of `rust/reader` pass and the books that ask the item table are equal.

## 5. The words

- Create `npc.rs`, named in `lib.rs`:
  - `beside(name, each)`: `NPC 300`, `NPC 3 each`, `NPC 1,500+`, or nothing. Whether it is a throwing star is asked of `stacks::whole_stack` with the item's number from the table.
  - `under_mouse(name, values)`: the line of the spec, from the NPC price and the two market values.
- Tests beside the code: criteria 4, 5 and 11, and that the longest line, `NPC 38,000+, market sold 99,999, listed 99,999`, has no more than the 47 letters of `under_mouse::LETTERS`, which becomes visible to `npc.rs`.

**Done when** these tests pass. Nothing is drawn yet.

## 6. Beside the rows

The riskiest step, since it touches how labels are placed. It adds a last step and changes none before it.

- `analyzer/labels.rs`: `Beside` gets `npc: &str`. What `beside_row` does today becomes an inner function, unchanged. Around it: with a text in `npc` and at least one label drawn, put it at the end of the first line; else, if there is only
  one line and two fit the height, move that line up and put it below; else leave it out.
- First the tests, in the same file: criteria 1, 2, 6 and 7 with `beside_row` alone.
- `analyzer.rs`: the field `npc_prices`, true in `new`, and for the feature `proof` alone a function that turns it off.
- `analyzer/shop.rs`, `beside_rows`: give `npc` for a row that is not sold, in the own shop, with "Values" shown, by the rule of step 1.
- `proof/evening.rs` and `proof/together.rs`: turn it off. `rust/dev/src/evenings.rs` prints that the evenings are played without it, and why. `rust/dev/src/plugin_program.rs` does the same if the book of the host's plugins differs.
- Create `rust/market/tests/npc_price.rs`: it plays pictures of a made-up shop through `plugin::Runner`, on a store in a temporary folder (`tests/folder/mod.rs`). Criteria 3, 5, 8 and 9.

**Done when** the new tests pass and all books of the market are equal.

## 7. The item under the mouse

- `under_mouse.rs`: `name(now)`, the hovered item's name for as long as something is told of it.
- `analyzer/shop.rs`, `shop`: in the own shop, work out the line from that name. Market values come from `Analyzer::values`, as for the rows, and are left out for equipment that needs a hover and for a name of different items. Add the line
  to the card in the group `values`, and to the first of `under_lines`.
- `rust/market/tests/npc_price.rs`: criteria 10 and 11, with a description beside the shop that belongs to no row.

**Done when** these tests pass and the books are equal.

## 8. The page

- `page/shop.rs`: `ShopRow` gets the NPC price's text; `shop_section` the column, `shop_row` its cell, `below_the_shop` the sentences on it. `analyzer/shop.rs`, `page_shop`, fills it in the own shop alone, by the same rule as beside the rows.
- `rust/market/tests/npc_price.rs`: criteria 8 and 12.

**Done when** these tests pass, and the page was looked at in a browser with a made-up own shop, in a wide window and in one 400 pixels wide.

## 9. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": the own shop's rows, the line for the hovered item, the page, the plus, and when nothing is shown |
| `docs/game-data.md` [Game-Tables] | The table of files, and "What was changed": the price is kept, from which file, the price written as text, what it means, and the evidence from the request. "prices" leaves the list of what is left out |
| `docs/design.md` [Design-Decision] | The section on the game's tables: what is kept, with the date |
| `leafpeek/plugins/market_analyzer/plugin.yaml` | The description of `values` names the NPC price. If a book holds the old words, the comparison names the change |
| `docs/release-notes/upcoming/2026-12-28-market-analyzer-in-the-own-shop-it-shows-what-an-npc-shop-pays-for-the-item-too.md` [User-Visible] | A note under "New" |
| `docs/capabilities/`, `docs/taxonomy/` | The two capabilities and the term `npc-price`, as `capabilities.yaml` says |

Looked at, and not touched: `docs/screenshots/` (its pictures of a shop show another player's), `docs/privacy.md` (nothing new is read or sent), `docs/compatibility.md`, `docs/plugins.md`, and `README.md`, whose description of the plugin
is covered by `docs/bundled-plugins.md`.

**Done when** `tcw validate` passes.

## 10. Sizes, and the whole run

- Build the released program and the reader for web pages before and after, and note the sizes (criterion 15).
- `cargo dev test`, `npm test`, and the rules check for `rust/`, on the Mac. The tests on the Windows PC too.

**Done when** all pass and the sizes are in the implement round.

## Verification

What no test shows, for the owner's trial at the end:

- On the game, the labels of a full own shop can be read, and the chat box is still usable.
- An item in the inventory gives its line on the card while the own shop is being stocked.
- The price of three items agrees with what an NPC shop shows for them.
