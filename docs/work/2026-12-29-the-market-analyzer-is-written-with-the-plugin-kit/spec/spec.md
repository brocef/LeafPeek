# Spec: how the Market Analyzer keeps its records

1 January 2027. **This is only the part about the records:** their new form, and how old ones are summed up. The move to TypeScript itself is not covered yet; it gets its own sections here later.

"The made-up year" is the trial's store: 100 shops a day, 36,683 visits, 412,632 offers, 121.9 MB. "Tried" means run on that store for this spec, on the Mac. "Reckoned" and "assumed" say so.

## In short

- **Shop visits are kept whole for 40 days.** Older ones become sums for each item and day. The player can set more days, up to ten years.
- **All prices stay as they are today:** of 11,581 market values and clean prices compared, none differed (section 4). What else changes is in section 1.
- **A year takes 17 MB in place of 122,** five years 49.
- **Sellers' names and shop titles go with the old visits.**
- **40 days and not 14, as first proposed:** the prices of equipment always look back 30 days. With 14 days kept whole, two thirds of them would be missing. Section 4 says where the other 10 days come from.

## Capability changes

`capabilities.yaml` has the list.

- **`plugins/market-analyzer`:** the page's newest listings go back as far as visits are whole, and not to the first one. A new setting says how far that is. Old visits are summed up. The player can delete the market records alone.
- **`official-web-app/kept-between-visits`:** full market records make room by themselves.
- **New word `market-day-sum`:** what is left of a day's shop visits.

## Problem

- **The store only grows.** Nothing is deleted by age. From 180 MB on nothing new is recorded, and the only way out is to delete everything, settings and sessions too (`web/library/src/read/held-back.ts`).
- **Each offer stands there three times:** in `listings`, in `slots`, and as text in `places`. Names and categories are written out in every row.
- **Who sold what three weeks ago is of no value** (the owner, 1 January 2027: "We only really care about that when it's relatively fresh"). Yet other players' names stay for good.

## Goals

1. Market values are the same with the old and the new store, but for the rare cases that section 4 names.
2. At 100 shops a day a year takes at most 20 MB, and five years at most 60.
3. Names of sellers and titles of shops go when their visits are summed up.
4. An end at any moment loses nothing and counts nothing twice.
5. An old store is changed without the player doing anything. Nothing is summed up for the first time before the player could read of it for 14 days.

## Non-goals

- The move of the plugin's code to TypeScript.
- Where the database lies. The owner decides that in the kit's item.
- Showing the sums. Nothing shows them at first (question 2).
- Sharing market records with others.
- A way back to an older LeafPeek with the new form.

## Design

### 1. What a player sees today, and what becomes of it

Looked up in `rust/market/src`. "Whole" means the visits that are not summed up.

| Where | Looks back | Afterwards |
|---|---|---|
| Percent, sold and listed value beside rows, on the card, in "Shop open now" and beside "To sell" (`prices.rs`, `values`) | `lookback_days`: 7, at most 30 | the same |
| The same for equipment by its stats, and its few prices (`prices.rs`, `look_back`) | always 30 days | the same |
| What a scrolled piece costs to make (`verdict.rs`), and `leafpeek price` | `lookback_days`; the command by `--days` | the same up to 30 days |
| Page: an item in full, its averages, counts and chart | 7 days; equipment 30 | the same |
| Page: the list of items, with "Last seen" | every item ever seen | the same: the last sight of each item is kept |
| Your last price (`own_last`) | **no limit** | the same: kept in a table of its own |
| "36,683 shop visits, 412,632 listings" (`counts`) | everything | the same: counted on, also for what was summed up |
| Checked equipment that asks for no second hover (`earlier`) | the same shop's visits, as long as no more than 7 days lie between two | the same: each visit takes over the checks of the one before, so a visit that is gone is rarely missed |
| The price before, beside a stack of throwing stars in "Newest listings" (`stack_was`) | the shop's last visit, however old | only against a whole visit |
| **Page: "Newest listings"** | back to the first | **back to the oldest whole visit** |
| Sales found between two visits of a shop (`previous`) | the shop's last visit, however old | **only against a whole visit.** A shop seen again after more than 40 days counts as new |
| The world of a visit that has none (`worlds_of`) | everything known of its seller | the same as long as the seller has a whole visit; see section 2 |

- **"Newest listings" is the one place where something visible goes.** That follows from the owner's decision.
- **A sale found after more than 40 days** should be rare (assumed): the same shop would have to stand there with the same rows. The made-up year cannot show it, since its sales were made up and not found.
- **The price charts show 7 days** and need no sums. So at first nothing that a player sees comes from the sums.

