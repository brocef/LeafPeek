# Plan: a shop whose seller cannot be read still gives its prices

Paths are in `rust/` unless they begin with `docs/`. No Python file of the program changes. Where 0.4.1 has moved a file, the new place counts. The near tests run after each step (`cargo test -p` with the package's name), and `cargo dev test` once before the merge, on the Mac and on Windows.

This item and the one on the window Character Info can be built in either order. Both need the field `buy_item` of step 1: the first one built adds it.

Every new test is seen to fail first. Each step also names **planted faults**: changes that somebody makes to the finished code by hand, for a moment, to see that a test fails. `cargo dev faults` serves for that where it can.

## 1. Is it another player's shop?

First a measurement, since the whole plan rests on it.

- `reader/src/player_shop.rs`: `BUTTONS` gets a third look, `PLAYER_SHOP_BUY_ITEM`, with the pixels that tell it from both looks of "Open Store". A function `buy_item(window, browser) -> bool`, with the same share of pixels as `own_open` (`ENOUGH_OF_BUTTON`).
- `types/src/player_shop.rs`: the field `buy_item: bool` of `PlayerShop`, "true where the button BUY ITEM is seen, which only another player's shop has".
- `market/src/analyzer.rs`, `completed`, and `helpers/src/shop_window.rs`, `read_shop`: `false` where an older LeafPeek does not say it.
- `web/src/proof/newer.rs`: the field is taken out before the comparison with Python's books.
- Tests in `reader/src/player_shop.rs`: the three pictures, each covered by half and by more, exact and as a browser sends them. The own shop, open and stocked, never says `buy_item`.
- **Count it** in the stored pictures, with a test that is left out unless asked for (`market/tests/buy_item_recordings.rs`): in how many shops, pictures and pages of other players it is seen, how many rows are lost, and in how many pictures of the own shop it is. Counts only.

The button lit under the mouse needs no picture of its own: the hand lies over it then.

**Planted faults:** compare all pixels, not only those that tell the look; take a quarter of the pixels for enough.

**Done when** it is in none of the own shop's pictures and in at least 19 of 20 of the others' pages. Else back to the spec. Counted on 28 December 2026: 0 of 1,983 and 169 of 171.

## 2. The tables

- `market/src/store/opening.rs`: beside `SCHEMA`, whose text is Python's, a text of its own makes `unnamed` (id, server, channel, map, title, started, seen) and `unnamed_rows` (unnamed, name, item_id, category, price, per_bundle, count, sold, rows), and three indexes: rows by name and look, rows by look, and looks by `seen`. Neither table goes into `REQUIRED`, since an older file lacks them.
- All of it is one change, under `unless_refused` as `INDEXES` is. In `SCHEMA`, a refusal would put an empty store in memory in the old prices' place.
- The store knows whether it lacks either table, also one that may be written. Then no question reads the other one, and the next look to be written makes them. A file that was locked at the start hands that on when it is opened (`open_awaited`).
- `drop_broken_worlds` does the same for `unnamed`.
- Create `market/src/store/unnamed.rs`: `write_look(look)`, which writes a look and its rows in one `whole` and is counted by `Store::changes`; and `unnamed_of(name, since, world)`, which gives `Listing`s without a seller (`Listing::seller` becomes an `Option`) and with the look's number below 0 as `visit`, so that it is never taken for a visit's.
- `market/src/proof/evening.rs`, `market/src/proof/store.rs`: the two tables are left out where they are compared with Python's.
- Tests, new file `market/tests/unnamed_store.rs`: criterion 11, with a database of 0.4.0, one that has only the first of the tables, only the second, and one without the indexes, each opened for writing and for reading only; a disk that is full; a world that is no valid text; a write refused while another program holds the database.

**Planted faults:** set `Lacks.unnamed` by the first table alone; write the rows in a change of their own.

**Done when** the tests pass and the books `market-store`, `evenings` and `together` are equal.

## 3. The look

- Create `market/src/looks.rs`: `Looks`, fed once for each picture with the shop, what is known beside it (`Context`) and the time. It holds the open look with the rows of the pictures that show "BUY ITEM", and whether the own shop was seen since the shop was last out of sight.
- It gives back what is to be written, by "What a look holds" of the spec. A look of which no row counts is not written.
- Nothing calls it yet.
- Tests in `market/src/looks.rs`: criteria 6, 7 and 8, each edge at 1.9 and 2.1 seconds; a title that does not read for one picture; another title; another world, and one that becomes known; pages turned down and up.

**Planted faults:** keep "BUY ITEM" once seen for the whole look; let it count for the rows before it; begin a look right after the own shop; go on after a picture without the shop.

**Done when** the tests pass.

## 4. One price for each shop

The riskiest step, and still nothing writes a look.

- Create `market/src/shops.rs`: `ShopId`, a type with two cases, a seller or a title. `Listing::shop()` in `market/src/store/reading.rs` gives it, and what is left out is a list of them. So a title is never taken for a seller of that name.
- `market/src/prices.rs`: `Recorded` has an item's records and sales, read once, and is the one place that says which looks give way: for what is asked those whose title a seller's record has, and for what was sold those whose title a seller has of whom something was sold. That seller's titles are those of all their records of the item. A record with `own` true takes no look away.
- `values`, `low` and `item` read `listings_of` and `unnamed_of` together, the newest first, and go through these functions before a shop is left out. `newest_by_shop`, `lowest_of_shops`, `paid_in_shops` and `most_in_a_visit` go by `Listing::shop()`.
- The history, the averages and "how many" of an item take the looks that are left: of what is for sale by the one rule, and of what was sold by the other.
- `listings_of`, `checked_listings`, `own_listings`, `sales`, `newest_listings` and `counts` stay as they are, with sellers alone.
- `market/src/page/items.rs`: the overview's values as in `item`. `Store::items` and `identity`: also names that only looks have, for the search.
- Tests, new file `market/tests/unnamed_prices.rs`: criteria 1 to 5; a seller who sold out; a title that two sellers have; a noticed sale of a seller beside a sold row of a look; two worlds, and no world; the open shop left out by its title, and with a name by both; the own shop left out beside looks with its title; a seller called like a look's title; "Seen sold" of three looks at one price; a sold row in the history.
- A test with random shops, each with its own title, its own prices that stay, looked at 1 to 5 times with and without the name, the whole list each time. Each value, and the number of shops behind it, is that of the same evening with all names known.

**Planted faults:** leave the open shop out first and drop looks then; let the own shop take looks away; take sellers who only offer the item for the sold value; let a title keep its oldest price.

**Done when** the tests pass, and a database without looks gives every number as before (criterion 11).

## 5. Put together

- `market/src/analyzer.rs`: `step` feeds `Looks` once for each picture, before anything that can end the step early: a picture that the visits know already, records that cannot be read, and the first write. A look that the database refuses waits and is tried again, as visits are, in a list of its own. `Key` and the kept verdicts get all that is left out, the seller and the title. `Visits` and `Store::write` do not change.
- `market/src/analyzer/shop.rs`, `SELLER_NOT_READ`, and `market/src/page/shop.rs`, `NoShop::said`: the new sentence once the look is written, else today's. "Under the mouse" (`market/src/page.rs:338`) stays, since nothing is kept of a hover there.
- `market/src/page/cells.rs`, `seller`: "Not read" where the seller is empty, with the title as its note.
- Tests, new file `market/tests/unnamed_shop.rs`, through `proof::evening::Evening`: criteria 9, 10, 12 and 13.
- For criterion 9 each of 2,000 random evenings is played twice, with the looks and without, and every table of today is compared row for row. So a sale too many and a sale too few both fail. The example of the spec is a test of its own, with exactly 2 sold.
- The tests that expect "nothing is recorded" today (`market/tests/to_sell.rs` and those beside it) keep it where "BUY ITEM" is not seen.

**Planted faults:** add a look's rows to the visit that begins; feed `Looks` twice for one picture; write a look for the own shop.

**Done when** the tests pass, and the books are equal but for the words.

## 6. Looked at

- `resources/replay.py` counts the rule on the owner's records. The finished code, on a copy of them with the same sellers hidden, must give the same values. Counts only.
- The time of one drawing with 1,000 looks in the database, beside the same without: at most a tenth more. The first drawing after a write reads all prices anew, so there the looks may cost what as many more visits do.

**Done when** both are written into the implement round.

## 7. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": what is kept of a shop whose seller does not read, and that the title tells which are one shop |
| `README.md` [Public-API] | "Market Analyzer", if its text says that nothing is recorded |
| `docs/plugins.md` [Public-Plugin-API] | The field `buy_item` of `player_shop` |
| `docs/design.md` [Design-Decision] | "A shop whose seller does not read" (12.5): the new decision in place of the old one, the rule with its counts, why nothing goes to a seller later, and a dated line in the review history. "Two market values": what a shop is |
| `docs/privacy.md` [Privacy] | The table, "What the plugins note" and the part on the browser: shops are kept without a name too |
| `official-web-app/app/privacy/shared.tsx` | Not changed by this item. A comment on the item says what the Privacy Policy must say, for the drafts that wait for the owner's specialist |
| `docs/compatibility.md` [Compatibility] | The Market Analyzer's record of player shops, from a browser: such shops are kept without a seller |
| `docs/release-notes/upcoming/2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values.md` [User-Visible] | Under "Changed", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

`docs/screenshots/` shows no such shop. **Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial: whether the sentence comes at the right moment, whether "BUY ITEM" is seen in every shop of an ordinary evening, and whether "Not read" on an item's page disturbs where the name came later.
