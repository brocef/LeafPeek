# Spec: a price of equipment counts only for pieces with the same primary stats and enhancements left

`MA` stands for `leafpeek/plugins/market_analyzer`. This replaces the spec of 2026-12-19, whose reader part is built. Taken as given: a sold row's price, the marks on rows that need a hover, later visits and
their page ("the hover item"), the values "sold" and "listed" ("the two values"), and the labels as the newest code draws them (51706609). **New title proposed:** "Market Analyzer: a price of equipment counts only for pieces with the same primary stats and enhancements left" (section 1).

- **Check:** LeafPeek read a piece's stats and enhancements left under the mouse and tied them to one row (the hover item). A piece is known by its slot, its place in the shop's whole list (the owner).
- **Price group:** the item, the total of each of its primary stats, and the enhancements left. **Primary stat:** one on the plugin's list. All others are secondary.
- **Clean:** every enhancement is left. **Average:** every primary stat is the item's standard one, whatever the secondary ones are. **Uneven:** not both.

## Capability changes
- Changed: `plugins/market-analyzer` (market values by price group; the page shows the piece whose stats the player sets), `tools/price` (its clean price). Term: `price-group` new, `market-value` changed (one for each group).

## Problem
A shop row shows only a name, and pieces of one name differ in price by up to 26 times for one stat point. So equipment has no market value, and a mixed one would be wrong. What a hover read is stored, but no price uses it.

## Goals
- Prices count only within a price group. In the item list equipment stands as its clean, average piece; in an item's details the player sets other stats, and the prices follow (the owner, 2026-12-22).
- The player sees what the hover was good for: the group's value, or its few prices with their number, and beside an uneven piece what a clean, average one goes for.

## Non-goals
- Working out a scrolled piece's base stat (dropped by the owner), a search for one exact piece, any use of an item's level or requirements, the readers, and `leafpeek/platform/`.
- An estimate where a group has no price, and the inventory (`2026-12-21-…-shows-two-values-…` keeps these two, the rest of it is done here); the own last price for equipment (`2026-12-19-…-remember-the-last-price-…`).

## Design
### 1. Every price is recorded; only checked ones count
The item's title says that a price is *recorded* only after a hover. **Decided: every row is still recorded, and only which prices *count* changes.** The owner's later words are about what is "used in market value calculations".
- **A row that was not checked** keeps its price in the records and on the page, marked "not checked", and counts in no value. So do all rows from before this change. Not recorded, a price would be lost for good.

### 2. The list of primary stats
In one place, `MA/groups.py`, by the Type a description shows. "Enhancements left" is on it for every kind, in the code and not as a word.

| Type | Primary stats |
|---|---|
| Top, Bottom, Outfit, Earrings, Cape | STR, DEX, INT, LUK, Critical Rate, Critical Damage ("all armor") |
| Gloves | all armor, Accuracy (asked) |
| Shoes | all armor, Speed, Jump, Evasion (asked) |
| Hat | all armor, Accuracy |
| Shield | all armor, Weapon Def., Accuracy |
| Wand, Staff | Magic Attack |
| Every other weapon | Weapon Attack |

- **Not yet the owner's decision,** asked on 2026-12-22: the two words marked "asked", each one word on one line. The answer goes in before part 1a is built. Each made its item about 2.2 times as dear.
- **A stat the piece does not show is 0, because every line was read.** The reader gives numbers only when each line down to "Remaining Enhancements" was read, with no gap; otherwise the row says
  `could not read`, and there is no group. The standard stats and the number of enhancements come from `leafpeek.tables.equipment`, never from what was seen. Section 9 has the names without.
- **Nothing of a group is stored,** so a changed list regroups everything already read, with no new hover. An entry for a single item could replace its kind's line; none is needed today.

### 3. Which prices count for a group
**One check is one piece, in however many visits it is stored:** the hover item writes it again with each later visit that takes it over. All its visits are put together first, then come the look-back and the group. The rest is as for every item (the two values, section 1).
- **Ended** in any visit of that seller: it counts nowhere. **Sold** in any visit: it counts once, as sold and never as listed, and is dated by the first visit that saw it sold.
- **Else it is listed,** while the shop's newest visit that had the item holds it. Where the slot is known in both, the slot decides: a newer visit that did not see it, or could not read it, says nothing against the piece.
  This comes before the group: a shop with DEX 6 at 350K on Monday, and on Tuesday with that item at other prices only, has no price for DEX 6 any more.
- **Each row has its own check and group,** also beside an alike one; a check without a known slot counts too. Noticed sales (`Store.sales`) have no stats and are left out: a sold piece leaves a sold row anyway.

