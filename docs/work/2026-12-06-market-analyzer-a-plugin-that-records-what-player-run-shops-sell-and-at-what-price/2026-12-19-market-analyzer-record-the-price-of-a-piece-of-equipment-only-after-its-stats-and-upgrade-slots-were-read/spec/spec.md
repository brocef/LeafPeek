# Spec: a price of equipment counts only for pieces with the same primary stats and enhancements left

`MA` stands for `leafpeek/plugins/market_analyzer`. This replaces the spec of 2026-12-19, which stays in Git; its reader part (`equipment_numbers`, `verdict.misfit`) is built. It is built after
three items whose specs are taken as given: a sold row's price, the mark on rows that need a hover ("the hover item"), and the values "sold" and "listed" ("the two values").

- **Check:** LeafPeek read a piece's stats and enhancements left under the mouse and tied them to one row (the hover item).
- **Price group:** the item, the total of each of its primary stats, and the enhancements left. **Primary stat:** one on the plugin's list. All others are secondary.
- **Clean:** every enhancement is left. **Average:** every primary stat is the item's standard one, whatever the secondary ones are. **Uneven:** not both.

## Capability changes
- Changed: `plugins/market-analyzer` (equipment gets market values by price group; sold pieces can be checked) and `tools/price` (its clean price).
- New term: `price-group`. Changed terms: `equipment-check` (a sold row can have one) and `market-value` (one for each group).

## Problem
A shop row shows only a name, and pieces of one name differ in price by up to 26 times for one stat point (the comment of 2026-12-22 with real prices). So equipment has no market value on the game,
and one mixed from all its rows would be wrong. The hover item stores what a hover read, but no price uses it yet.

## Goals
- A price of a scrollable piece counts only after its stats and enhancements were read, and only for pieces of the same price group.
- The player sees what the hover was good for: the group's value, or its few prices with their number, and beside an uneven piece what a clean, average one goes for.

## Non-goals
- Working out a scrolled piece's base stat (dropped by the owner), a search for one exact piece, any use of an item's level or requirements, the readers, and `leafpeek/platform/`.
- An estimate where a group has no price, and the inventory (`2026-12-21-…-shows-two-values-…` keeps both); the own last price for equipment (`2026-12-19-…-remember-the-last-price-…`).

## Design
### 1. Every price is recorded; only checked ones count
The item's title says that a price is *recorded* only after a hover. **Decided: every row is still recorded with its price, as today, and only which prices *count* changes.**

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

- **Still with the owner:** Accuracy on gloves and Evasion on shoes. Each kind has its own line, so either is one word on one line.
- **An entry for a single item** replaces its kind's line. There is none today; the real prices showed no need.
- **A stat the piece does not have is 0,** so a primary stat where the standard has none makes a group of its own.
- **Nothing of a group is stored.** It is worked out from the stored stats each time, so a changed list regroups everything already read, with no new hover.

### 3. Which prices count for a group
| | Counts |
|---|---|
| Listed | a check of a row for sale that has not ended. An end in any visit of that seller counts, as in the hover item |
| Sold | a check of a sold row (section 4), unless a newer hover replaced it |

The rest is as for every item (the two values, section 1): one price for each shop, 3 different shops, the look-back, the shop itself left out, joke prices dropped. Noticed sales (`Store.sales`) have no
stats and are left out; nothing is lost, since a sold piece leaves a sold row.

- **Two alike rows whose checks fall in different groups:** each check counts in its own. Beside the rows nothing says which is which, so they show `market ?`.
- **A name of two items** (only Blue Moon, a top and an earring): the check's Type and numbers say which. If they do not, it has no group.

