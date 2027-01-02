# Step 2: no price changes when old visits are summed up

Made by `node tools/market-year.mjs <folder>` with the two stores of `rust/market/src/proof/year.rs`, on days 60, 120, 180, 240, 300 and 364 at 14:11 UTC. Before each question all that was older than 40 whole days was summed up. Today's code in Rust answered from the old store and from the new one.

| | Year: compared | differ | Second store: compared | differ |
|---|---|---|---|---|
| 1 beside a row, 14 days, listed | 3,572 | 0 | 3,578 | 0 |
| 1 beside a row, 14 days, sold | 1,059 | 0 | 1,052 | 0 |
| 1 beside a row, 30 days, listed | 5,796 | 0 | 5,899 | 0 |
| 1 beside a row, 30 days, sold | 2,649 | 0 | 2,634 | 0 |
| 1 beside a row, 7 days, listed | 1,821 | 0 | 1,845 | 0 |
| 1 beside a row, 7 days, sold | 415 | 0 | 416 | 0 |
| 10 own shops: sold since the opening | 120 | 0 | 120 | 0 |
| 10b own shops: being stocked | 0 | 0 | 6 | 0 |
| 2 equipment by its stats, listed | 1,921 | 0 | 1,865 | 0 |
| 2 equipment by its stats, sold | 643 | 0 | 544 | 0 |
| 2b equipment, the few prices there are | 25,182 | 0 | 24,660 | 0 |
| 3 page: an item in full, 7 days | 9,900 | 0 | 9,900 | 0 |
| 3b page: a piece in full, 30 days | 31,388 | 0 | 31,279 | 0 |
| 4 clean price for the cost to make, 30 days | 4,383 | 0 | 4,484 | 0 |
| 4 clean price for the cost to make, 7 days | 1,148 | 0 | 1,197 | 0 |
| 5 your last price | 18,900 | 0 | 18,900 | 0 |
| 5b whether your shop had it | 18,900 | 0 | 18,900 | 0 |
| 6 page: the list of items | 6,300 | 0 | 6,300 | 0 |
| 7 page: number and category | 9,900 | 0 | 9,900 | 0 |
| 8 worlds | 18 | 0 | 18 | 0 |
| 9 the newest listings | 120,000 | 0 | 120,000 | 0 |
| **All prices** (1, 2 and 4) | 23,407 | 0 | 23,514 | 0 |

**46,921 prices were compared, and none differs.** Nor does any other answer. All twelve days took 70 seconds on the Mac, five side by side.

- **The made-up year** has 36,683 visits, 412,632 offers, 46,056 sales and 128,651 checks, as in the trial, and the same 23,407 prices.
- **The second store** has 23,514 prices, where the trial had 23,667. It also has what the trial's lacked: old prices, checks that ended, and places that are uncertain or did not read.
- **Visits, offers, rows and sales** are as many in both: the old store's count against what is kept and what stands in `total` together.
- **What is stored of the own shops beside their visits** is the same too: what each has sold since it opened (`counted`), and which are being stocked. In these stores no own shop has sold anything since its opening, so `counted.sold` is empty everywhere. `market-new-form.test.ts` has one with a sale.
- **18 more days** (16 of the second store between 41 and 345, and days 90 and 210 of the year) did not differ either.
- **"Newest listings"** is asked no further back than visits are whole. That is the first of the spec's seven exceptions. Openings of own shops are compared as far back too, by the sixth. None of the other five shows in these stores.

**The checksums** are the same on every computer, as long as the game's tables have the same items:

| | Year | Second store |
|---|---|---|
| 365 days of 100 shops | `73534a9b3b468c23` | `b2e7a72f22dee9fb` |
| 90 days of 20 shops, for `npm test` | `d167ba20a441b699` | `f676e8f676b59ec8` |

## What "older than 40 days" means here

The comparison counts from the moment asked, so as few visits as possible stay whole. A player keeps some more: `due` counts from the third-newest date with visits, which is about 42 days for one who plays daily.

## Planted faults

Each with the second store on day 240, of 43,506 answers:

| Fault | Differ |
|---|---|
| visits are whole for 25 days alone | 3,600 |
| visits are whole for 30 days alone | 38, all of equipment by its stats |
| `seller_world` is emptied | 218 |
| `own_price` is emptied | 1,334 |
| shops without a seller are left out | 494 |

A look at only the next 7 days, in place of all later ones, is noticed by five tests in `plugins/test/market-days.test.ts`. `npm test` plants thirteen faults in the small store each time, at least one of them in each of `counted`, `stocked` and the four numbers of `total`.

## The size

`node tools/market-year.mjs <folder> --sizes` plays the year day by day with `due`, as a player lives it, and then four more like it.

| After | The file | Limit (criterion 16) |
|---|---|---|
| 1 year | 19.0 MB | 20 MB |
| 2 years | 29.1 MB | |
| 3 years | 39.3 MB | |
| 4 years | 49.4 MB | |
| 5 years | 59.5 MB | 65 MB |

A day's work took 19 ms in the middle, 26 ms for 95 of 100 days, and 48 ms at the longest, in Node on the Mac.
