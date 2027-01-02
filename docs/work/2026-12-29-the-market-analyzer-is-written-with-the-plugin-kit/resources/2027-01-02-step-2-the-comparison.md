# Step 2: no price changes when old visits are summed up

Made by `node tools/market-year.mjs <folder>` with the two stores of `rust/market/src/proof/year.rs`, on days 60, 120, 180, 240, 300 and 364 at 14:11 UTC. Before each question all that was older than 40 whole days was summed up. Today's code in Rust answered from the old store and from the new one.

| | Year: compared | differ | Second store: compared | differ |
|---|---|---|---|---|
| 1 beside a row, 14 days, listed | 2,973 | 0 | 2,875 | 0 |
| 1 beside a row, 14 days, sold | 935 | 0 | 817 | 0 |
| 1 beside a row, 30 days, listed | 5,192 | 0 | 5,226 | 0 |
| 1 beside a row, 30 days, sold | 2,378 | 0 | 2,240 | 0 |
| 1 beside a row, 7 days, listed | 1,549 | 0 | 1,530 | 0 |
| 1 beside a row, 7 days, sold | 314 | 0 | 296 | 0 |
| 10 own shops: sold since the opening | 120 | 0 | 109 | 0 |
| 10b own shops: being stocked | 0 | 0 | 6 | 0 |
| 11 how many visits and rows | 12 | 0 | 12 | 0 |
| 12 the visit before | 18,324 | 0 | 20,563 | 0 |
| 13 the visits before, for a second hover | 7,281 | 0 | 8,015 | 0 |
| 14 whether a seller had an item | 21,618 | 0 | 22,985 | 0 |
| 2 equipment by its stats, listed | 1,491 | 0 | 1,292 | 0 |
| 2 equipment by its stats, sold | 551 | 0 | 444 | 0 |
| 2b equipment, the few prices there are | 22,485 | 0 | 20,881 | 0 |
| 3 page: an item in full, 7 days | 9,900 | 0 | 9,900 | 0 |
| 3b page: a piece in full, 30 days | 23,371 | 0 | 21,638 | 0 |
| 4 clean price for the cost to make, 30 days | 3,788 | 0 | 3,839 | 0 |
| 4 clean price for the cost to make, 7 days | 834 | 0 | 841 | 0 |
| 5 your last price | 18,900 | 0 | 18,900 | 0 |
| 5b whether your shop had it | 18,900 | 0 | 18,900 | 0 |
| 6 page: the list of items | 6,300 | 0 | 6,300 | 0 |
| 7 page: number and category | 9,900 | 0 | 9,900 | 0 |
| 8 worlds | 18 | 0 | 18 | 0 |
| 9 the newest listings | 253,194 | 0 | 232,961 | 0 |
| **All prices** (1, 2 and 4) | 20,005 | 0 | 19,400 | 0 |
| Exception 2: a shop's next visit, more than 40 days after the last one |  | 11,043 |  | 12,133 |
| Exception 2: the same, held against an older visit that a waiting day has kept |  | 0 |  | 397 |
| Exception 3: equipment that stood sold for more than 40 days |  | 0 |  | 24 |
| Exception 9: sold equipment, or a shop seen again, after an evening with a wrong clock |  | 0 |  | 38 |

**39,405 prices were compared, and none differs but for the named cases below.** Nor does any other answer. All twelve days took 101 seconds on the Mac, five side by side.

**Why there are fewer prices than in the first version of this page** (46,921). The stores changed, and the comparison asks for no less: on the old stores it gives 23,407 and 23,514 prices again, as before, and none differs.

| | Year before | Year now | Second before | Second now |
|---|---|---|---|---|
| Visits | 36,683 | 36,683 | 36,683 | 36,683 |
| Different shops | 10,937 | 9,283 | 10,940 | 9,550 |
| Different offers of a shop | 131,597 | 112,061 | 134,820 | 117,821 |
| Prices compared | 23,407 | 20,005 | 23,514 | 19,400 |

