# Spec: a price of equipment counts only for pieces with the same primary stats and enhancements left

`MA` stands for `leafpeek/plugins/market_analyzer`. This replaces the spec of 2026-12-19, whose reader part is built. Taken as given, as built at b511dda4: a sold row's price, the marks on rows that need a
hover with later visits and their page ("the hover item"), the values "sold" and "listed" ("the two values"), and the hovered row that keeps its labels. **New title proposed:** "Market Analyzer: a price of equipment counts only for pieces with the same primary stats and enhancements left" (section 1).

- **Check:** LeafPeek read a piece's stats and enhancements left under the mouse and tied them to one row (the hover item). A piece is known by its slot, its place in the shop's whole list (the owner).
- **Price group:** the item, the total of each of its primary stats, and the enhancements left. **Primary stat:** one on the plugin's list. All others are secondary.
- **Clean:** every enhancement is left. **Average:** every primary stat is the item's standard one, whatever the secondary ones are. **Uneven:** not both.

## Capability changes
- Changed: `plugins/market-analyzer` (market values by price group; the page shows the piece whose stats the player sets). Term: `price-group` new, `market-value` changed (one for each group).

## Problem
A shop row shows only a name, and pieces of one name differ in price by up to 26 times for one stat point. So equipment has no market value, and a mixed one would be wrong. What a hover read is stored, but no price uses it.

## Goals
- Prices count only within a price group. In the item list equipment stands as its clean, average piece; in an item's details the player sets other stats, and the prices follow (the owner, 2026-12-22).
- The player sees what the hover was good for: the group's value, or its few prices with their number, and beside an uneven piece what a clean, average one goes for.

## Non-goals
- **The clean price of the verdict on a scrolled piece and of `leafpeek price`:** an item of its own since 2026-12-23. Both stay as they are.
- Working out a scrolled piece's base stat (dropped by the owner), a search for one exact piece, any use of an item's level or requirements, the readers, and `leafpeek/platform/`.
- An estimate where a group has no price, and the inventory (`2026-12-21-…-shows-two-values-…` keeps these two, the rest of it is done here); the own last price for equipment that needs a hover (`2026-12-19-…-remember-the-last-price-…`).

## Design
### 1. Every price is recorded; only checked ones count
The item's title says that a price is *recorded* only after a hover. **Decided: every row is still recorded, and only which prices *count* changes.** The owner's later words are about what is "used in market value calculations".
- **A row that was not checked** keeps its price in the records and on the page, marked "not checked", and counts in no value. So do all rows from before this change. Not recorded, a price would be lost for good.

### 2. The list of primary stats
In one place, `MA/groups.py`, by the Type a description shows: the owner's list as they gave it. "Enhancements left" is on it for every kind, in the code and not as a word.

| Type | Primary stats |
|---|---|
| Top, Bottom, Outfit, Earrings, Cape, Gloves | STR, DEX, INT, LUK, Critical Rate, Critical Damage ("all armor") |
| Shoes | all armor, Speed, Jump |
| Hat | all armor, Accuracy |
| Shield | all armor, Weapon Def., Accuracy |
| Wand, Staff | Magic Attack |
| Every other weapon | Weapon Attack |

- **Accuracy on gloves and Evasion on shoes** are not on it, though each made its item about 2.2 times as dear: the list stays until the owner decides otherwise. Each would be one word on one line.
- **A stat the piece does not show is 0, because every line was read.** The reader gives numbers only when each line down to "Remaining Enhancements" was read, with no gap; otherwise the row says
  `could not read`, and there is no group. The standard stats and the number of enhancements come from `leafpeek.tables.equipment`, never from what was seen. Section 8 has the names without.
- **Nothing of a group is stored,** so a changed list regroups everything already read, with no new hover. An entry for a single item could replace its kind's line; none is needed today.

### 3. Which prices count for a group
**One rule says what was sold and one what is for sale: those behind the page's two tables today.** Each gives a piece once, with its check or without; the group only sorts what they give. The rest is as for every item (the two values, section 1).
- **Sold** is what `Store.sold` gives: each piece once, dated by the first visit that saw it sold.
- **For sale** are the lines of "Listed now": the rows of the shop's newest visit that had the item, less what sold in it. This comes before the group: a shop with DEX 6 at 350K on Monday, and on Tuesday with that
  item at other prices only, has no price for DEX 6 any more. **A piece on a page which that visit did not open** counts again once the page is seen, with no new hover, as for every item.
- **30 days count for equipment that needs a hover,** on the game and on the page. With 7, no group would ever fill (section 5). A longer `lookback_days` of the player's goes on counting; every other item keeps its days.
- **Each value says how old its newest price is,** since that can be weeks: beside a row from one day on, `market sold 1.00M, 12d ago`.
- **Each row has its own check and group,** also beside an alike one; a check without a known slot counts too. A row whose check ended is one that was not checked. Noticed sales
  (`Store.sales`) have no stats and are left out: a sold piece leaves a sold row anyway.

