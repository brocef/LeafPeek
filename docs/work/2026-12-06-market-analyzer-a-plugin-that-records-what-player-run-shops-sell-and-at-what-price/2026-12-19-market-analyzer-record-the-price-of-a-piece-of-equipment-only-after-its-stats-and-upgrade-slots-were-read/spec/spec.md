# Spec: a price of equipment counts only for pieces with the same primary stats and enhancements left

`MA` stands for `leafpeek/plugins/market_analyzer`. This replaces the spec of 2026-12-19, which stays in Git; its reader part (`equipment_numbers`, `verdict.misfit`) is built. Four things come first and
are taken as given: a sold row's price, the mark on rows that need a hover ("the hover item", part 1), its page (part 2: each listing's stats or "not checked"), and the values "sold" and "listed"
("the two values"). **New title proposed for the item:** "Market Analyzer: a price of equipment counts only for pieces with the same primary stats and enhancements left" (section 1 says why).

- **Check:** LeafPeek read a piece's stats and enhancements left under the mouse and tied them to one row (the hover item).
- **Price group:** the item, the total of each of its primary stats, and the enhancements left. **Primary stat:** one on the plugin's list. All others are secondary.
- **Clean:** every enhancement is left. **Average:** every primary stat is the item's standard one, whatever the secondary ones are. **Uneven:** not both.

## Capability changes
- Changed: `plugins/market-analyzer` (equipment gets market values by price group, and the page shows the piece whose stats the player sets) and `tools/price` (its clean price).
- New term: `price-group`. Changed term: `market-value` (one for each group).

## Problem
A shop row shows only a name, and pieces of one name differ in price by up to 26 times for one stat point (the comment of 2026-12-22 with real prices). So equipment has no market value on the game,
and one mixed from all its rows would be wrong. The hover item stores what a hover read, but no price uses it yet.

## Goals
- Prices count only within a price group. In the item list equipment stands as its clean, average piece; in an item's details the player sets other stats, and the prices follow (the owner, 2026-12-22).
- The player sees what the hover was good for: the group's value, or its few prices with their number, and beside an uneven piece what a clean, average one goes for.

## Non-goals
- Working out a scrolled piece's base stat (dropped by the owner), a search for one exact piece, any use of an item's level or requirements, the readers, and `leafpeek/platform/`.
- An estimate where a group has no price, and the inventory (`2026-12-21-…-shows-two-values-…` keeps these two, the rest of it is done here); the own last price for equipment (`2026-12-19-…-remember-the-last-price-…`).

## Design
### 1. Every price is recorded; only checked ones count
The item's title today says that a price is *recorded* only after a hover. **Decided: every row is still recorded with its price, as today, and only which prices *count* changes.**
- **The owner's words.** The first message says "before a price is recorded". Those of 2026-12-22 are about what is "used in market value calculations", and ask "to retain the most granular data we can".
- **Not recording would lose,** for good, the prices on the web page and every later change of mind. **Recording mixes nothing:** only the verdict's fallback (section 7) still asks for unchecked rows.
- **A row never hovered** keeps its price in the records and on the page, marked "not checked", and counts in no value. So do all rows from before this change.

### 2. The list of primary stats
In one place, `MA/groups.py`, by the Type a description shows. "Enhancements left" is on it for every kind, in the code and not as a word.

| Type | Primary stats |
|---|---|
| Top, Bottom, Outfit, Gloves, Earrings, Cape | STR, DEX, INT, LUK, Critical Rate, Critical Damage ("all armor") |
| Shoes | all armor, Speed, Jump |
| Hat | all armor, Accuracy |
| Shield | all armor, Weapon Def., Accuracy |
| Wand, Staff | Magic Attack |
| Every other weapon | Weapon Attack |

- **Still with the owner:** Accuracy on gloves and Evasion on shoes, each one word on one line. **An entry for a single item** could replace its kind's line; none is needed today.
- **A stat the piece does not have is 0,** so a primary stat where the standard has none makes a group of its own.
- **The standard stats and the number of enhancements** come from `equipment.json`, which LeafPeek brings along (`leafpeek.tables.equipment`), and never from what was seen. Section 9 has the names without.
- **Nothing of a group is stored.** It is worked out from the stored stats each time, so a changed list regroups everything already read, with no new hover.