### 4. A sold piece can be checked too
**The specs before this one, and the last comment, say that a sold piece can no longer be hovered. The recordings show that it can:** the game opens the description over a sold row too (Pansy Earrings,
Silver Black Stealer and others in the owner's pictures). With sold rows allowed, the same pictures tie 20 pieces, not 13, and no tie is lost. This matters: of 116 sold pieces in the records on this
Mac, 1 had been seen for sale before.

- **A hover over a sold row makes a check,** by the hover item's rules. For the tie a sold row is a row like any other, so two rows of one name beside each other stay "not certain".
- **A checked row that sells keeps its check,** now as sold, if the shop showed just one row of that item and price. Otherwise the check ends, as the hover item has it. In a later visit the same holds.
- **The mark `hover to check` stands beside sold rows too,** in the sold rows' dark colours, so that they stay told apart. In the records 122 more rows get it, beside 556 for sale. `show_checks` turns it off.
- **Stored:** `checks` gets the column `sold`. A sold row's check does not end when the row leaves the list, since the price stays true.

### 5. How often a group reaches a value: almost never
Of 77 different pieces hovered over shops in the recordings, 32 were clean and average, 20 clean with another primary stat, and 25 scrolled. Of 13 names hovered more than once, 11 had no two pieces in
one group. So only the clean, average group can be expected to fill. Worked out from that share (0.42) and the number of shops for each name:

| Names that would have a value | Names | 3 shops or more, mixed | Every row hovered | Every second row hovered |
|---|---|---|---|---|
| Listed, from a browser (1.2 days) | 163 | 31 | 6 | 1 |
| Listed, own capture (6.1 days) | 112 | 10 | 1 | 0 |
| Sold, both records | 86 | 6 | 1 | 0 |

- **1 or 2 prices are the usual case:** with every row hovered, about half the names have that many in the clean, average group. They are shown as what they are, never as a market value or a percent.
- **The owner's PC** has more: 61 names of equipment were sold in 3 shops or more. How many groups that gives is not known; the plan has the count.
- **Shields** are thinnest, since each total of Weapon Def. is a group: at +1 the price was 1.1 times the average one's, at +5 7.7 times. Joining totals would need a rule the owner did not give, so groups
  stay exact and neighbours stand beside each other on the page. On the game the neighbour is the clean, average one. Shields are 18 of 678 rows in the records.

### 6. On the game
| A checked piece | Words, first line | Second line, if uneven |
|---|---|---|
| its group has a value | `-12%` `880K, market listed 1.00M` | `clean, average one listed 15,000` |
| 1 or 2 shops have a price | `clean, DEX 6` `350K, 2 shops list 320K-410K`; `1 shop sold 230K` | the same |
| none | `clean, average` `60,000, market ?` | the same |
| not checked | `hover to check` `1.20M, market ?`, as the hover item has it | none |

- **The mark's next step:** where the mark stood, the piece's group is named until there is a percent, so the player sees that the hover worked: `clean, average`; `clean, DEX 6` (the one primary stat that is
  not standard); `clean, uneven` (several); `0 of 7 left` (scrolled); `5 left` (number not known). Short names: `attack`, `magic`, `crit`, `crit dmg`, `def`, `acc`, `speed`, `jump`.
- **Which price is shown and compared** is decided by `prices.shown` and `prices.against`, for the few prices too, so the owner's open answers there hold here.
- **The second line** is the clean, average group's value, if it has one. An unchecked row does not get it: beside unknown stats it would invite the very comparison the owner warns of.
- **The player's own shop:** the same, with a black percent. A clean, average piece with a value has both values below its price, as every item there. An uneven one keeps the second line above, unless both
  values of its own group are known: then these stand there, and the clean, average one is on the page. **A sold row** has the same words in its dark colours and no percent.
- **When room is short,** the row's own price goes first, then the group's name, then "one", then the second line (above text size 1.32). The group's prices and the percent go last.
- **Settings:** the name and the mark belong to `show_checks`, the values and the second line to `show_values`, the percent to `show_deals`. None is new.

### 7. The verdict on a scrolled piece, and `leafpeek price`
Their clean price is `prices.low` today: the lowest quarter of the mixed listings. **Now it is the clean, average group's listed value.** Without one, `prices.low` stays, but leaves out rows known to be uneven:
dropping it would leave about 1 and 6 names with a clean price, where 10 and 31 have one today. The words tell which it was: `(clean 980k)`, or `(clean about 980k)` and, on the panel and in the command,
"from listings whose stats were not read".

### 8. The web page
| Place | Shows |
|---|---|
| "Shop open now" | "Market value" from the row's group. With few prices `–` and `2 shops list 320K to 410K`; not checked: `hover to check`. The percent as on the game |
| An item in full | a new table, **"Prices by stats"**: a line for each group with its full name (`DEX 6, Accuracy 5, 7 left`), Sold, Listed, each a value or the few prices with their number, and when last seen |
| Its figures "Sold" and "Listed" | those of the clean, average group, and say so |
| "Items recorded" | the same two values, with `clean, average` under them; `–` with `depends on its stats` without one |
| Who lists it now, "Newest listings" | each row's group, or `not checked`. The percent compares with the row's own group |
| Its chart | all prices as points, as today, with a line below: "Points of all pieces, whatever their stats." |

**The table's order** puts neighbours beside each other: the enhancements left, most first, then each primary stat; the clean, average line is always first. At most 15 lines: that one, the group of the
row that was opened, then those seen last. Under it stands what does not count: "12 rows were not checked, at 300K to 4.00M."

**What this does of the item of 2026-12-21:** both its values, for shop rows, on the game and on the page, wherever the piece's group has prices. **Left for it:** an estimate where it has none (the cost to make
is one way), and the inventory.

