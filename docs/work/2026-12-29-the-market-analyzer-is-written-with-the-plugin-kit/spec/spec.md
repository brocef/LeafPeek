# Spec: how the Market Analyzer keeps its records

1 January 2027, shortened and corrected that day after a review. **Only the part about the records:** their new form, and how old ones are summed up. The move to TypeScript is the second part, [the-move.md](the-move.md).

"The made-up year" is the trial's store: 100 shops a day, 36,683 visits, 412,632 offers, 121.9 MB. All numbers were measured on it, on the Mac; how, stands in `resources/2027-01-01-what-was-tried.md`.

## In short

- **Shop visits are kept whole for 40 days.** Older ones become sums for each item and day, without their sellers. The player can keep more days, up to 365.
- **Market values stay as they are:** of 23,407 compared, none differed.
- **A year takes 19 MB in place of 122,** five years 59.
- **An old store is changed at the first start,** within seconds.

## Capability changes

- **`plugins/market-analyzer`:** "Newest listings" goes back as far as visits are whole. A new setting says how far. The player can delete the market records alone.
- **`official-web-app/kept-between-visits`:** when the market records are full, deleting them alone makes room.
- **`official-web-app/privacy-notice`:** sellers' names and shops' titles go after the days that the setting says.
- **New word `market-day-sum`:** what is left of a day's shop visits.

## Problem

The store only grows. From 180 MB on nothing new is recorded, and the only way out is to delete settings and sessions too. Each offer stands there three times. And other players' names stay for good, though who sold what three weeks ago is of no value (the owner, 1 January 2027).

## Goals

1. Market values are the same with the old and the new store, but for the exceptions of section 1.
2. At 100 shops a day the file has at most 20 MB after a year and 65 after five.
3. Names of sellers and titles of shops go when their visits are summed up.
4. An end at any moment loses nothing that was written, and counts nothing twice.
5. An old store is changed without the player doing anything.

## Non-goals

Showing the sums; sharing records; a way back to an older LeafPeek. `leafpeek price`, a command for developers, reads `scans.sqlite3` with today's Rust code until that code goes; what then becomes of it stands in the second part, section 7.

## Design

### 1. What a player sees

"Whole" means the visits that are not summed up. Every question to the store was looked up (`resources/2027-01-01-every-question-to-the-store.md`).

| Where | Looks back today | Afterwards |
|---|---|---|
| Market values, prices of equipment, costs to make, an item in full on the page | 30 days at most | the same |
| The list of items with "Last seen"; your last price; the counts of visits and listings; the worlds; a shop of yours that is being stocked | no limit | the same: kept in tables of their own |
| **"Newest listings"** | no limit | **back to the oldest whole visit,** and only so many pages |
| **What sold since a shop's last visit** | no limit | **against a whole visit only** |

**These are all exceptions to "the same":**

1. "Newest listings", as above.
2. **A shop seen again after more than 40 days** counts as new: no sales are found, and a stack of throwing stars shows no old price. The old price that a whole visit has stays, also when the visit before it is summed up: it is worked out once, as the visit is written or comes over from an old store, and stands in `offer.was` (2027-01-02).
3. **A sold piece that stands in a shop for more than 10 days** can be dated too late, when no visit in between showed it. The prices of equipment then count it for longer than 30 days.
4. **A seller who comes back after more than 40 days,** in a visit without a world, counts in both worlds.
5. **Your last price from a visit without a world** keeps the world that was known when it was summed up.
6. **Your own shop, open for more than 40 days,** counts as one whose opening nobody saw.
7. **Equipment that asks for no second hover:** a check from more than 40 days ago counts only if a later visit took it over, as visits usually do.
8. **A clock that is ahead on three evenings or more** (2027-01-02) lets real visits be summed up too early, since the age then counts from its dates: a year ahead, all that was whole before. Their prices are then gone from the market values, which fill again with new visits. One or two such evenings sum up nothing early (section 5).
9. **Sold equipment after an evening with a wrong clock** (2027-01-02). Today the date of a sale is put right by the seller's visits before and after it. Once those before are summed up, nothing shows that it was wrong.
   - **A clock that was ahead:** such a piece counts as sold until its false date is 30 days ago, so for a year after a clock that was a year ahead. Played with one such evening, nothing differed after 30 days. After 42 days 2 of 109 prices of sold equipment did (578,799 in place of 578,749), and there were 4 more answers about single pieces. While its date is still to come, such a piece now counts in no price, and it is given no other date (decided 2027-01-02, step 6b of the plan). From its false date on it counts for 30 days. It stays in your records all the time.
   - **A clock that was behind:** a sale can keep its date where today's LeafPeek moves it weeks back. In the made-up store these were 16 answers about four pieces, and in each the new date was the true one.
   - **One more hover:** a shop that was last seen on an evening with a clock that was behind seems to have been away for weeks, also your own. So LeafPeek asks you to point at its equipment once more, though you have done so before.