### 3. Which prices count for a group
| | Counts |
|---|---|
| Listed | a check of a row for sale that has not ended. An end in any visit of that seller counts, as in the hover item |
| Sold | a check of a sold row (section 4), unless a newer hover replaced it |

The rest is as for every item (the two values, section 1): one price for each shop, 3 different shops, the look-back, the shop itself left out, joke prices dropped. Noticed sales (`Store.sales`) have no
stats and are left out; nothing is lost, since a sold piece leaves a sold row.
- **Two alike rows whose checks fall in different groups:** each check counts in its own. Beside the rows nothing says which is which, so they show `market ?`.

### 4. A sold piece
That a sold row is marked, can be hovered and has a check of its own is the hover item's part 1 (the owner said yes to the marks). What it means for the sold prices:
- **A checked row that sells in an open shop** keeps its check, now as sold, by the hover item's rule: it was the only row of that item and price, **and** its own place of the list now reads sold.
  "The only row" alone gave the check to another row in 591 of 7,637 made-up sales; with the place, in 0 of 6,209.
- **Sold between two visits: no check. Decided,** since no place is known then and nothing shows that the sold row is the checked piece. It says `hover to check`, and one hover puts its price in a group.
  Little is lost: of 116 sold pieces in the records on this Mac, 1 had been seen for sale before. Its price from then still counts as listed within the look-back, as for any item no longer for sale.

### 5. How often a group reaches a value: almost never, and at first not once
**Today every piece that needs a hover would have no price,** since no record holds stats; hovers made from the hover item's first part on will count. Of 77 different pieces hovered over shops in the recordings, 32 were clean and average, 20 clean with another
primary stat, and 25 scrolled. Of 13 names hovered more than once, 11 had no two pieces in one group. So only the clean, average group can be expected to fill. Worked out from that share (0.42) and the
number of shops for each name, on copies of the records, the item list would show for its clean, average pieces (a value: sold or listed; else 1 or 2 prices; else none):

| Records | Names that need a hover, all with no price today | Every row hovered | Every second row hovered |
|---|---|---|---|
| Own capture (6.1 days) | 129 | value 1, few 65, none 63 | value 0, few 36, none 93 |
| From a browser (1.2 days) | 185 | value 6, few 101, none 77 | value 1, few 62, none 122 |
| Both together | 243 | value 14, few 132, none 97 | value 3, few 86, none 154 |