### 9. Pieces that are special
| The piece | What happens |
|---|---|
| Its name was read, but not its stats | `could not read` (the hover item). Recorded, counts nowhere |
| It takes no scrolls (cosmetic; none of its records is in `equipment.json`) | **priced by its name, as any other item,** with both values and a percent: the owner, 2026-12-20, "Hover is only necessary for equips which can be scrolled". 43 and 81 names in the records |
| One of the seven whose number of enhancements the table lacks | needs a hover; its group is its totals and what is left. Never called clean, so it has no second line |
| Its kind has no line on the list | cannot happen today, and a test says so if a table update brings one. Then it has no group and counts nowhere |

## Two parts
**Part 1, what the owner sees soonest:** sections 1 to 4, 6 and 9, and "Shop open now" of section 8. It needs the hover item's part 1 and the two values. **Part 2:** the rest of section 8, section 7, and a
sold row that takes its check over from an earlier visit. It needs the hover item's part 2.

## Acceptance criteria
Invented shops, area 512 × 400 at (100, 50), scale 1, text size 1. Prices are listed ones; percents and words are the lean's of the two values. 11 to 13 are part 2.

1. Work Gloves, clean: Critical Rate 1 at 2,000, 2,200 and 2,400, and Critical Rate 2 at 1.1M, 1.2M and 1.3M, six shops: values 2,200 and 1,200,000. Weapon Def. off by 1 in any of them changes nothing.
2. For each Type of section 2, another total of any primary stat, or another number of enhancements left, makes another group; another total of any other stat does not.
3. A shop's row without a check changes no value, at any price. Its listing is stored with its price, as before this change.
4. Replacing the list in the plugin (`monkeypatch`: Accuracy added to "Gloves") regroups stored checks with no write to the database.
5. Two shops: no value; the row says `2 shops list 320K-410K` and has no percent. The judged shop's own price is in neither. A check that ended, here or in a later part of its visit, does not count.
6. Every line of section 6's table, in another's shop and in the own. The first row's one line is at y 218, two are at 210.4 and 224, all from x 339. Each form of the group's name.
7. A hover over a sold row, after two pictures: its mark goes and `checks` has it with `sold` 1. A sold and an unsold row of one name beside each other: the right one, or none, at all 36 heights.
8. A checked single row that sells: the sold row has no mark and its price counts as sold for the group. With a second row of that item and price: the check ends and the mark is there.
9. A cosmetic hat listed by 3 shops has a percent and a value, without a hover. Old Gladius: `7 left`, and no second line. Blue Moon's two items never share a value.
10. At text sizes 0.6 to 2.5 nothing passes the area's edges; up to 1.32 the group's prices and the second line are there. Each setting of section 6 takes only its own words away.
11. The verdict and `leafpeek price` use 1,000,000 with 3 checked clean, average listings at that price beside unchecked ones at 100,000; without the 3, today's figure, with "about". A row known to be
    uneven never changes it.
12. The page: each line of section 8's table; a shield with Weapon Def. 150, 151 and 154 has three lines in that order; 20 groups give 15 lines, with the opened row's among them.
13. A row for sale that was checked, seen sold in a later visit: checked, as sold, with no new hover.
14. (Part 1.) A database made before this keeps every row, and equipment has no value until something is hovered.

## Risks
- **Few values.** Most hovers bring a name and one or two prices at first. If that is too little, the next step is the estimate, not a looser group.
- **More marks and more words** beside a shop, sold rows included. The owner judges it at qa.
- **A sold piece's description** was seen in other players' shops only, not in the own one. Two alike rows never in one picture count as one, so a sale could be put into the wrong one's group.
- **The share 0.42** comes from 77 pieces the owner chose to hover, so it may be off for shops as a whole.

## For the QA plan (the orchestrator posts it as a comment)
QA plan. Needed: `leafpeek run --overlay`, players' shops with equipment, some of it sold, and your own shop. Not tested: the inventory, and an estimate for pieces nobody else lists.

1. **Hover a piece for sale.** `hover to check` becomes a percent, or what the piece is (`clean, average`, `clean, DEX 6`, `0 of 7 left`) with the prices of others like it. Is it clear, and not too much?
2. **Hover a sold piece.** Its dark mark goes the same way. Do you want sold pieces marked at all?
3. **An uneven piece** also says what a clean, average one goes for, once 3 shops with one were checked.
4. **On the web page,** open an item of equipment: "Prices by stats" has a line for each kind of piece seen. Prices of pieces never hovered are still there, as "not checked".