### 4. A sold piece
- **With a check it counts as sold for its group,** made before it sold or after, with no new hover (the owner, 2026-12-22). Without one it says `hover to check`.
- **A sold row that is hovered again is no second sale** where its stats and enhancements left are the same; an alike piece with others is another piece, and counts. `Store.sold` decides both.
- **What sold does not come back.** A check that a later visit has as sold is never given to a row for sale (`later.py`). Before, a shop with two alike pieces, of which one sold, was cleared and had another put
  up at its price, gave the sold one's check to the new one.

### 5. How often a group reaches a value: seldom
**Today every piece that needs a hover would have no price.** The owner's first records with checks: 79 checks in 40 minutes of play and 15 shops give 60 groups, one of them seen in two shops and none in three. 44 of 100
checks are of a clean, average piece, so that group fills first. **1 or 2 prices are the usual case,** shown as what they are, never as a market value or a percent.

### 6. On the game
The owner, 22 and 23 December 2026: another player's shop shows only what was sold, and the percent compares with "Sale price or "-" if not enough sales data" (the two values, section 4). So a group that was only seen for sale has no value there.

| A checked piece | Words, first line | Second line, if uneven |
|---|---|---|
| its group has a sold value | `-12%` `880K, market sold 1.00M, 12d ago` | `clean, average: sold 15,000, 3d ago` |
| 1 or 2 shops sold one | `DEX 6, 7 left` `350K, 2 shops sold 320K-410K`; `71 attack, 0 left` `230K, 1 shop sold 241K` | the same |
| none | `clean, average` `60,000, market -` | the same |
| not checked; hovered and not read | `hover to check` `1.20M, market -`; `could not read` `1.20M, market -` | none |

- **The mark's next step:** where the mark stood, the piece's group is named until that group has a sold value, in every shop, so the player sees that the hover worked and what a listed value is for. **The name is the primary totals and what is left,** as the owner said
  it: `71 attack, 0 left`; `DEX 6, acc 5, 7 left`. A standard stat that the piece lacks is there as 0. Only the clean, average piece is `clean, average`. Stats in short: `attack`, `magic`, `crit`, `crit dmg`, `def`, `acc`, `speed`, `jump`.
- **The second line** is the clean, average group's value, if it has one. An unchecked row does not get it: beside unknown stats it would invite the very comparison the owner warns of.
- **The player's own shop:** the same, with a black percent, and with what shops ask: a group with a listed value alone has its name in the percent's place and `880K, market listed 1.00M, 12d ago`,
  and one with few prices for sale alone says `2 shops list 320K-410K`. At text size 1 the first is cut to `DEX 7, 7 left` `880K, market listed 1.00M`. A clean, average piece with a value has both values below its price, as every item there. An uneven one keeps the second line above, unless both
  values of its own group are known: then these stand there, and the clean, average one is on the page. **A sold row** has the same words in its dark colours and no percent.
- **The row under the mouse keeps its labels** (the owner), so what the hover was good for stands there as soon as the check is made. At text size 1 both lines stay with the mouse 9 or more of the row's 36
  pixels down; higher up the description covers the second (the two values, section 5). The cost to make, right of the description, begins 36 pixels below the mouse: only rows below give way to it.
- **When room is short,** the age goes first, then the row's own price, and the name gets its short form: only the totals that are not the standard ones, and what is left (`DEX 6, 7 left`). It never says less, or two groups
  would look alike. Where both of the own shop's values stand on one line with the name, `sold -` goes before the name. Then the name goes, and the second line wherever two lines do not both fit (above text size 1.32, or under a description). The group's prices and the percent go last. Few prices beside a row have no age; the page has it.
- **Settings:** the name and the mark belong to `show_checks`, the values and the second line to `show_values`, the percent to `show_deals`. None is new. `prices.GroupPrices.beside` leaves out what shops ask in another player's shop, for few prices too.

### 7. The web page
**The item list and the search** have one row for each name. For a piece that needs a hover every price in it is of the clean, average piece, and `clean, average` stands under the name. **The numbers count checked
pieces,** as section 3 gives them, and their shops, over the same 30 days. Rows not checked belong to no group: they are counted apart, in the details.

| | It has a value | 1 or 2 shops | None |
|---|---|---|---|
| "Sold", "Listed" | the value, `5 pieces, 3 shops, newest 12 days ago` | `–`, `2 shops list 320K to 410K` or `1 shop sold 120K` | `–`, `none checked: hover one` |
| "Lowest now" | from its checked pieces alone, 30 days, with its own age from one day on (`seen 29 days ago`) | the same | `–` |
| "7 days" | from its checked pieces of these 7 days | the same | `–` |