### 4. A sold piece
- **A checked row that sells in an open shop** keeps its check, now as sold, whatever alike rows show. **Sold between two visits:** a check that the sold row takes over counts as sold for its group, with no new
  hover (the owner, 2026-12-22). The hover item's part 2 decides which row takes one over; a sold row without a check says `hover to check`.
- **A sold row that is hovered again is no second sale:** a check first read on a sold row is left out when an earlier visit of that shop had a sold one of that item, price, bundle **and stats**. An alike piece with other stats is another piece, and counts.

### 5. How often a group reaches a value: almost never, and at first not once
**Today every piece that needs a hover would have no price,** since the copies measured hold no stats; checks made from the hover item's first part on will count. Of 77 different pieces hovered over shops in the
recordings, 32 were clean and average, 20 clean with another primary stat, and 25 scrolled. Of 13 names hovered more than once, 11 had no two pieces in one group. So only the clean, average group can be expected
to fill. From that share (0.42) and the number of shops for each name, the item list would show for its clean, average pieces (a value: sold or listed; else 1 or 2 prices; else none):

| Records | Names that need a hover, all with no price today | Every row checked | Every second row checked |
|---|---|---|---|
| Own capture (6.1 days) | 129 | value 1, few 65, none 63 | value 0, few 36, none 93 |
| From a browser (1.2 days) | 185 | value 6, few 101, none 77 | value 1, few 62, none 122 |

- **1 or 2 prices are the usual case,** shown as what they are, never as a market value or a percent. **Hovering gives fewer checks:** of 22 recorded hovers over a row that needs one, 9 made one (the hover item).

### 6. On the game
| A checked piece | Words, first line | Second line, if uneven |
|---|---|---|
| its group has a value | `-12%` `880K, market listed 1.00M` | `clean, average one listed 15,000` |
| 1 or 2 shops have a price | `clean, DEX 6` `350K, 2 shops list 320K-410K`; `1 shop sold 230K` | the same |
| none | `clean, average` `60,000, market ?` | the same |
| not checked; hovered and not read | `hover to check` `1.20M, market ?`; `could not read` `1.20M, market ?` | none |

- **The mark's next step:** where the mark stood, the piece's group is named until there is a percent, so the player sees that the hover worked: `clean, average`; `clean, DEX 6` (the one primary stat that is not
  standard); `clean, 2 stats differ`; `0 of 7 enhancements left` (scrolled); `5 enhancements left` (number not known). Stats in short: `attack`, `magic`, `crit`, `crit dmg`, `def`, `acc`, `eva`, `speed`, `jump`.
- **The second line** is the clean, average group's value, if it has one. An unchecked row does not get it: beside unknown stats it would invite the very comparison the owner warns of.
- **The player's own shop:** the same, with a black percent. A clean, average piece with a value has both values below its price, as every item there. An uneven one keeps the second line above, unless both
  values of its own group are known: then these stand there, and the clean, average one is on the page. **A sold row** has the same words in its dark colours and no percent.
- **The row under the mouse keeps its labels** (the owner), so what the hover was good for stands there as soon as the check is made. At text size 1 both lines stay with the mouse 9 or more of the row's 36
  pixels down; higher up the description covers the second (the two values, section 5). The cost to make, right of the description, begins 36 pixels below the mouse: only rows below give way to it.
- **When room is short,** the name gets its short form (`2 stats differ`, `0 of 7 left`, `5 left`). Then the row's own price goes, the name, "one", and the second line, which also goes wherever two lines do not
  both fit (above text size 1.32, or under a description). The group's prices and the percent go last. Of the 273 pixels at text size 1, `clean, DEX 6` with `350K, 2 shops list 320K-410K` takes 274, so `350K` goes.
- **Settings:** the name and the mark belong to `show_checks`, the values and the second line to `show_values`, the percent to `show_deals`. None is new. `prices.shown` and `prices.against` choose the price, for few prices too.

### 7. The verdict on a scrolled piece, and `leafpeek price`
Their clean price is `prices.low` today: the lowest quarter of the mixed listings. **Now it is the clean, average group's listed value.** Without one, `prices.low` stays, over checked and unchecked listings
together, without the rows known to be uneven (else about 1 and 6 names would have a clean price, where 10 and 31 have one today). It then says `(clean about 980k)` for `(clean 980k)`, and "from checked and unchecked listings" on the panel and in the command.

### 8. The web page
**The item list and the search** have one row for each name. For a piece that needs a hover every price in it is of the clean, average piece, and `clean, average` stands under the name. **The numbers count checked
pieces,** each once however often it was seen, and their shops. Rows not checked belong to no group: they are counted apart, in the details.

