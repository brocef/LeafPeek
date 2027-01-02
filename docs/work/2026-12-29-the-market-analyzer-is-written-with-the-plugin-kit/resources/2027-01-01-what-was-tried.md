# What was tried for the market records

1 January 2027, Apple M5 Max, macOS, Python 3.14 with SQLite 3.54, Node 24, Chromium 159 without a window. Load 3 to 10. The programs are in `trial/`; the made-up stores are not in the repository. This takes the place of the numbers of the first version of the spec, which came from tables that lacked worlds, spots, shops without a seller and `stocked`.

## The comparison

`trial/change.py` makes the new store from an old one, by `market-records.sql` and `one-day.sql` as they stand. `trial/views.sql` lays the old names over it, and `trial/compare.rs` asks today's Rust code for everything: for world A, world B and no world given, all 1,050 items, on days 60, 120, 180, 240, 300 and 364.

| | Compared | 40 days: other | 30: other | 14: other, of them gone |
|---|---|---|---|---|
| Listed and sold value, 7 and 14 days | 6,867 | 0 | 0 | 0 |
| The same, 30 days | 8,445 | 0 | 0 | 8,096, 3,716 |
| Equipment listed | 1,921 | 0 | 0 | 1,772, 1,232 |
| Equipment sold | 643 | 0 | 26, 6 of them new | 594, 430 |
| Clean price, 7 and 30 days | 5,531 | 0 | 0 | 4,507, 948 |
| Your last price | 18,900 | 0 | 0 | 0 |
| Whether your shop had it | 18,900 | 0 | 0 | 0 |
| An item in full | 9,900 | 0 | 0 | 0 |
| A piece in full | 31,388 | 0 | 157 | 19,400 |
| The list of items | 6,300 | 0 | 0 | 0 |
| Number and category | 9,900 | 0 | 0 | 0 |
| The 20,000 newest listings | 120,000 | 0 | 0 | 24,643 |

Visits, offers, rows and sales came to the same numbers on each day.

**Why there are more values than in the first version** (11,581): it did not ask without a world. Number and category differed there in 8 cases; they no longer do, since `item.first` keeps which record came first.

**The second store** is the made-up year with 3,559 offers, 265 sales and 94 rows without a seller at prices for a spot; four own shops, in two worlds and without one; a twelfth of the sellers seen in both worlds; own rows that count as no listing; titles that a shop without a seller shares with one that has one. 23,667 values, none different, and nothing else either.

After the last change of the statements for sold rows, which no value uses, days 60, 240 and 364 of the second store were compared once more, without a difference.

**Planted faults,** day 240 of the second store:

| Fault | Noticed |
|---|---|
| visits whole for 25 days | yes, in 7 kinds of answer |
| `own_price` empty | yes, 655 last prices |
| `seller_world` empty | yes, in 13 kinds |
| shops without a seller left out | yes, in 10 kinds |
| places kept for 30 days | **no.** The made-up year has no evening that is played. Criterion 3 is for this |

**Not compared:** sales found between two visits, since the made-up year's sales were made up; the answer books with the new form, which is step 2 of the plan. In the first version's trial they were played with old visits taken out of today's form: all 114 values, 703 judgements of scrolled pieces and 4,030 last own prices were the same.

## The sums

`trial/hand.py` has the days reckoned by hand and 3,000 stores made by chance, with visits with and without a world, and shops seen without their seller. None had a sum above the most that one visit showed; 65 had a lower one.

- **Before:** with a look at only the next 7 days, 2, 1 and 2 rows, five days apart, came to 3.
- **Found on the way, and by a review:** one shop seen with its seller on one day and without on another counted twice, also where the seller had two titles on a day, and where a sale was noticed first. So every title of the seller's day counts where one of the two has no seller.
- **Time:** the longer look costs nothing that shows, since it goes by the seller's own visits.

## Time of a day's work

| | Days | Middle | 95 of 100 | Longest |
|---|---|---|---|---|
| Played day by day, one year (Python) | 325 | 13.3 ms | 15.2 | 17.6 |
| Over five years (Python) | 1,789 | 14.3 | 17.8 | 24.5 |
| During the change of an old store, 122 MB (Python) | 325 | 21.9 | 26.7 | 30.0 |
| The same in Chromium, by the kit | 325 | 26.2 | 33.1 | 37.3 |

Overwriting what is deleted made no difference: 12.5 ms in the middle with and without it, before the last change of the statements. Each was run once or twice.

## Size

As the file lies, played day by day. Further years are the same year again with new numbers and dates.

| Years | 40 days whole | 365 days whole |
|---|---|---|
| 1 | 18.6 MB | 75.0 |
| 2 | 28.8 | |
| 3 | 38.8 | |
| 4 | 49.1 | |
| 5 | 59.1 | |

Made anew, the first has 16.5 MB and the fifth 51.5. Of the 16.5: `day_offer` 4.6, `place` 2.4, `slot` 2.1, `day_piece` 2.1, `offer` 1.6, `day_sale` 1.2. Ordering the sums by day and not by item changed nothing (18.7).

After the change of an old store of 122 MB the file has 37 MB, of which 17 are free and are used again.

## Names in the file

Of the made-up year 1,913 sellers and 9,707 titles had only visits that were summed up. Looked for in the file's bytes:

- **Without more:** at least five names of each kind were found.
- **With `pragma secure_delete`:** six sellers were left, no title. SQLite moves rows between pages and leaves copies.
- **With that, and the table of sellers written anew each day:** none.

## Memory and time in the browser

LeafPeek's whole reader at commit e23be3202, with a plugin of its own that has the change-over of `trial/change-over.mjs` in it, one picture a second. Counted by macOS's `footprint`, now and at most, in MB. The old store was laid into the browser's storage in an earlier visit.

| | Visits a turn | Page and reader, most | Plugin, most | Plugin at the end | Time |
|---|---|---|---|---|---|
| No records | | 88 | 29 | 26 | |
| Play, 18.6 MB: 100 shops opened and written | | 158 three times, 140 | 107, 106, 107, 103 | 94 | opens in 0.1 s |
| Change, 19.3 MB | 2,000 | 178, 192, 180 | 248, 277, 339 | 134, 145, 145 | 4.2, 4.5, 4.4 s |
| The same | 10,000 (all) | 172 | 276 | 115 | 4.7 |
| The same, 2,000 rows a statement, no pause | 10,000 (all) | 182, 174 | 435, 435 | 123, 108 | 3.7, 3.6 |
| Change, 121.9 MB | 2,000 | 638, 638 | 450, 451 | 117, 119 | 24.5, 24.5 |
| The same | 5,000 | 616 | 433 | 122 | 21.3 |
| The same, 2,000 rows a statement, no pause | 10,000 | 599 | 656 | 252 | 19.8 |

- **The reader grows with the pictures it reads,** also without any records: to 166 MB 20 seconds later, and to 188 with a year's. So the numbers of the table are those of the first seconds.
- The change went through the kit as it is: 19 turns for the large store, 5.2 seconds of it for opening.
- With all of the large store in one turn, and 2,000 rows a statement, there was no answer within a minute.
- Node's SQLite made the same rows by `change-over.mjs` as Python by `change.py`.
- **The kit's SQLite gives a plugin no `json_each`.** So rows go in as values.

Not tried: Windows, other browsers, real records.