### 2. The tables

Tried as `resources/market-records.sql`, which has every column.

| Table | What it holds |
|---|---|
| `item` | each name, number and category once, with its last sight |
| `seller`, `visit` | each seller once, with every world in which the name was seen; a visit names the seller by number and has its own world |
| `offer` | the rows of a visit, ordered by item. It takes the place of `listings` |
| `sale`, `looked`, `stats` | noticed sales; what was read of equipment; each set of stats once |
| `slot`, `place` | the places in a shop's list. **At most 30 days, whatever the setting says** |
| `unnamed`, `unnamed_rows` | shops whose seller did not read, with their titles. They go by the same days |
| `own_price` | for each item and world, the rows of the newest visit of the player's own shop that had it |
| `day_offer`, `day_sale`, `day_piece` | the sums (section 3) |
| `day_done`, `total` | which days are summed up; how many visits and offers that were |

- **Why ordered by item:** a shop that opens asks for everything about some 20 items. Their rows then lie together. The trial of 1 January read 73 pieces of the file for a shop, and 9,200 with today's order.
- **`own_price` keeps two visits** where the newest one has the item only for the shop's spot: that one, and the newest with a real price. The page tells these cases apart today.
- **A visit without a world** counts today for the only world in which its seller was ever seen. So the seller's row names every world in which that name was seen, for as long as it has a whole visit. Nothing is written into the visit, so a second world seen later makes it uncertain again, as today. Without this, 11 of 495 listed values over 30 days were another price or new (tried on one day), since shops of the other world came in.
  - **What is lost:** a seller who comes back after more than 40 days, in a visit without a world, counts in both worlds.
- **The trial wrote the world into the visits** in place of this. For its data both come to the same.

### 3. The sums

One row for each item, world and day (UTC).

| Table | One price for each shop | Kept of these |
|---|---|---|
| `day_offer` | its lowest offer of that day | how many shops, rows and pieces; the lowest, lower quarter, middle and upper quarter |
| `day_sale` | the middle of the prices at which it sold | how many shops; how many sold rows at least; the pieces of noticed sales; the lowest, middle and highest |
| `day_piece` | its lowest, for pieces with the same stats and enhancements left, for sale and sold apart | how many shops and rows; the lowest, middle and highest |

- **The same rules as for today's values:** one price for each shop; spot prices count for nothing; a stack of throwing stars has one price; a shop whose seller did not read counts by its title, unless a seller had the item under that title on that day.
- **Equipment is kept by all its stats,** and not only by those that count for its price today. That list changed on 31 December, when attack began to count for gloves. Sums by today's list could never follow such a change. It costs 0.3 MB more a year (tried).
- **Equipment that nobody hovered** has no known stats. It is in `day_offer` and `day_sale` by its name alone, as a mix of clean and scrolled pieces. So are checked pieces, which stand in `day_piece` too. Whoever shows the sums must not take the mix for one price.
- **A sold row that stands in a shop for several days counts once.** Of each shop and price, a day gets the most sold rows that one visit showed, less the most that a visit in the 7 days after shows. So 2 rows and then 1 make 1 and 1; 1 row and then 2 make 0 and 2. In the made-up year 10,039 of 28,299 sold rows were seen on more than one day.
- **A sale noticed between two visits** counts on its day only as far as no sold row of that shop and price shows it, then or in the 7 days after. Else it would count with that row once more.
- **It is a lowest number, as "Seen sold" is today:** a shop set up anew within 7 days with the same thing at the same price counts as the old one. And a sold row does not say how many pieces went, so pieces are known of noticed sales alone.

**Why market values are not made from sums.** A value needs one price for each shop over all its days. A sum no longer says which shop a price came from, so a shop that stood there for five days would count five times. Three quarters of the made-up year's sums rest on a single shop. So everything that makes a value stays whole.

### 4. The same prices: what was compared

On six days of the made-up year, two months apart, every price was worked out twice by today's Rust code: from the whole old store as it was on that day, and from the new form, read under the old names. Both worlds, all 1,050 items. The open shop's own prices, which today are left out of its values, were not left out here. "Differ" means another price, a price more or less, or another number of shops or age.

| | Compared | Differ with 40 days whole | with 30 | with 14 |
|---|---|---|---|---|
| Values of other items, looking back 7 or 14 days | 3,328 | 0 | 0 | 0 |
| The same, looking back 30 days | 4,299 | 0 | 0 | 4,113; 2,023 of them have no value any more |
| Equipment by its stats, listed | 923 | 0 | 0 | 854; 607 have none |
| Equipment by its stats, sold | 301 | 0 | 17, by at most 13 % | 280; 208 have none |
| Clean price, for the cost to make | 2,730 | 0 | 0 | 2,070; 1,073 have none |
| Your last price | 12,600 | 0 | 0 | 0 |