**Known, and left as it is** (2027-01-02). The first three touch the sums of a day alone, which nothing shows yet:

- **After a clock that was ahead for long,** the dates that it summed up itself keep its sums, and the real visits of those dates get none. Those of the weeks before get none either, since they wait for the clock's later dates (section 5) and then lie before days that are done. In a played case, a year ahead for 60 days, 41 days had no sum. Without the waiting it would be 17, but then visits that are still needed could go.
- **After a clock that was behind,** its visits get no sum: they wait, and then lie before days that are done.
- **Some more days get none if LeafPeek is not started** while the calendar passes those dates, since they are then summed up only after the false ones stand in the way.
- **While days wait, more visits are whole** than the setting says: up to 169 in place of 86 in the played case, with one visit a day.
- **A day that waits keeps all its visits,** while later ones of the same shops can be gone. A shop that is seen again more than 40 days after its last visit is then held against such an older one, and not taken as new. So sales that were noticed already can count again. It needs a wrong clock, and a shop that stands that long. The same holds for a visit that a clock ahead has dated, since that stays whole until its date is old. Step 6 of the plan is to leave such older visits out, if it can show that only summing up leaves gaps in the visits' numbers. If it cannot, this becomes part of exception 9.
- **"No recent visit goes" does not hold in three cases,** and no rule is added for them (decided 2027-01-02). A visit is then summed up while it is young, and its prices go with it. Nothing in the records shows that its date is wrong:
  - **After a break of more than some ten days,** a first evening with a clock that is behind. In the played cases it went 3 days later (70 days away) and 13 days later (30 days away).
  - **On a new player's first evening** with such a clock, 3 days later.
  - **On two evenings whose clocks were behind by very different numbers of days,** in 36 of 576 played cases.

### 2. The tables

`resources/market-records.sql` is the form itself, and everything here was tried with exactly that file.

| Table | What it holds |
|---|---|
| `item` | each name, number and category once; first and last sight; from which price on an offer is for the shop's spot |
| `world` | every world ever seen, with the last visit that had it |
| `seller`, `seller_world` | each seller once, and the worlds in which the name was seen |
| `visit`, `offer`, `sale`, `counted` | visits, their rows, noticed sales, and what an own shop sold since it opened |
| `looked`, `stats`, `totals` | what was read of equipment |
| `slot`, `place` | the places in a shop's list. They go with their visit |
| `unnamed`, `unnamed_offer` | shops whose seller did not read |
| `stocked` | your shops that are being stocked, however long ago |
| `own_price` | for each item and world your newest real price, and your newest for the spot |
| `day_offer`, `day_sale`, `day_piece` | the sums |
| `day_done`, `total`, `came` | days that are summed up, how much that was, and how far an old store has come over |

- **Offers are ordered by item,** since a shop that opens asks for everything about some 20 items.
- **A visit without a world** counts for the only world in which its seller was seen, and for none where there were two. Nothing is written into the visit, so a second world counts at once, as today.
- **What outlives the visits** is written when a day is summed up. Until then the visits say it, and an answer takes both.

### 3. The sums

One row for each item, world and day (UTC).

| Table | One price for each shop | Kept of these |
|---|---|---|
| `day_offer` | its lowest offer | how many shops, rows and pieces; the lowest, lower quarter, middle and upper quarter |
| `day_sale` | the middle of the prices at which it sold | how many shops, and sold rows at least; the pieces of noticed sales; the lowest, middle and highest |
| `day_piece` | its lowest, for pieces with the same stats and enhancements left, for sale and sold apart | how many shops and rows; the lowest, middle and highest |