Some shops stand for weeks now, and the same number of visits goes to them again and again. A price needs three shops, so fewer items have one. In the second store the planted shops also took the place of some 10 to 20 visits on certain days.

- **The made-up year** has 36,683 visits, 386,628 offers, 42,646 sales and 121,971 checks. Some 100 of its shops are seen over more than 10 days, up to 60, and the player passes half of these by nearly each time.
- **The second store** has what the year lacks: prices for the shop's spot, own shops in two worlds, sellers seen in both, old prices, checks that ended, and places that are uncertain or did not read. Also, every 30 days:
  - **an evening on which the clock was 60 days behind,** and ten shops that sold one glove on it. Without the rule that such a day waits, the price "sold in 10 shops" is gone;
  - **ten shops that sold the same shoes three days before that evening,** and were seen 61 days before it too;
  - **ten capes that stood sold for four weeks,** while the visits between did not show them.
- **Visits, offers, rows and sales** are as many in both: the old store's count against what is kept and what stands in `total` together.
- **What is stored of the own shops beside their visits** is the same too: what each has sold since it opened (`counted`), and which are being stocked. In these stores no own shop has sold anything since its opening, so `counted.sold` is empty everywhere. `market-new-form.test.ts` has one with a sale.

## What differs as the spec says

The old store alone decides which answers these can be (`Excepted` in `rust/market/src/proof/same.rs`). Every other difference fails.

| Exception | Shows here |
|---|---|
| 1. "Newest listings" | asked no further back than visits are whole |
| 2. A shop seen again after more than 40 days | 23,573 shops whose last visit is summed up. For 23,176 "the visit before" is nothing, as the spec says. For 397 it is an older one, see below |
| 3. A sold piece dated too late | 24 answers about the capes |
| 6. An own shop open for more than 40 days | openings are compared as far back as visits are whole |
| 7. Equipment that asks for no second hover | earlier visits are compared as far back as visits are whole |
| 9. Sold equipment after an evening with a wrong clock | 38 answers, all in the second store, see below |

Exceptions 4, 5 and 8 do not show in these stores.