The few prices of equipment, and each item in full on the page, were compared too: with 40 days all were the same. A second round with the places in the shop (`slot`, `place`) kept for 30 days alone gave the same.

**Why 30 whole days are not enough for prices of 30 days.** A piece counts as sold on the day on which its shop first showed it sold. When that visit is gone, a later one of the same shop passes for the first, and an old sale counts as new.

**40 is a choice that the comparison bears out, and no proof.** Two visits count as one shop while no more than 7 days lie between them, so a shop can go back without end. What can still differ:

- a sold row that stands in a visited shop for more than 10 days can be dated too late. The made-up year has none that matters;
- the seller who comes back without a world (section 2);
- a sale found against a visit older than 40 days (section 1).

**An item's number and category** differed in 8 of 6,600 cases, for names with several. LeafPeek shows those of the first record. The new table has to keep that order, which the trial did not.

**The answer books of the store and of played evenings** were played with visits above 30 days taken out of the old form.

- All 114 `values`, 703 judgements of scrolled pieces and 4,030 last own prices were the same.
- 48 of the store's answers differed: counts, the list of items and the newest listings, which then lacked what the tables of section 2 keep; the world written into visits; and sales dated too late, as above. Among these are tests with a wrong clock.
- In 5 of 272 evenings the first difference was in the stored rows themselves.
- 40 days were not tried with the books, and the new form itself neither. Step 2 of the plan does that.

### 5. When it is summed up

