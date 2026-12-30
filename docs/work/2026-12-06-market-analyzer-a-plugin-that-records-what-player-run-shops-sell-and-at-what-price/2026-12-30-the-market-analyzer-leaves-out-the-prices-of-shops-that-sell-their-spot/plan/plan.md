# Plan: the Market Analyzer leaves out the prices of shops that sell their spot

Paths without a folder are in `rust/market/src/`. The near tests (`cargo test -p leafpeek-market`) and the market's books run after each step. The whole run comes once, at the end.

There is no list of exceptions, unless the owner names an item (spec, section 4).

## 1. The rule alone

- Create `spot_price.rs`, named in `lib.rs`. `spot.rs` exists and means a row's place, so the new file does not take that name.
- A function for the lowest spot price of a name, or none. So a name is looked up once for many records, whose prices for one are compared with it.
- Tests beside the code: criteria 1, 2 and 3.

**Done when** these pass. Nothing uses it yet.

## 2. Three shops after the leaving out

The step that changes most answers, so it stands alone in a commit.

- `prices.rs`: `value_of_paid` and `value_of_asked` count what `middle` keeps, and `how` names that number. `middle` stays.
- `of_group`: the few prices are all of them where no value came out.
- `rust/dev/src/market_store.rs` and `evenings.rs`: look at each difference, then name those cases with the reason.
- `rust/books/market-played.jsonl.gz`: written anew, in the same commit.
- Tests: the second column of the spec's markets.

**Done when** all market books agree but for the named cases.

## 3. Spot prices leave every figure

- `prices.rs`: `lowest_of_shops`, `paid_in_shops`, `most_in_a_visit`, `days`, `lowest_now` and `item` pass over spots. `newest_by_shop` still sees them, and so does `Recorded`, which decides whose looks count.
- `prices.rs`, `own_last`, and `store/reading.rs`, `own_listings`: take the newest visit with a row that is no spot. `OwnLast` says when there were only spots.
- `prices.rs`, `InFull`: how many prices were left out.
- The comparisons and the played book, as in step 2.
- Tests: criteria 4, 5, 6 and 10, and the figures of 9.

**Done when** these pass and the books agree but for the named cases.

## 4. "spot?" on the overlay

- `analyzer/labels.rs`: "spot?" as a sign with the percent's place and width. `with_npc` knows it as one of the wide texts.
- `analyzer/shop.rs`, `beside_rows`: no percent for a spot, the sign in its place, also on a sold row. It counts as no deal.
- `analyzer/to_sell.rs` needs no change: a test shows it.
- Create `rust/market/tests/spot_price.rs`, which plays made-up shops as `npc_price.rs` does: criterion 7, at text sizes 1 and 1.4, and "To sell" of criterion 10.

## 5. "spot?" on the page

- `page/cells.rs`: the chip and its hint.
- `page/shop.rs`: the open shop and the Overview's card.
- `page/items.rs`: who lists the item, what was recorded last, the last own price, and the line on left-out prices.
- `rust/market/tests/spot_price.rs` and `spot_values.rs`: criteria 8 and 9.

## 6. The situations for the version in TypeScript

- `rust/dev/src/played/market/situations.rs`: a shop with one spot, one with a spot among wares, a sold spot, the own spot, and an item seen in 3 real shops and 3 spots. Made-up names of players, and item names that the item table has. Taking the rule out must make the comparison fail (criterion 14).
- Write `market-played.jsonl.gz` anew, and name in `rust/books/faults-played.md` the planted faults: each condition of the rule taken away, one at a time.
- A comment on the item `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit` that the rule goes there too.

## 7. Time and the owner's records

- Measure before step 1 and after step 5 as criterion 12 says, through `lockf -k /tmp/mac-heavy-tests.lock`.
- Count the spots among the records up to 30 December 2026, opened for reading only (criterion 13).

## Documentation Sync

- `docs/design.md`, "How they are made": the rule, why an NPC's price, and the 3 shops after the leaving out.
- `docs/bundled-plugins.md`, "Market Analyzer": what "spot?" means.
- `docs/release-notes/upcoming/2026-12-30-the-market-analyzer-leaves-out-the-prices-of-shops-that-sell-their-spot.md`.
- The capability `plugins/market-analyzer`, the new term `spot-price`, and `market-value`.
- `README.md` and `docs/screenshots/`: only if a picture there changes. Not expected.

## Verification

- `cargo fmt`, Clippy, `check-rules`, `tcw validate`, the build for the browser, and one full `cargo dev test` through the lock.
- **By a person:** the QA plan. No test can say whether a shop in the game really sold its spot.