**397 shops are held against an older visit,** all in the second store. A day that waits for a clock that was behind has kept it, while a newer visit of the shop is summed up. So sales can count again (the spec's section 1, "Known"). Step 6 of the plan brings this number to 0.

**What the excused answers say is held too,** by a checksum over each one in both stores. `node tools/market-year.mjs` fails when one of them changes:

| | Answers | Checksum |
|---|---|---|
| Exception 2, nothing | 23,176 | `395cd05e9b8cea36` |
| Exception 2, an older visit | 397 | `e462d2921603be95` |
| Exception 3 | 24 | `05ce57cb3c13c305` |
| Exception 9 | 38 | `4bc7ec9c1396d43e` |

**The old price of throwing stars** is the same in every row of "the newest listings": the new store keeps what Rust worked out while the visit before was there.

**18 more days** did not differ otherwise either: fourteen of the second store between 52 and 355, and days 93, 105, 215 and 270 of the year. An earlier run of such days found two mistakes in the made-up store: looks that had ended were carried on by later visits, which Rust never writes, and looks from before an evening with a wrong clock had been given its time.

## Sold equipment, and a clock that was wrong

Rust corrects the date of a sold piece when the seller's visits before and after it both go by another clock (`Dates::right`, `rust/market/src/dates.rs`). Once the visits before are summed up, nothing shows that any more. That is exception 9.

- **Counted apart is only the group whose sale has another date:** the item, its stats and enhancements left, and the world. Of a shop seen again it is the shop. Another group of the same item is not excused.
- **A clock that was behind:** 38 answers. 22 are about the planted shoes on five of the asked days, and 16 about four pieces that came about by chance: each piece is asked for one world and for all, in two kinds of answer. The new answer is right in every one. The sale was seen on the date that it gives, and the visits of all shops written just before and after it have the same date:

| Piece, asked on | Sold, truly on | Rust from the old store | From the new store | Right |
|---|---|---|---|---|
| Mountain Crossbow, day 180 | day 168.5, 1,230,799 | no price | sold at 1,230,799 | the new one |
| Skull Shield, day 300 | day 291.3, 1,859,499 | only another shop's sale at 2,037,399 | both sales | the new one |
| Blue Crusader Chainmail, day 300 | day 290.8, 338,199 | no price | sold at 338,199 | the new one |
| Brown Training Shirt, day 364 | day 351.8, 1,030,099 | no price | sold at 1,030,099 | the new one |

  In each case the seller's shop was seen again on an evening that was behind, and had been seen around that false date before. So Rust takes the visits between for the wrong ones, and dates the sale weeks back.

- **A clock that was ahead** is the worse case. With one evening of the year dated a year later, nothing differed 30 days afterwards. At 42 days 2 of 109 prices of sold equipment did (578,799 in 5 shops in place of 578,749 in 4), and there were 4 more answers about single pieces. Such a piece counts until its false date is 30 days ago. The stores have no such evening, since they are cut by their dates.
- **A shop last seen on an evening that was behind** seems to have been away for weeks. Rust sees by older visits that it was not. Without them its equipment asks for one more hover (day 235 of the second store, the player's own shop).

**`npm test` holds the exact numbers:** 355 answers by exception 2 in the small year; 364 and 12 by exception 2, 8 by exception 3 and 4 by a wrong clock in the second store, each with its checksum. A price of the gloves that is wrong on the same evening is noticed, and does not change these numbers. Nor does a price nine times as high in a group that is excused already, of the capes or of the shoes, but its checksum shows it.

## What step 6 has to show

These questions were asked only of the code in Rust, over the rows that are kept: the visit before, the earlier ones of a shop, whether a seller had an item, and how many visits and listings there are. That the plugin in TypeScript asks them rightly is step 6's, and so is the old price of throwing stars as a visit is written.

**The checksums** are the same on every computer, as long as the game's tables have the same items:

| | Year | Second store |
|---|---|---|
| 365 days of 100 shops | `58eebd8b7928b2b1` | `d1f94763a437cd91` |
| 90 days of 20 shops, for `npm test` | `5ecc572cc21d9797` | `b08ce43336185579` |

## What "older than 40 days" means here

The comparison counts from the moment asked, so as few visits as possible stay whole. A player keeps some more: `due` counts from the third-newest date with visits, which is about 42 days for one who plays daily.

## Planted faults

Each with the second store on day 240, of some 71,200 answers:

| Fault | Differ |
|---|---|
| visits are whole for 25 days alone | 2,926 |
| visits are whole for 30 days alone | none but the named cases |
| `seller_world` is emptied | 452 |
| `own_price` is emptied | 1,262 |
| shops without a seller are left out | 461 |
| `place` is emptied | 1,388 |
| the old prices in `offer.was` are left out | 2,617 |

A look at only the next 7 days, in place of all later ones, is noticed by tests in `plugins/test/market-days.test.ts`. `npm test` plants twenty faults in the small store each time, among them one where no day waits for a clock that was behind.

## The size

`node tools/market-year.mjs <folder> --sizes` plays the year day by day with `due`, as a player lives it, and then four more like it.

| After | The file | Limit (criterion 16) |
|---|---|---|
| 1 year | 17.7 MB | 20 MB |
| 2 years | 27.1 MB | |
| 3 years | 36.4 MB | |
| 4 years | 45.8 MB | |
| 5 years | 55.0 MB | 65 MB |

Before shops stood for weeks it was 19.0 and 59.5 MB. A day's work took 16 ms in the middle, 19 ms for 95 of 100 days, and 24 ms at the longest, in Node on the Mac.

**Each visit is written once here.** In play a shop that stays open is written many times, which can leave free room in the file. Step 6 measures that.

## A full store

With room for no more bytes than the file has, a day is summed up, since the places go first. A day without any places, as older versions wrote them, can lack the room: then the day is taken back and the store stays as it was (`market-days.test.ts`, "a store that is full").