| | It has a value | 1 or 2 shops | None |
|---|---|---|---|
| "Sold", "Listed" | the value, `5 pieces, 3 shops` | `–`, `2 shops list 320K to 410K` or `1 shop sold 120K` | `–`, `no checked price` |
| "Lowest now", "7 days" | from its checked pieces alone | the same | `–` |

**An item's details open on that piece.** Only a checked row of "Shop open now" opens on its own stats (**not yet the owner's decision,** asked on 2026-12-22; one function, `Page.opens_on`; the answer goes in
before part 1b is built). In the details the player sets another piece in one of two tables, and everything else there follows. A button `Clean, average` goes back to that piece:
1. **"Prices by stats", picking a piece that was seen:** a line for each group with its full name (`DEX 6, 7 enhancements left`), Sold, Listed, each a value or the few prices, when last seen, and a button `Show`. Neighbours
   stand beside each other: the enhancements left, most first, then each primary stat; the clean, average line is always first. At most 10 lines: that one, the one shown, then those seen last.
2. **"Or change one number":** a line for each primary stat that the average piece or a checked one has, and for the enhancements left: the average piece's number, the one shown, and two buttons that name the
   next lower and higher number that was seen (`DEX 5`, `DEX 7`). Below each stands the price it leads to, in the list's words, or `no checked price`: of 58 such buttons in the recordings only 19 lead to a seen piece.
   **A limit, for now:** a number never seen cannot be set. It could only say `no checked price`, and the page has no number field (the QA plan asks the owner).

| Part of the details | Shows |
|---|---|
| The figures | what is set (`clean, average`, below it `DEX 5, Accuracy 5, 7 enhancements left`), and its Sold, Listed, lowest, highest, pieces and shops |
| The line below them | which pieces count. Without a checked price: `No price of a piece with DEX 6, Accuracy 6 and 7 enhancements left was checked in the last 7 days.`, and "–" in all figures: never a mixed price |
| The chart; "Listed now"; "Sold in the last 7 days" | only checked rows of what is set, with **all** stats that were read. The percent compares with what is set |
| "Not checked" | the rows without a check in each shop's newest visit that had the item, for sale and sold: "12 rows that count for no price, 300K to 4.00M", and the 5 cheapest. The sentence about mixed prices goes for good |

- **What is set stays,** by the item's name (from "Shop open now", by the row's slot, so that alike rows are set apart): through new shops and updates, when the row is folded and opened again, and when LeafPeek
  shortened the item. Only the button, a new search and a new start of LeafPeek go back to the piece the details open on. Two open pages share what is set, as they share the search.
- **"Shop open now":** "Market value" is from the row's own group, or its few prices as in the list, or `hover to check`; the percent as on the game. **"Newest listings":** each row's group, or `not checked`.
- **The page must stay within the host's limits** (1,500 entries, 20,000 letters), or it is refused whole. The host also counts the overlay and the panel, which the page cannot see: about 1,700 letters with six
  rows in sight, each with two lines, three problems and the longest verdict. **So the page keeps to 18,000 letters and 1,450 entries.** It counts before it sends, and takes the first step that fits:
  1. every table has at most 10 lines, "Not checked" 5; 2. the items opened earlier have 5 a table; 3. they have only the line `Fold this row and open it again.`; 4. the newest item has 5; 5. it has 3;
  6. it has only the line `No room to show this item: search for it.` An item searched for is the newest until a row is clicked. What was shortened is part of what a section is built from, so none is sent stale.
- **A closed row** holds `Opening…`; one that was clicked before, the line of step 3. **Measured** (names and stats, items open, rows in the shop): the longest, 3 and 24: step 5, 16,713 letters; ordinary, 2 and 12:
  step 3, 13,537; the worst, also with the longest sellers, titles and places everywhere and every row clicked before: step 6, 15,889.

### 9. Pieces that are special
| The piece | What happens |
|---|---|
| It takes no scrolls (cosmetic; none of its records is in `equipment.json`) | **priced by its name, as any other item,** with both values and a percent: the owner, 2026-12-20, "Hover is only necessary for equips which can be scrolled". 43 and 81 names in the records |
| One of the seven whose number of enhancements the table lacks (none is in the records) | needs a hover; its group is its totals and what is left. Never called clean: no second line, and the list says `–`, `open it for its stats`. Its details open on the piece seen last |
| Blue Moon, a top and an earring: the only name whose records differ in build | the check's Type and numbers say which; else it has no group. List and details as in the line above, each group with its Type. A test on the tables fails when another such name comes with two records of one kind |

**Three parts,** after the hover item (both parts) and the two values. **1a:** sections 1 to 6, and 9 on the game. **1b:** section 8, and 9 on the page. **2:** section 7. 1a and 1b are built and reviewed apart but
merged one right after the other, or the page would go on mixing the prices that the game keeps apart.