- **At each start, and when a new day begins** while LeafPeek runs.
- **One day at a time, the oldest first,** in one transaction: make the day's sums, bring `own_price`, `item` and `total` up to date, delete the visits, and note the day in `day_done`.
- **The places of a day's shops go once it is 30 days old,** in the same manner.
- **Only while no shop is open** and no visit waits to be written. When a shop opens, the day in hand is finished and the next one waits. A day that has a visit written in this run waits for a later start, so a visit is never written again after it was summed up. One day took 31 to 49 ms in the middle and mostly below 100 at most, once 570 (tried with Python's SQLite while others worked on the Mac, not in a browser).
- **A day is summed up only when all of it is older than the setting says.** So visits stay whole for 40 to 41 days.

**An end or a fault in the middle** takes the day back whole. The sums are made from visits that go in the same transaction, so nothing counts twice and nothing goes missing. That holds for the browser's storage too: it always has the database as it was between two transactions, perhaps an earlier one, and then the same day is done again. A day that fails is tried again at the next start, the log says so, and recording goes on.

**A wrong clock must not sum up everything.** Were the computer's clock a year ahead, all visits would look old. So age counts from the earlier of two moments: now, and the third-newest date that has visits. With fewer than three dates nothing is summed up. A clock that is wrong on one or two dates does no harm; on three it does. Who plays seldom keeps visits a little longer.

**A visit dated into a day already summed up,** because the clock was over a month behind, is the one exception: the day's sums stay as they are. It goes at a later start, in one transaction that also counts it in `total` and brings `item` and `own_price` up to date.

**Where the database lies makes one difference.** The work of a day is a fixed list of statements, and none needs the answer of another (tried: `resources/one-day.sql`; offers and equipment gave the same sums as a program that did it by itself, and the count of sold rows was tried on cases made by hand).

- If `ask` and `change` answer at once, they run in one `whole`.
- If they answer by a promise, the list goes over as one piece, and the kit has to offer that: several changes as one, all or none. Labels are not held up, since no shop is open.

**What was deleted must not stay in the file.** SQLite leaves deleted bytes, names too, in free pages until they are used again. So the kit's SQLite has to be built to overwrite them (`SQLITE_SECURE_DELETE`). What that costs is to be measured.

### 6. The setting

```yaml
keep_visits_days: {type: integer, default: 40, minimum: 40, maximum: 3650}
```

Its text for the player: "Days for which each shop visit is kept whole, with its seller. Older ones are summed up by item and day, which cannot be undone. When there is no more room, that happens to them all the same. Prices need 40 days. 3650 keeps practically everything."

- **Never below 40** (section 4). `lookback_days` goes up to 30, so the two settings need no rule between them.
- **One number, no second switch.** Ten years are "everything" for this purpose.
- **More days** hold from then on. What was summed up does not come back.
- **Fewer days** take effect at the next start and not at once, so that a slip while typing costs nothing. Only a store without room does not wait for that (section 8).
- **What it costs:** with every visit whole a year takes 32 MB in place of 17 (tried).

### 7. An old store is changed once

The old file is `scans.sqlite3`, of 0.4.0 or of today's `main`, with up to 200 MB. The new one is `market.sqlite3`. **First everything comes over whole, and only 14 days later are old visits summed up for the first time.** So the player can read of it before anything is gone.

1. **The old file is opened and checked,** and from then on only read. A damaged one is put aside, as today.
2. **All visits come over whole, in the order of their numbers and with them,** 100 at a time. Each hundred is one transaction, which notes the last number; dates play no part, since a clock can have been wrong. So an end in the middle goes on from there.
3. **Until that is done, no market values are shown,** since wrong ones would be worse than none. The panel says "Changing your records: 12,000 of 36,683 shop visits". Shops that are opened meanwhile wait in memory and are written afterwards, as today when the database is locked. **As today, they are lost if the page is closed before that;** the panel says how many wait.
4. **From then on the player reads on the plugin's page, and in one line on its panel:**

   > From 15 January your market records take less room: shop visits older than 40 days are then summed up by item and day, without their sellers. This cannot be undone. Market values stay. To keep more days whole, set a higher number of days in the settings.

5. **On that day** the old file goes, and old visits are summed up as in section 5. The old file goes only if the new one, opened anew from the storage, says that all came over.

- **A new player** has nothing old and gets no such text. The setting says it.
- **What this asks of the kit:** to read one database while another is open. Its spec rules that out today, as a non-goal. Without it the plugin reads a hundred visits, closes, opens the other and writes, with a check of the file each time. So the kit should allow a second one, for reading alone.
- **Room:** for those 14 days there is the old file, and beside it up to a third as much. LeafPeek's own files together may grow only within 180 to 220 MB, by what they are (`rust/host/src/plugins/room.rs:59`). So while both are there, the old file must not count in these rows, or settings could no longer be saved; the limit for everything rises from 270 to 340 MB for that time. `web/library/src/reader/room.ts` decides by the same order and changes too. If databases move to the browser's private files, the kit's item sets these limits anew, with this case in it.
- **A full disk, or a browser that gives no more room:** the hundred in hand is taken back, and the old file is untouched. The page says that there is no room, no values are shown, and the plugin tries again at the next start. The button of section 8 is the way out.
- **Time and memory:** the whole year took 5 to 8 seconds (tried with Python, not in a browser). A hundred visits are well below 1 MB. If databases lie in memory, both files do so for the change. That speaks for the browser's private files.
- **The file does not shrink** when visits are summed up. Its free pages are used again. After a year's old store it stays at some 32 MB until the sums have filled it.
- **An older LeafPeek** finds `scans.sqlite3` as long as it is there, without what is new. After that it begins an empty one.

### 8. When the room is used up all the same

Tried for one year; the years after it with the same sums once more. Places in the shop were kept as long as the visits here; for 30 days alone they make it 1 MB less.

| Kept whole | 1 year | 2 years | 5 years |
|---|---|---|---|
| **40 days** | **17 MB** | **25 MB** | **49 MB** |
| 30 days | 15 MB | 23 MB | 48 MB |
| 14 days | 12 MB | 21 MB | 47 MB |
| everything | 32 MB | 64 MB (reckoned) | 160 MB (reckoned) |

When a change is refused for want of room, the plugin makes some, in this order, and tries again:

1. whole visits older than 40 days are summed up, also when the setting says longer, and the page says so. Age counts as in section 5. In the 14 days of section 7 this does not happen;
2. the oldest sums go, a month at a time.

Visits of the last 40 days never go. Deleting gives free pages, so a new visit fits without the file growing. Room that LeafPeek's other files have taken does not come back by it. Only when nothing else is left does the player read that the records are full.

**The player can delete the market records alone,** by a button on the plugin's page that asks once more. Settings and sessions stay. The sentence in `held-back.ts` then names this button.

### 9. Names, privacy, and sharing later

- **Gone after 40 days:** sellers' names, titles, channel and map, also of shops whose seller did not read. Exceptions: the 14 days of section 7, a longer setting, and little play (section 5).
- **What stays** names nobody. A sum from a single shop still says what one shop asked on one day, without saying whose it was.
- **The texts get better, and have to be changed together with the code:** `docs/privacy.md` (three places that say what is kept), and the site's own policy (`official-web-app/app/privacy/shared.tsx`). The legal drafts that wait for the specialist need the same sentence.
- **Sharing market records** (`2026-12-26-web-app-players-share-their-market-records…`): sums could be shared without other players' names, which visits cannot. But sums of several players must not simply be added: two players who saw the same shop would count it twice. That item has to decide it.

## Acceptance criteria

1. **Same values.** From the made-up year on six days, and from the books of the store, each value of section 1 marked "the same" is equal from the old and the new store. Exceptions are listed by name, with their reason.
2. **Planted faults are noticed by criterion 1:** visits kept 25 days; the sellers' worlds left out; `own_price` left out.
3. **Sums,** for made-up days that are reckoned by hand: 2 sold rows and then 1 make 1 and 1; 1 and then 2 make 0 and 2; a row seen twice on one day counts once; a noticed sale whose sold row stands there for two days counts once; a spot price counts for nothing; a stack of stars has one price; two shops that ask the same are two; a shop without a name counts by its title.
4. **All or nothing.** The program is ended after each statement of a day's work, and before and after each save. After the next start the store ends equal to that of a run without an end.
5. **Twice is once.** A second start on the same day, with nothing recorded in between, the change-over done and its 14 days not ending in between, changes nothing.
6. **Never with an open shop:** while one is open, no visit is summed up. When one opens in between, at most the day in hand is finished.
7. **Clock.** With the clock a year ahead on two dates nothing is summed up that was not due. A visit dated into a day already summed up changes no sum and is in `total` once.
8. **No names.** The name of a seller, and the title of a shop, that only visits now summed up had are in no byte of the file.
9. **Setting.** 39 is refused. With 90 and enough room, visits of 89 days are whole. Set lower again, nothing goes before the next start.
10. **Worlds.** A visit without a world, of a seller seen in one world, counts there; after the seller was seen in a second one it counts in neither, also when the first visits were summed up. The seller has a whole visit all the time.
11. **Change-over.** The folder of 0.4.0 in `tests/from_0_4_0` and the made-up year give the same values before and after. Ended within and after any hundred, it goes on and ends the same, also where dates in the old file go backwards. A shop opened meanwhile is recorded once, with its sales, when the page stays open; when it ends before, during or after that write, the shop is there once or not at all. The old file's bytes do not change, and nothing is summed up or deleted before the 14 days are over.
12. **Full.** With room for only a part of the change-over, the old file is untouched, settings are still saved, and the next start with more room completes it. Later, a full store makes room in the order of section 8.
13. **Size,** with the setting at 40 and after making the file anew: the made-up year has at most 20 MB, and five years at most 60.
14. **Time,** with the made-up year in Chrome on the Windows PC: one day is summed up within 200 ms at 95 of 100, and the year comes over within 2 minutes.

## Plan in steps

Each can be merged by itself. Until step 5 no player has any of it.

1. **The tables and a day's sums** as a part of the new plugin, with Node alone. Criteria 3, 5, 8, 10, 13.
2. **The comparison:** today's Rust code reads the new form through views with the old names, as tried here. Criteria 1 and 2. It is the yardstick for all later steps.
3. **When, the setting, and making room.** Criteria 4, 6, 7, 9, and the second half of 12.
4. **The change-over,** with a second database for reading in the kit, and the limits on room. Criteria 11 and 12.
5. **In the browser,** with the page's texts, the button, the privacy texts and the capability records. Criterion 14. It goes to players together with the TypeScript version.

**Not in the Rust version first.** It would mean writing some 85 statements anew twice. No store can be near the limit yet: at 100 shops a day 180 MB take a year and a half. The Rust version keeps its own form until it goes, and serves as the yardstick.

## Risks

- **It cannot be undone.** That is why the first time waits for 14 days, and why the setting never goes below 40.
- **Made-up records are not real ones.** Real shops may stand longer, and stats may differ more. Before the change goes to players, the comparison has to run once over the owner's own store, on their computer; nothing of it goes into the repository.
- **A rule for prices may one day want to look back further.** Only the sums are there then. Visits cannot be made from them.
- **Sums freeze the rules of their day.** Should the rule for spot prices change, old sums do not follow.

## For the owner

1. **Are 40 days right, where you spoke of three weeks?** Recommended: yes. It costs 5 MB more than 14 days, once and not each year. With 14, two thirds of the equipment prices would be gone.
2. **Keep the sums, though nothing shows them yet?** Recommended: yes, 8 MB a year, since they cannot be made later. A chart over months would be an item of its own.
3. **A button that deletes the market records alone?** Recommended: yes. It answers the request's question of how a player makes room without losing settings and sessions.