A line below the list says that "Sold", "Listed" and "Lowest now" are of 7 days, and of 30 for equipment that takes scrolls.

**An item's details open on that piece everywhere,** also from a row of "Shop open now", which shows its own stats under its name (the owner: "Only upon clicking an item and tweaking the stats"). In the details the player
sets another piece in one of two tables, and everything else there follows. A button `Back to clean, average` goes back to that piece:
1. **"Prices by stats", picking a piece that was seen:** a line for each group with its full name (`DEX 6, Accuracy 5, 7 enhancements left`), Sold, Listed, each a value or the few prices, when last seen, and a button `Show`. Neighbours
   stand beside each other: the enhancements left, most first, then each primary stat; the clean, average line is always first. At most 10 lines: that one, the one shown, then those seen last.
2. **"Or change one number":** a line for each primary stat that the average piece or a checked one has, and for the enhancements left: the average piece's number, the one shown, and two buttons that name the
   next lower and higher number that was seen (`DEX 5`, `DEX 7`). Below each stands the price it leads to, in the list's words, or `none checked: hover one`: of 58 such buttons in the recordings only 19 lead to a seen piece.
   **A limit, for now:** a number never seen cannot be set. It could only say that none was checked, and the page has no number field (the QA plan asks the owner).

| Part of the details | Shows |
|---|---|
| The figures, "The last 30 days" | what is set (`clean, average`, below it `DEX 5, Accuracy 5, 7 enhancements left`), and its Sold, Listed, lowest, highest, pieces and shops. "Seen sold", "Seen listed" and both averages go |
| The line below them | which pieces count. Without a checked price: `No price of a piece with DEX 6, Accuracy 6 and 7 enhancements left was checked in the last 30 days.`, and "–" in all figures: never a mixed price |
| The chart | its three spans as today, with only the pieces of what is set. Its two values are of 30 days and say so: `Sold, 30 days`, `Listed, 30 days` |
| "Listed now"; "Sold in the last 30 days" | as today, with only the pieces of what is set and **all** their stats. The percent compares with what is set |
| "Not checked" | all other lines of these two tables: "12 rows that count for no price, 300K to 4.00M", and the 5 cheapest. The sentence about mixed prices goes for good |

- **What is set stays,** by the item's name; in "Shop open now" by the seller and the slot's number, or by the place on the screen while that is not known, and it goes along when the place gets its number. So alike rows are set apart, and it stays
  through new shops and updates, when the row is folded and opened again, and when LeafPeek shortened the item. Only the button, a new search and a new start of LeafPeek undo it. Two open pages share what is set, as they share the search.
- **"Shop open now":** "Market value" is the sold one of the row's own group, or its few sold prices as in the list, or `no sold one checked`, or `hover to check`; the percent as on the game. In the own shop `no listed one checked` where only sold ones were, and the other way round. **"Newest listings":** each row's group, or `not checked`; nothing in the
  line for sale of a piece that sold while its shop was open, since its sold line has the group.
- **The page stays within the host's limits as today:** its tables are cut until it has at most 18,000 letters and 1,450 entries, to 10 lines in the item opened last and 5 in the others, then 5 in all, then 3 in all.
  "Not checked" has at most 5. **Two steps are new,** since the details hold more: 3 lines in the last, and in the others only `Fold this row and open it again.`; then in every item only `No room to show this item: search for it.`
- **A closed row** holds `Opening…`; one that was clicked before, the line about folding.

### 8. Pieces that are special
| The piece | What happens |
|---|---|
| It takes no scrolls (cosmetic; none of its records is in `equipment.json`) | **priced by its name, as any other item,** with both values, a percent and the own last price: the owner, 2026-12-20, "Hover is only necessary for equips which can be scrolled". 43 and 81 names in the records |
| One of the seven whose number of enhancements the table lacks (none is in the records) | needs a hover; its group is its totals and what is left. Never called clean: no second line, and the list says `–`, `open it for its stats`. Its details open on the piece seen last |
| Blue Moon, a top and an earring: the only name whose records differ in build | the check's Type and numbers say which; else it has no group. List and details as in the line above, each group with its Type. A test on the tables fails when another such name comes with two records of one kind |

**Two parts,** after the hover item (both parts) and the two values. **1a:** sections 1 to 6, and 8 on the game. **1b:** section 7, and 8 on the page. Each is reviewed by itself, and 1a can be merged without 1b: until then the page says of
equipment what it says today.