- **The rules of today's values hold** for spots, throwing stars and worlds. A shop without a seller counts by its title, unless a seller had the item under that title in the same world on that day. A world that is not known fits every one (2027-01-02). So two looks at one title on one day, of which one did not read the world, are one shop, and the one with a world counts: of what is for sale by the item, of what sold by item, price and bundle. What only the other one shows still counts, without a world. Where the title stood in two worlds on that day, it gives way too: today it is no third shop beside them either. The player's own shop takes none away, as today (`rust/market/src/prices.rs`, `Recorded`): others' shops can have its title, and a shop without a seller is never the own one, since its rows count only from pictures with "BUY ITEM", which the own shop never shows.
- **`day_piece` stays though nothing shows it:** `day_offer` has clean and scrolled gloves in one price, and that mix would say nothing later.
- **Market values are never made from sums,** since a sum no longer knows its shops, and a shop of five days would count five times.

**A sold row counts on the last day that saw it.** Of each shop, item and price, a day gets the most sold rows that one visit showed, less the most that any later whole visit of that shop shows.

| Sold rows seen | Counted |
|---|---|
| 2 on day 10, 1 on day 11 | 1 and 1 |
| 1 on day 10, 2 on day 11 | 0 and 2 |
| 2 on day 10, 1 on day 15, 2 on day 20 | 0, 0 and 2 |

- **So for a shop and price the sum is never higher than the most that stood there at once,** and sometimes lower. This holds within the days kept whole. A row that still stands there after that counts once more, and only the seller's name could prevent it.
- **"That shop"** is the same seller in the same world, or the same title in the same world where one of the two visits has no seller.
- **A noticed sale** counts only as far as no sold row of that shop and price shows it, on that day or later.

### 4. The same prices

On six days of the made-up year today's Rust code worked out every price twice, from the old store and from the new one, for all 1,050 items.

| | Compared | Differ with 40 days whole | with 30 | with 14 |
|---|---|---|---|---|
| Other items, looking back 7 or 14 days | 6,867 | 0 | 0 | 0 |
| The same, 30 days | 8,445 | 0 | 0 | 8,096 |
| Equipment by its stats, listed | 1,921 | 0 | 0 | 1,772 |
| Equipment by its stats, sold | 643 | 0 | 26, by at most 13 % | 594 |
| Clean price, for the cost to make | 5,531 | 0 | 0 | 4,507 |

- **Everything else that section 1 calls the same** did not differ either. Nor did a second store with what the made-up year lacks: spots, own shops in two worlds, sellers seen in both.
- **Why 30 days are not enough for prices of 30 days:** a piece counts as sold on the day on which its shop first showed it so. When that visit is gone, an old sale passes for a new one. 40 days are no proof against that either (exception 3).

### 5. When it is summed up

- **At each start, and when a new day begins.** A day is due when all of it is older than the setting says.
- **One day at a time, the oldest first,** by the statements of `resources/one-day.sql` in one `whole`. That takes some 15 ms.
- **Only while no shop is open.** When one opens, at most the day in hand is finished.
- **A day that fails or waits stops all days after it,** or a sold row could count twice. It waits when one of its visits was written in this run. The next start tries again, the log says so, and recording goes on.
- **One kind of day waits alone** (2027-01-02): one with a visit that was written after another whose date is within the days kept whole. A clock that was behind dated it, and a price can need it still. It holds up no later day. It goes when every visit written before it that is dated within those days is old too, and so **a visit can stay longer than it has to, but after one evening with a clock that was behind none goes too early**, as long as there are visits from the days before it (section 1, "Known"). By then later days are done, so it gets no sum (below). Visits and looks without a seller go by their own numbers.
- **An end in the middle** takes the day back whole, in the browser's storage too.
- **A wrong clock must not sum up everything.** So age counts from the earlier of now and the third-newest date that has visits. With fewer than three dates nothing is summed up.
- **A visit dated into a day already summed up** goes at a later start, by the same statements without the three that make sums (parts 4 and 5 of the file).
- **The same goes for a visit dated before such a day** (decided 2027-01-02). Else sold rows that the later day has counted would count twice. A later day stands in the way only if it lies more than 40 days before today by the clock, with 40 fixed as the setting's minimum: a day that is done under a right clock always does, and one that a clock ahead of its time has done does not.

