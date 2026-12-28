# Plan: the own shop shows what an NPC shop pays

**Waits for** the item "The switch: Python leaves main", which is recorded as a blocker. No step changes a Python file.

The near tests run after each step, the whole run (`cargo dev test`, in `rust/`) once before the merge. Paths without a folder are in `rust/market/src/`.

## 1. The tables of today, brought up to date

A commit of its own, so that OSMS's own changes do not mix with ours.

- Save OSMS's four files once (`meta.json`, `items.json`, `cash_shop.json`, `maps.json`), in a new folder outside the repository. This step and the next both read them from there, so that the next commit differs in the price alone.
- Run `cargo dev tables update --from <that folder>`, which changes `leafpeek/tables/items.json`, `maps.json` and `equipment.json`. OSMS changed its maps on 2026-12-17, so the maps and the generation id can differ.
- Read the changes it prints.

**Done when** the tests of `rust/reader` pass. If nothing changed, there is no commit.

## 2. The price comes into the item table

- `rust/dev/src/making/tables.rs`: first the tests of criterion 13, with small made-up files. Then a function that reads an OSMS `price` (a whole number from 1 to 999,999, or the same as text; none for a missing one, null and 0, and for a record with
  `notSale` 1 in its `stats`; else an error that names the record). `build` sets `npc_price` for records of `items.json` alone. The head of the file and `ABOUT`'s "changes" name the price.
- `rust/dev/src/making_book.rs`: for the cases whose name begins with `tables`, take `npc_price` and the new words of "changes" out of Rust's answer before comparing. Print once that this is done, and why.
- Run `cargo dev tables update --from <the same folder>` and commit the table with the code.

**Done when** the new tests pass, the making book is equal, and the difference of `items.json` shows only `npc_price` and the `about` block.

## 3. The program knows the price

- `rust/reader/build.rs`, `items`: write `npc_price` for each `Item`: the price when all its records have the same one, else `None`.
- `rust/reader/src/tables/items.rs`: the field `npc_price: Option<u32>`, and `pub fn npc_price(name: &str) -> Option<u32>`, which answers only when all items of the name, in every category, have the same price.
- Tests beside the code: Brown Skullcap 300, Pink Jester 1,800, Red Potion has one; Arrows for Bows, Leaf, Blue Moon and an unknown name have none.

**Done when** the tests of `rust/reader` pass and the books that ask the item table are equal.

## 4. The words

- Create `npc.rs`, named in `lib.rs`:
  - `beside(name, each)`: `NPC 300`, `NPC 3 each`, `NPC 1,500+`, or nothing. Whether it is a throwing star is asked of `stacks::whole_stack` with the item's number from the table.
  - `under_mouse(name, values)`: the line of the spec, from the NPC price and the two market values.
    Where it has more than the 47 letters of `under_mouse::LETTERS`, which becomes visible to `npc.rs`, "listed" is left out first, then "sold".
- Tests beside the code: criteria 4, 5 and 11, with `NPC 999,999+, market sold 99,999, listed 99,999` (47 letters) in full, and a longer one cut.

**Done when** these tests pass. Nothing is drawn yet.

## 5. Beside the rows

The riskiest step, since it touches how labels are placed. It adds a last step and changes none before it.

- `analyzer/labels.rs`: `beside_row` stays as it is. A new function, `with_npc`, takes the labels it drew and the NPC price's text. With at least one label drawn, it puts the text at the end of the first line; else, if there is only
  one line and two fit the height, it moves that line up and puts the text below; else it leaves it out.
  - It places the new label with `Lines::line`, which keeps it inside the window's area.
  - It is told whether the line's last label is the percent or a sign alone, whose letters are wider (`wide`), so that the two do not overlap.
- `analyzer/shop.rs`, `beside_rows`: call it last in `beside`, after the sign `-` was settled. That compares the texts of two drawings (`shop.rs:385`), and an NPC price in one of them alone would take the sign away.
- First the tests: in `labels.rs` criteria 1, 2, 6 and 7, and a percent alone on its line; through `beside_rows` the row with the sign `-`, at text sizes 1 and 1.4 (criterion 7).
- `analyzer.rs`: the field `npc_prices`, true in `new`, and for the feature `proof` alone a function that turns it off.
- `beside_rows` gives the text for a row that is not sold, in the own shop, with "Values" shown.
- `proof/evening.rs` and `proof/together.rs`: turn it off. `rust/dev/src/evenings.rs` prints that the evenings are played without it, and why. `rust/dev/src/plugin_program.rs` does the same if the book of the host's plugins differs.
- Create `rust/market/tests/npc_price.rs`: it plays pictures of a made-up shop through `plugin::Runner`, on a store in a temporary folder (`tests/folder/mod.rs`). Criteria 3, 5, 8 and 9.

**Done when** the new tests pass and all books of the market are equal.

## 6. The item under the mouse

- `under_mouse.rs`: `name(now)`, the hovered item's name while it still stands (`stands(now)`; `last()` gives it for longer). None for an item that `miss` took up again from `before`, which is noted there until the next `see`.
- `analyzer/shop.rs`, `shop`: in the own shop, work out the line from that name. Market values come from `Analyzer::values`, as for the rows, and are left out for equipment that needs a hover and for a name of different items. Add the line
  to the card in the group `values`, and to the first of `under_lines`.
- `rust/market/tests/npc_price.rs`: criteria 10 and 11, with a description beside the shop that belongs to no row. Among them:
  - `the_line_goes_two_seconds_after_the_description`
  - `a_description_that_did_not_read_brings_back_no_earlier_item`
  - `the_line_goes_when_the_own_shop_is_left`
  - `the_line_goes_when_another_shop_opens`

**Done when** these tests pass and the books are equal.

## 7. The page

- `page/shop.rs`: `Shop` gets `npc_prices`, whether NPC prices are given, and `ShopRow` the price's text. `shop_section`'s column, `shop_row`'s cell and `below_the_shop`'s sentences depend on `npc_prices`.
- `analyzer/shop.rs`, `page_shop`: set it in the own shop, unless the analyzer's own `npc_prices` is off, and fill the text for each row that is not sold. `proof/store.rs` leaves it off.
- `rust/market/tests/npc_price.rs`: criteria 8 and 12.

**Done when** these tests pass, and the page was looked at in a browser with a made-up own shop, in a wide window and in one 400 pixels wide.

## 8. The evenings with NPC prices on

- `proof/evening.rs`: an evening can be played with NPC prices on.
- `rust/dev/src/evenings.rs`: play each evening of `market.jsonl.gz` that shows an own shop a second time so, beside the first. Compare the two after each step: the database and the log as they are, the drawings for each choice of
  groups, as `hidden.rs` reads them, since a moved label is drawn under other conditions.
- Before comparing, take out what this change adds: the labels that begin with `NPC`, the card's line, the ending behind the name under the mouse, the page's column and its sentences. Allow one difference: a row's only line that stands
  higher by exactly the step from one line to two, with an `NPC` label below it. Print how many evenings were played so, and how many lines moved.

**Done when** nothing else differs, and a fault planted in `with_npc` (the sign left out) is found.

## 9. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": the own shop's rows, the line for the hovered item, the page, the plus, and when nothing is shown |
| `docs/game-data.md` [Game-Tables] | The table of files, and "What was changed": the price is kept, from which file, the price written as text, the upper bound, that items with `notSale: 1` get none and why, what it means, and the evidence from the request. "prices" leaves the list of what is left out |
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