## Acceptance criteria
Invented shops, area 512 × 400 at (100, 50), scale 1, text size 1. Prices are sold ones where another player's shop shows them. **5, 7 and 8 write their visits with the real store and read them back.** 11 and 12 are part 1b.
1. Work Gloves, clean: Critical Rate 1 at 2,000, 2,200 and 2,400, and Critical Rate 2 at 1.1M, 1.2M and 1.3M, six shops: values 2,200 and 1,200,000. Weapon Def. off by 1 in any of them changes nothing.
2. For each Type of section 2, another total of any primary stat, or another number of enhancements left, makes another group; another total of any other stat does not. One stat line covered: `could not read`, no group.
3. A shop's row without a check changes no value, at any price. Its listing is stored with its price, as before. A database made before this keeps every row, and has no value for equipment until a hover.
4. Replacing the list in the plugin (`monkeypatch`: Accuracy taken from "Hat") regroups stored checks with no write to the database.
5. Two shops: no value; the row says `2 shops sold 320K-410K`, or in the own shop `2 shops list 320K-410K` where they were only for sale, and has no percent. The judged shop's own price is in neither. A check that ended, here or in a later part of its visit, does not count. A price of 29 days ago counts
   for a group and not for an item that needs no hover; one of 31 days ago for neither.
6. Every line of section 6's table, in another's shop and in the own: one line at y 218, two at 210.4 and 224, all from x 339. Each form of the group's name, full where it fits and else short. In the own shop the name also stands beside a listed value, for sale and sold. With the mouse on an
   uneven row 9 pixels down, both lines stay, and the cost to make is right of the description; 8 down, one line. **With no write in between:** a check that is made, changes, ends or is taken over, and two alike rows with other
   checks: name, few prices, value and percent are always of one group.
7. A sold row's check counts as sold for its group and in no listed value. Of two alike rows one is checked: its group's words beside it, `hover to check` beside the other. Then the other, with DEX 6: each has its
   own words and counts in its own group.
8. A checked row that sells in its slot counts as sold at once, also beside an alike row for sale. **Over three visits:** for sale, sold, sold (also where the third did not take the check over and was hovered
   again): one sale, dated by the second, and no listed price. An end in any of them: neither. First seen sold 31 days ago, and again today: none. For sale on page 2: not listed after a visit that saw the item on
   page 1 only, listed again once page 2 is seen. A sold row without a check: `hover to check`, in no value. **The groups and the lines without a check together** hold each line of the page's two tables once.
   For sale, sold, and another for sale at its price in its slot: that one asks for a hover.
9. A cosmetic hat sold in 3 shops has a percent, a value and the own last price, without a hover. Old Gladius: `10 attack, 7 left`, and no second line. Blue Moon's two items never share a value.
10. At text sizes 0.6 to 2.5 nothing passes the area's edges; up to 1.32 the group's prices and the second line are there. Each setting of section 6 takes only its own words away.
11. The page: each cell of section 7's tables, for a name with a value, 2 prices, 1 and none; an item that needs no hover is as before. `Show`, `DEX 7` and `0 left` change figures, chart and listings, and the price
    below a button is the one it leads to. No check: "–", no mixed price. Weapon Def. 150, 151, 154: three lines in that order. 20 groups: 10 lines, the one shown among them. One piece in three visits beside two
    unchecked rows: `1 piece, 1 shop`, and 2 rows "Not checked". Two alike checked rows of "Shop open now" both open on the clean, average piece, and each keeps what is set in it.
12. What is set stays after a new shop, folding and shortening, and when a place gets its slot's number; `Back to clean, average`, a search and a new start undo it. The fullest pages take the steps of section 7, and the host accepts them with
    the fullest overlay and panel. None is sent stale.

## Risks
- **Few values, and an item list full of "–" for equipment** until pieces are checked; shields fewest, since each total of Weapon Def. is a group. The next step would be the estimate, not a looser group.
- **A value can rest on prices of weeks ago.** So each says how old its newest price is.
- **A piece of a shop that nobody opened again,** or that then showed nothing of the item, counts as listed until the look-back ends, though it may be gone. So it is for every item, but here for 30 days.

## For the QA plan (the orchestrator posts it as a comment)
QA plan. Needed: `leafpeek run --overlay`, players' shops with equipment, some of it sold, and your own shop. Not tested: the inventory, and an estimate for pieces nobody else lists.
1. **Hover a piece for sale.** `hover to check` becomes, with the mouse still there, a percent, or what the piece is (`clean, average`, `DEX 6, 7 left`, `71 attack, 0 left`) with the prices of others like it. Is it clear, and not too much?
2. **Hover a sold piece.** Its dark mark goes the same way, and its price counts as sold. An uneven piece also says what a clean, average one goes for, once 3 shops with one were checked.
3. **On the web page** (part 1b), equipment in "Items recorded" is the clean, average piece; many say `none checked: hover one` at first. Open one: `Show` and the buttons `DEX 6` or `0 left` set another piece, and prices, history and
   listings follow. Is it easy to set? Only numbers that were seen can be set: do you want to type any other?