- **1 or 2 prices are the usual case,** and half the names or more were in one shop only. They are shown as what they are, never as a market value or a percent.
- **Shields** are thinnest, since each total of Weapon Def. is a group (+1: 1.1 times the average one's price, +5: 7.7 times). Joining totals would need a rule the owner did not give, so groups stay exact.

### 6. On the game
| A checked piece | Words, first line | Second line, if uneven |
|---|---|---|
| its group has a value | `-12%` `880K, market listed 1.00M` | `clean, average one listed 15,000` |
| 1 or 2 shops have a price | `clean, DEX 6` `350K, 2 shops list 320K-410K`; `1 shop sold 230K` | the same |
| none | `clean, average` `60,000, market ?` | the same |
| not checked | `hover to check` `1.20M, market ?`, as the hover item has it | none |

- **The mark's next step:** where the mark stood, the piece's group is named until there is a percent, so the player sees that the hover worked: `clean, average`; `clean, DEX 6` (the one primary stat that is
  not standard); `clean, uneven` (several); `0 of 7 left` (scrolled); `5 left` (number not known). Short names: `attack`, `magic`, `crit`, `crit dmg`, `def`, `acc`, `speed`, `jump`.
- **The second line** is the clean, average group's value, if it has one. An unchecked row does not get it: beside unknown stats it would invite the very comparison the owner warns of.
- **The player's own shop:** the same, with a black percent. A clean, average piece with a value has both values below its price, as every item there. An uneven one keeps the second line above, unless both
  values of its own group are known: then these stand there, and the clean, average one is on the page. **A sold row** has the same words in its dark colours and no percent.
- **When room is short,** the row's own price goes first, then the group's name, then "one", then the second line (above text size 1.32). The group's prices and the percent go last.
- **Settings:** the name and the mark belong to `show_checks`, the values and the second line to `show_values`, the percent to `show_deals`. None is new. `prices.shown` and `prices.against` choose the price, for few prices too.

### 7. The verdict on a scrolled piece, and `leafpeek price`
Their clean price is `prices.low` today: the lowest quarter of the mixed listings. **Now it is the clean, average group's listed value.** Without one, `prices.low` stays, without the rows known to be uneven
(else about 1 and 6 names would have a clean price, where 10 and 31 have one today). It then says `(clean about 980k)` for `(clean 980k)`, and "from listings whose stats were not read" on the panel and in the command.

### 8. The web page
**The item list and the search** have one row for each name. For a piece that needs a hover every price in it is of the clean, average piece, and `clean, average` stands under the name:

| | It has a value | 1 or 2 shops | None |
|---|---|---|---|
| "Sold", "Listed" | the value, `9 rows, 4 checked` | `–`, `2 shops list 320K to 410K` or `1 shop sold 120K` | `–`, `no checked price` |
| "Lowest now", "7 days" | from its checked rows alone | the same | `–` |

**An item's details open on that piece,** wherever they are opened. There the player sets another in one of two tables, and everything else in the details follows:
1. **"Prices by stats", picking a piece that was seen:** a line for each group with its full name (`DEX 6, 7 left`), Sold, Listed, each a value or the few prices, when last seen, and a button `Show`. Neighbours
   stand beside each other: the enhancements left, most first, then each primary stat; the clean, average line is always first. At most 10 lines: that one, the one shown, then those seen last.
2. **"Or change one number":** a line for each primary stat that the average piece or a checked one has, and for the enhancements left: the average piece's number, the one shown, and two buttons that name the
   next lower and higher number **that was seen** (`DEX 5`, `DEX 7`). Any other number could only give "no checked price".

| Part of the details | Shows |
|---|---|
| The figures | what is set (`clean, average`, below it `DEX 5, Accuracy 5, 7 left`), and its Sold, Listed, lowest, highest and numbers of rows |
| The line below them | which pieces count. Without a checked price: `No price of a piece with DEX 6, Accuracy 6 and 7 left was checked in the last 7 days.`, and "–" in all figures: never a mixed price |
| The chart; "Listed now"; "Sold in the last 7 days" | only checked rows of what is set, with **all** stats that were read. The percent compares with what is set |
| "Not checked" | the rows without a check, apart, for sale and sold: "12 rows that count for no price, 300K to 4.00M", and the 5 cheapest. The sentence about mixed prices goes for good |

- **Why buttons in tables:** the page's parts have chips (one of a few), a text field and buttons, but no number field and no drop-down list. Chips have no room for prices, and a line of them for each stat would come
  and go, which makes the page forget how the tables below were sorted. In a text field the player would have to know how to write it. Buttons in cells need no new part.
- **The page must stay within the host's limits,** or it is refused whole. Three items open with 15 lines in every table passed them (1,710 entries of 1,500, and the letters). So the tables are shorter, and
  the plugin counts before it sends: if it is too much, the items opened earlier get 5 lines a table, and then only the line that asks to open them again.
- **What a click costs:** the page asks the plugin, as for the categories; drawing today's page anew with two items open took 9 ms, 28 at most, on the browser's records. The plugin keeps what is set by the
  item's name, so it survives new shops and updates. Clicking the item's row, a search or a new start of LeafPeek goes back to clean, average.
- **"Shop open now":** "Market value" is from the row's own group, or its few prices as in the list, or `hover to check`; the percent as on the game. **"Newest listings":** each row's group, or `not checked`.

### 9. Pieces that are special
| The piece | What happens |
|---|---|
| Its name was read, but not its stats | `could not read` (the hover item). Recorded, counts nowhere |
| It takes no scrolls (cosmetic; none of its records is in `equipment.json`) | **priced by its name, as any other item,** with both values and a percent: the owner, 2026-12-20, "Hover is only necessary for equips which can be scrolled". 43 and 81 names in the records |
| One of the seven whose number of enhancements the table lacks (none is in the records) | needs a hover; its group is its totals and what is left. Never called clean: no second line, and the list says `–`, `open it for its stats`. Its details open on the piece seen last |
| Blue Moon, a top and an earring | the check's Type and numbers say which; if they do not, it has no group. List and details as in the line above, each group with its Type |
| Its kind has no line on the list | cannot happen today, and a test says so if a table update brings one. Then it has no group and counts nowhere |

**Two parts.** Part 1 is sections 1 to 6, 8 and 9; it needs both parts of the hover item, and the two values. Part 2 is section 7, the verdict and `leafpeek price`.

## Acceptance criteria
Invented shops, area 512 × 400 at (100, 50), scale 1, text size 1. Prices are listed ones; percents and words are the lean's of the two values. 11 is part 2.
1. Work Gloves, clean: Critical Rate 1 at 2,000, 2,200 and 2,400, and Critical Rate 2 at 1.1M, 1.2M and 1.3M, six shops: values 2,200 and 1,200,000. Weapon Def. off by 1 in any of them changes nothing.
2. For each Type of section 2, another total of any primary stat, or another number of enhancements left, makes another group; another total of any other stat does not.
3. A shop's row without a check changes no value, at any price. Its listing is stored with its price, as before. A database made before this keeps every row, and has no value for equipment until a hover.
4. Replacing the list in the plugin (`monkeypatch`: Accuracy added to "Gloves") regroups stored checks with no write to the database.
5. Two shops: no value; the row says `2 shops list 320K-410K` and has no percent. The judged shop's own price is in neither. A check that ended, here or in a later part of its visit, does not count.
6. Every line of section 6's table, in another's shop and in the own. The first row's one line is at y 218, two are at 210.4 and 224, all from x 339. Each form of the group's name.
7. A sold row's check counts as sold for its group and in no listed value; an unchecked sold row counts nowhere.
8. A checked single row that sells at its place of the list counts as sold for its group. In another place, or with a second row of that item and price, it does not, and the mark is there.
9. A cosmetic hat listed by 3 shops has a percent and a value, without a hover. Old Gladius: `7 left`, and no second line. Blue Moon's two items never share a value.
10. At text sizes 0.6 to 2.5 nothing passes the area's edges; up to 1.32 the group's prices and the second line are there. Each setting of section 6 takes only its own words away.
11. The verdict and `leafpeek price` use 1,000,000 with 3 checked clean, average listings at it beside unchecked ones at 100,000; without the 3, today's figure, with "about". Uneven rows never change it.
12. The page: each cell of section 8's tables, for a name with a value, 2 prices, 1 and none; an item that needs no hover is as before. `Show`, `DEX 7` and `0 left` change figures, chart and listings, and a new shop
    leaves them set. No check: "–" and no mixed price. Weapon Def. 150, 151, 154: three lines in that order. 20 groups: 10 lines, the one shown among them. Three items open so, with the longest names and stats: within the host's limits.
13. A row for sale that was checked, seen sold in a later visit: `hover to check`, in no sold value. Its listed price still counts.

## Risks
- **Few values, and an item list full of "–" for equipment** until pieces are hovered. Most hovers bring a name and one or two prices at first. If that is too little, the next step is the estimate, not a looser group.
- **A price a shop has changed since** counts in its group until the look-back ends, when the row at its new price was not hovered.
- **The share 0.42** comes from 77 pieces the owner chose to hover, so it may be off for shops as a whole.

## For the QA plan (the orchestrator posts it as a comment)
QA plan. Needed: `leafpeek run --overlay`, players' shops with equipment, some of it sold, and your own shop. Not tested: the inventory, and an estimate for pieces nobody else lists.
1. **Hover a piece for sale.** `hover to check` becomes a percent, or what the piece is (`clean, average`, `clean, DEX 6`, `0 of 7 left`) with the prices of others like it. Is it clear, and not too much?
2. **Hover a sold piece.** Its dark mark goes the same way, and its price counts as sold. An uneven piece also says what a clean, average one goes for, once 3 shops with one were checked.
3. **On the web page,** equipment in "Items recorded" is the clean, average piece; many say `no checked price` at first. Open one: `Show` and the buttons `DEX 6` or `0 left` set another piece, and prices, history and
   listings follow. Is it easy to set? Should a row of "Shop open now" open on its own stats instead? Prices of pieces never hovered are still there, as "not checked".