**A full store** (2027-01-02). The day's places go first, in the same `whole`, and the sums take the room that they leave. A day without places, as older versions wrote them, can lack that room all the same. Then it is taken back, the store stays as it was, and the days after it wait. Nothing is lost, and section 8 says what the player reads.

**A bundle of 0,** which a damaged store can have, has no price for one and counts in no sum. Throwing stars are the exception, as in today's prices (`each` in `rust/market/src/store/reading.rs`): their price is that of the stack, whatever its bundle says, so such a row counts, with no pieces. The player's own last price keeps every such row, as today.

**No name may stay in the file.** SQLite leaves deleted names in its pages. Two things together left none of 1,913 names and 9,707 titles: the day's work writes the table of sellers anew, and the kit has SQLite overwrite what it deletes (`pragma secure_delete`). That is one line in `rust/kit-store`, since a plugin may not set it. It cost no time that could be measured.

### 6. The setting

```yaml
keep_visits_days: {type: integer, default: 40, minimum: 40, maximum: 365}
```

"Days for which each shop visit is kept whole, with its seller. Older ones are summed up by item and day, without their sellers, and that cannot be undone. Market values need 40 days. More days take more room and memory."

More days hold from then on. Fewer take effect at the next start, so a slip while typing costs nothing. With 365 a year has 75 MB.

### 7. An old store is changed once

The old file is `scans.sqlite3`, the new one `market.sqlite3`. The first records are of December 2026, so a store has some 8 MB today (reckoned).

1. **At the first start all visits come over,** in the order of their numbers, a hundred in one transaction, which notes the last number. After an end it goes on from there.
2. **Visits that are summed up next come without their places,** whatever the setting says by then. Else the new file would have 75 MB beside 122, and not 37. Those of a day that waits for a clock that was behind (section 5) bring them, since the shop's next visit is held against them (2027-01-02).
3. **The panel says** "Changing your records: 1,200 of 2,400 shop visits". No market values are shown meanwhile. Shops opened then wait in memory and are written afterwards; the panel says how many wait, since they are lost if the page is closed.
4. **Then old visits are summed up** as in section 5.
5. **At the first start 14 days after the change the old file goes** (why so late: second part, section 8), once the new one has opened well and is known to have as many visits, offers and sales as the old one. They are counted right after the last hundred, before anything is summed up or a waiting shop is written, and `came.done` notes that they agree. Otherwise the old file stays, and the log says so. Until then it stays untouched, and nobody looks into it again.

**The player reads** the setting's text, and in the release note: "The Market Analyzer now keeps each shop visit for 40 days; older ones are summed up by item and day, without their sellers, which cannot be undone, and market values stay as they are."

**The kit still opens one database at a time.** The plugin reads 2,000 visits, closes the old file, opens the new one and writes them. Today's stores need two such turns. Reading a second database would change the kit and save only the openings: 0.2 of 4.5 seconds with 19 MB, 5 of 24 with 122.

**No room:** the hundred in hand is taken back, the old file is untouched, the page says so, and the next start tries again. Both files fit up to an old store of some 135 MB, more than a year of records.

### 8. Full records, and deleting them

With 40 days, 180 MB last for over ten years. When they are full all the same, nothing new is recorded and the player reads it, as today. The sentence in `held-back.ts` then names a button on the plugin's page, **"Delete market records"**. It asks once more and deletes both files. Settings and sessions stay.

### 9. Memory

The file lies in memory, as the owner decided on 1 January 2027; the browser's private files wait until a plugin needs them. Most at any time in LeafPeek's whole reader, in MB:

| | Page and reader | Plugin | Together |
|---|---|---|---|
| No records | 88 | 29 | 117 |
| Play with a year's records, 19 MB | 158 | 107 | 265 |
| Change of an old store of 19 MB | 192 | 339 | 519 |
| The same with 122 MB, which nobody has yet | 638 | 451 | 1,089 |

Small pieces keep this down: 2,000 visits a turn, 250 rows in one statement, a pause after each hundred visits.

### 10. Privacy

Channel and map go with the names. An old store keeps its names until its file goes, and who played on fewer than three days keeps them longer. `docs/privacy.md`, the site's policy (`official-web-app/app/privacy/shared.tsx`) and the legal drafts change together with the code.

## Acceptance criteria

