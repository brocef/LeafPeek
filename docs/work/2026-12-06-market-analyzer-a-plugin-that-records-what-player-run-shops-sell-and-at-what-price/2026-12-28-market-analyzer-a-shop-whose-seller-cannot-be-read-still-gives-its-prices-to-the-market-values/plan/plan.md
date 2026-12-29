# Plan: a shop whose seller cannot be read still gives its prices

Paths are in `rust/` unless they begin with `docs/`. No Python file changes. Where 0.4.1 has moved a file, the new place counts. The near tests run after each step (`cargo test -p` with the package's name), and `cargo dev test` once before the merge, on the Mac and on Windows.

**The order of the two items:** this one first. It makes the look and the way a name goes to it, which the item on Character Info uses.

Every new test is seen to fail first. Each step also names **planted faults**: changes that somebody makes to the finished code by hand, for a moment, to see that a test fails. `cargo dev faults` serves for that where it can.

## 1. Is it another player's shop?

First a measurement, since the whole plan rests on it.

- `reader/src/player_shop.rs`: `BUTTONS` gets a third look, `PLAYER_SHOP_BUY_ITEM`, with the pixels that tell it from both looks of "Open Store". A function `anothers(window, browser) -> bool`, with the same share of pixels as `own_open` (`ENOUGH_OF_BUTTON`).
- `types/src/player_shop.rs`: the field `buy_item: bool` of `PlayerShop`, "true where the button BUY ITEM stands, which only another player's shop has".
- `market/src/analyzer.rs`, `completed`: `false` where an older LeafPeek does not say it.
- `dev/src/newer.rs`: the field is taken out before the comparison with Python's books.
- Tests in `reader/src/player_shop.rs`: the three pictures, each covered by half and by more, exact and as a browser sends them. The own shop, open and stocked, never says `buy_item`.
- **Count it** in the stored pictures on the Mac and on the Windows computer: in how many shops of other players it is seen at least once, and in how many pictures of the own shop. Counts only.

**Planted faults:** compare with the orange look alone; take a quarter of the pixels for enough.

**Done when** it is in none of the own shop's pictures and in at least 19 of 20 of the others' shops. Else back to the spec.

## 2. The tables

- `market/src/store/opening.rs`: `SCHEMA` gets `unnamed` (id, server, channel, map, title, started, seen) and `unnamed_rows` (unnamed, name, item_id, category, price, per_bundle, count, sold, rows), and two indexes: by name, and by the look's `seen`. `Lacks` gets `unnamed`, for a file that is only read.
- Create `market/src/store/unnamed.rs`: `write_unnamed(look)`, `unnamed_of(name, since, world)` and `newest_unnamed(...)`. `write_unnamed` is counted by `Store::changes`, and `written_of` answers for it by the names of its rows.
- `market/src/store/writing.rs`: `write` takes the number of a look to delete, inside its own `whole`.
- `market/src/proof/evening.rs`, `market/src/proof/store.rs`: the two tables are left out where they are compared with Python's.
- Tests, new file `market/tests/unnamed_store.rs`: criterion 11 with a database of 0.4.0; a file that is only read; a write refused while another program holds the database; a program killed between two writes (criterion 13).

**Planted faults:** delete the look in a change of its own; delete it before the visit is written.

**Done when** the tests pass and the books `market-store`, `evenings` and `together` are equal.

## 3. The look

- Create `market/src/look.rs`: `Looks`, fed once for each picture. It holds the open look and the one that ended last, and decides:
  - `take(shop, context, now, picture)`: whether the picture goes on with the look, by the title, the rows at the same place, the world and the time ("What belongs to one look").
  - `to_write()`: the four conditions ("When a look is recorded"). The fourth is asked once, when the look begins, of `Visits`.
  - `named(seller)`: the rows, the beginning and the stored number, once.
- `market/src/visits.rs`: a way to ask for the open and the last ended visits, and `begin_with(rows, started)`, which begins a visit, or goes on with one, with what a look had. The seconds are those that are there: `GONE` and `JOIN`.
- Nothing calls it yet.
- Tests in `market/src/look.rs`: criteria 2, 3, 4 and 10, each edge at 1.9 and 2 seconds and at 59 and 61.

**Planted faults:** go on without comparing the title; ask for a title or a row, not both, after closing; ask the fourth condition anew at each picture, so that a name covered for more than a minute gets a record.

**Done when** the tests pass.

## 4. One price for each shop

The riskiest step, and still nothing writes a look.

- Create `market/src/one_shop.rs`: a function without a database. It takes an item's records of sellers and of looks, and gives the records that count, each with the shop that it is of: a seller, or a group of looks. The rules are those of "Which looks count as one shop".
- `market/src/store/reading.rs`: `Listing` gets the shop in place of a bare seller where prices are made. `sold`, `checked_listings`, `own_listings`, `sales` and `visits_of` stay with sellers alone.
- `market/src/prices.rs`: `values`, `low` and `item` go through it before a shop is left out. `newest_by_shop`, `paid_in_shops` and `most_in_a_visit` go by the shop. What is left out is a seller or a look.
- `market/src/names.rs`, `Store::counts`, `items`, `last_seen`, `newest_listings`: with the looks.
- `leafpeek/src/price.rs`: nothing to change, but its test gets a look.
- Tests in `market/src/one_shop.rs` and new file `market/tests/unnamed_prices.rs`: criteria 1, 5 and 6; three looks at one shop; a seller who sold out; a sold price beside a seller who only offers the item; two worlds, and no world; the open shop left out with those that say the same.
- A test with random shops: each true shop is looked at 1 to 5 times, with and without its name, at the same prices or under the same title. No value ever has more votes than there are true shops.

**Planted faults:** leave the open shop out first and compare then; compare a sold price with rows for sale; compare the title only; let a group keep its oldest price.

**Done when** the tests pass, and a database without looks gives every number as before (criterion 11). `resources/same_shop.py` in this item counted the rule on the owner's records. The same count with the finished code, on a copy, must give the same numbers.

## 5. Put together

- `market/src/analyzer.rs`: `step` feeds `Looks`, after `Visits` and once for each picture. What is to be written goes through `waiting`, so a database that refuses is waited for as with visits. `Key` and `KeptGroups` get the look that is left out.
- `market/src/analyzer/shop.rs`, `unnamed`: what is said, by whether the look is recorded.
- When the seller reads, `Looks::named` hands over to `Visits`. For the player's own name the look is only deleted.
- `market/src/page.rs`, `page/shop.rs`, `page/items.rs`, `page/cells.rs`: the words of the table, "Not read" in the seller's place, and the sentence of an empty list, which must not say any more that the name is needed.
- Tests, new file `market/tests/unnamed_shop.rs`, through `proof::evening::Evening`: criteria 7, 8, 9 and 12. For criterion 7 each evening is played twice, with the name read from the first picture and with the name coming late, and the table `listings` is compared.
- For criterion 9: 2,000 random evenings, with a seller for each row that the test knows and LeafPeek does not.
- The tests that expect "nothing is recorded" today (`market/tests/to_sell.rs` and those beside it) keep it where "BUY ITEM" is not seen.

**Planted faults:** hand over to the visit that is open, whoever's it is; keep the look after handing over; write a look for the own shop; make a sale from two looks.

**Done when** the tests pass, and the books are equal but for the words.

## 6. Looked at

- The stored pictures of other players' shops, played with their sellers blacked out, against the same with the sellers: the market values of all items are compared. Counts only. A value with more shops than with the sellers is a fault.
- The time of one drawing with 1,000 looks in the database, beside the same without: at most a tenth more.

**Done when** both are written into the implement round.

## 7. Documentation Sync

| Document | Change |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "Market Analyzer": what is kept of a shop whose seller does not read, and which such shops count as one |
| `README.md` [Public-API] | "Market Analyzer", if its text says that nothing is recorded |
| `docs/plugins.md` [Public-Plugin-API] | The field `buy_item` of `player_shop` |
| `docs/design.md` [Design-Decision] | "A shop whose seller does not read" (12.5): the new decision in place of the old one, the rule with its counts, and why no sales. "Two market values": what a shop is |
| `docs/privacy.md` [Privacy] | The table, "What the plugins note" and the part on the browser: shops are kept without a name too |
| `official-web-app/app/privacy/shared.tsx` | "the shops that you looked at, with prices and, where they were read, the names of their sellers": prepared as a draft, for the owner's specialist, and not put online by this item |
| `docs/compatibility.md` [Compatibility] | The Market Analyzer's record of player shops, from a browser: such shops are kept without a seller |
| `docs/release-notes/upcoming/2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values.md` [User-Visible] | Under "Changed", and one for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |

`docs/screenshots/` shows no such shop. **Done when** `tcw validate` passes.

## Verification

What no test shows, for the owner's trial: whether the sentence comes at the right moment, and whether "BUY ITEM" is seen in every shop of an ordinary evening.