## Acceptance criteria
Invented shops, area 512 × 400 at (100, 50), scale 1, text size 1. Prices are listed ones; percents and words are the lean's of the two values. **5, 7 and 8 write their visits with the real store and read them back.** 12 and 13 are part 1b, 11 is part 2.
1. Work Gloves, clean: Critical Rate 1 at 2,000, 2,200 and 2,400, and Critical Rate 2 at 1.1M, 1.2M and 1.3M, six shops: values 2,200 and 1,200,000. Weapon Def. off by 1 in any of them changes nothing.
2. For each Type of section 2, another total of any primary stat, or another number of enhancements left, makes another group; another total of any other stat does not. One stat line covered: `could not read`, no group.
3. A shop's row without a check changes no value, at any price. Its listing is stored with its price, as before. A database made before this keeps every row, and has no value for equipment until a hover.
4. Replacing the list in the plugin (`monkeypatch`: Accuracy taken from "Gloves") regroups stored checks with no write to the database.
5. Two shops: no value; the row says `2 shops list 320K-410K` and has no percent. The judged shop's own price is in neither. A check that ended, here or in a later part of its visit, does not count.
6. Every line of section 6's table, in another's shop and in the own: one line at y 218, two at 210.4 and 224, all from x 339. Each form of the group's name, full where it fits and else short. With the mouse on an
   uneven row 9 pixels down, both lines stay, and the cost to make is right of the description; 8 down, one line.
7. A sold row's check counts as sold for its group and in no listed value. Of two alike rows one is checked: its group's words beside it, `hover to check` beside the other. Then the other, with DEX 6: each has its
   own words and counts in its own group.
8. A checked row that sells in its slot counts as sold at once, also beside an alike row for sale. **Over three visits:** for sale, sold, sold (also where the third did not take the check over and was hovered
   again): one sale, dated by the second, and no listed price. An end in any of them: neither. First seen sold 8 days ago, and again today: none. For sale in a known slot of page 2: it counts after a visit that saw
   only page 1, not after one with another price there. A sold row without a check: `hover to check`, in no value.
9. A cosmetic hat listed by 3 shops has a percent and a value, without a hover. Old Gladius: `7 enhancements left`, and no second line. Blue Moon's two items never share a value.
10. At text sizes 0.6 to 2.5 nothing passes the area's edges; up to 1.32 the group's prices and the second line are there. Each setting of section 6 takes only its own words away.
11. The verdict and `leafpeek price` use 1,000,000 with 3 checked clean, average listings at it beside unchecked ones at 100,000. With 2 of them and one unchecked, today's figure, with "about" and "checked and unchecked listings". Uneven rows never change it.
12. The page: each cell of section 8's tables, for a name with a value, 2 prices, 1 and none; an item that needs no hover is as before. `Show`, `DEX 7` and `0 left` change figures, chart and listings, and the price
    below a button is the one it leads to. No check: "–", no mixed price. Weapon Def. 150, 151, 154: three lines in that order. 20 groups: 10 lines, the one shown among them. One piece in three visits beside two
    unchecked rows: `1 piece, 1 shop`, and 2 rows "Not checked". Two alike checked rows of "Shop open now" open each on its own stats.
13. What is set stays after a new shop, folding and shortening; `Clean, average`, a search and a new start undo it. The three pages measured in section 8 take the steps named there, and the host accepts them with the fullest overlay and panel. None is sent stale.

## Risks
- **Few values, and an item list full of "–" for equipment** until pieces are checked; shields fewest, since each total of Weapon Def. is a group. The next step would be the estimate, not a looser group. The share 0.42 is from 77 pieces.
- **A piece that no newer visit looked for** (its page was not seen again) counts as listed until the look-back ends, though it may be gone.

## For the QA plan (the orchestrator posts it as a comment)
QA plan. Needed: `leafpeek run --overlay`, players' shops with equipment, some of it sold, and your own shop. Not tested: the inventory, and an estimate for pieces nobody else lists.
1. **Hover a piece for sale.** `hover to check` becomes, with the mouse still there, a percent, or what the piece is (`clean, average`, `clean, DEX 6`, `0 of 7 enhancements left`) with the prices of others like it. Is it clear, and not too much?
2. **Hover a sold piece.** Its dark mark goes the same way, and its price counts as sold. An uneven piece also says what a clean, average one goes for, once 3 shops with one were checked.
3. **On the web page,** equipment in "Items recorded" is the clean, average piece; many say `no checked price` at first. Open one: `Show` and the buttons `DEX 6` or `0 left` set another piece, and prices, history and
   listings follow. Is it easy to set? Only numbers that were seen can be set: do you want to type any other? A checked row of "Shop open now" opens on its own stats: is that right?