1. **Same values.** From the two stores of section 4 and the store's answer books, all that section 1 calls "the same" is equal. Each difference is counted under one of its exceptions.
2. **Criterion 1 notices** visits kept 25 days, and the sellers' worlds, `own_price` or shops without a seller left out.
3. **An evening is played** with a shop seen again after 35 days, whose places tell what sold. The sales are those of the Rust version. With places kept for 30 days it fails.
4. **Stocked.** A shop of yours is stocked, LeafPeek starts again 50 days later, and the next visit counts as its opening: no sales are found.
5. **Sums,** reckoned by hand: the table of section 3; a row seen twice on one day counts once, and so does a noticed sale whose sold row stands for two days; a price for the spot counts for nothing; a stack of stars has one price; two shops that ask the same are two; a shop without a seller counts by its title, and once together with the same shop under its seller.
6. **Never too high.** In 3,000 stores made by chance, within 40 days, no shop's sold rows at a price sum up to more than one visit showed. With a look at only the next 7 days, the last row of the table in section 3 comes to 3, and the test fails.
7. **All or nothing.** The program is ended after each statement of a day's work, and before and after each save. After the next start the store equals that of a run without an end.
8. **In order.** Where day 10 fails, or waits for a visit of this run, day 11 is not summed up. Where it waits for a clock that was behind, day 11 is (2027-01-02).
9. **Never with an open shop:** when one opens, at most the day in hand is finished.
10. **Clock.** A year ahead on two dates, nothing is summed up that was not due. A visit dated into a day already summed up changes no sum and is in `total` once. Nor does one dated before such a day: 2 sold rows that come a second time stay 2. After 60 days behind on one evening no visit goes within 30 days, the other days are summed up on time, and ten shops that sold a glove that evening still make its price.
11. **No names.** A seller's name and a shop's title that only visits now summed up had are in no byte of the file.
12. **Setting.** 39 and 366 are refused. With 90, visits of 89 days are whole. Set lower, nothing goes before the next start.
13. **Worlds.** A visit without a world counts in its seller's only one, and in neither after a second was seen, also when the first visits were summed up. The page names worlds, and the last world is known, also when no whole visit has one.
14. **Old store.** The folder of 0.4.0 in `tests/from_0_4_0` and the made-up year give the same values before and after. Ended within and after any hundred, it ends the same. A shop opened meanwhile is recorded once when the page stays open, and once or not at all when it is closed. The old file does not change, goes at the first start after 14 days and not before, and stays when one visit, offer or sale did not come over, also when new visits make up the number.
15. **Full.** With room for a part of the change, the old file is untouched, settings are still saved, and the next start with more room completes it. The button deletes the market records and nothing else.
16. **Size, as the file lies,** played day by day: at most 20 MB after the made-up year, and 65 after five.
17. **Time,** in Chrome on the Windows PC: a day is summed up within 100 ms at 95 of 100, and the made-up year comes over within a minute.
18. **Memory,** measured as in section 9, from the plugin's start until 100 shops are written or the change is over, both processes together at their most: 300 MB in play with a year's records, 600 for the change of an old store of 20 MB, and 1,200 for one of 120.

## Plan in steps

Each can be merged by itself. Until step 5 no player has any of it.

1. **The tables and a day's sums,** with Node alone. Criteria 5, 6, 13 and 16.
2. **The comparison** by today's Rust code, through views with the old names. Criteria 1 and 2. It is the yardstick for all later steps.
3. **When, and the setting,** with the kit's one line. Criteria 3, 4 and 7 to 12.
4. **The change of an old store.** Criterion 14, and 15 without the button.
5. **In the browser,** with texts, button and capability records. Criteria 15, 17 and 18. It goes to players together with the TypeScript version; the Rust version keeps its own form until it goes.

## Risks

- **It cannot be undone.** Hence the least of 40 days, and the old file for 14 days.
- **Made-up records are not real ones.** Before players get it, the comparison runs once over the owner's own store, on their computer.
- **A rule for prices may one day want to look back further.** Only the sums are there then, by the rules of their day.

## For the owner

Assumed until the owner says something else:

1. **40 days, where the owner spoke of three weeks.** With 14, 1,662 of 2,564 prices of equipment would be gone.
2. **The sums are kept though nothing shows them yet,** 10 MB a year. They cannot be made later.
3. **A button deletes the market records alone.**
