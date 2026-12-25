# Spec: a check past the first page is carried only between visits that count the pages alike

`MA` stands for `leafpeek/plugins/market_analyzer`. Lines are those of commit 741b14f4.

- **Check:** the stats and enhancements left of a piece, read under the mouse and kept for its slot.
- **Slot:** the number of a row in the shop, from 1. A page has six.
- **Place:** where the scroll bar's thumb stands, from 0 at the first page to 186 at the last.
- **To ask:** a row asks when it says `hover to check`.

## Capability changes

None. `plugins/market-analyzer` promises that a piece is not asked for again in a later visit, and that stays. No new term.

## Problem

- `ShopSlots._count` (`leafpeek/helpers/shop_slots.py:129`) takes the fewest pages that fit the places seen. Place 93 is page 2 of 3, page 3 of 5 and page 4 of 7. So page 3 of a shop of five is numbered 7 to 12, and those numbers count as certain.
- **Between visits:** `later.origins` (`MA/later.py:129`) compares slots by number. Played: the first visit sees pages 1 and 3 of five and hovers slot 14, which is stored as 8. The next sees pages 1 and 2. Slot 8 gets the check of slot 14, where both hold the same item at the same price.
  It happens the other way round too.
- **Within a visit:** when page 2 then shows that there are five pages, `Checks.see` (`MA/checks.py:199`) takes the shop for another list, and every check past the first page loses its slot. No check is wrong then, but the row asks again.
- In a shop of three pages no other place can ever be seen, so nothing in a picture proves that there are three.

## Goals

- No check goes to a slot because two visits counted the pages differently.
- Shops that keep three pages or fewer, or four, ask no more than before.
- A visit that finds more pages keeps its checks at their places.

## Non-goals

- `ShopSlots` and the numbers it shows. The Debugger shows the same ones.
- Which sale is which piece's (`sold.py`), which goes by the stored numbers as before.

## Design

### 1. The number of pages is stored with the visit

A new column `pages` in the table `visits`, null while not known. With it a stored number says what it is worth: slot 8 counted with three pages. It is added as `own` was (`ADDED`). An older LeafPeek names the columns it writes, so it still works with the database.

### 2. Between visits: only where both count alike

Past the first page, a check of an earlier visit is carried by its number only where both visits count the same number of pages. Else only the first page is compared, and the earlier visit speaks against every row past it: nobody can say which rows it saw.

- While the shop's number of pages is not known now, as for two pages, all is as before.
- **A visit stored without the number,** by an older LeafPeek, and with certain numbers past the first page, agrees with no other. Its pieces past the first page ask once more.
- What the open visit itself showed before (`Checks.sights`) carries its number of pages too.

### 3. Within a visit: more pages than thought

The checks and rows stay at their places where the new number is higher and every place seen between the ends is a page of so many too. Their numbers then follow from the new number of pages. Place 93 stays with five pages. It does not with four, which is another list.

### 4. What was compared

Made-up shops, 60 a line, each visited on five days, with alike rows rare, common and every row. "Larger number": where the two numbers differ and one fits the other's places, both visits are also compared under the larger one, and the fewest changes decide.

| Shops | | Today | Count alike (chosen) | Larger number |
|---|---|---|---|---|
| 5 pages, alike rows common | ask | 1,526 | 1,417 | 1,270 |
| | wrong | 31 | 3 | 3 |
| 7 pages, every row alike | ask | 827 | 501 | 330 |
| | wrong | 190 | 95 | 125 |
| 7 pages, alike rows rare | ask | 1,164 | 587 | 263 |
| | wrong | 9 | 0 | 6 |

**Decided: the smaller rule.** It has the fewest wrong checks and the least code. It costs hovers only where a shop goes from three pages to four or back between two visits: of about 10,800 rows hovered before, 211 ask in place of 114. A rule that
leaves three and four pages alone costs none of these, but gave up to 47 more wrong checks a line in shops that go between four and five pages, or have any number up to seven (120 shops a line). In shops that keep their number of pages up to four, not one row differs.

### 5. What was measured with the rule as built

100 shops for each of 81 lines: nine kinds of size, alike rows rare, common or every row, and changes between visits, changes while open, or visits that end early. Beside them 81 lines with a hidden bar, unread names, or all at once. Wrong checks rose in none of the 162 lines.
Each row below adds up nine lines.

| Pages | Rows hovered before | Ask, before | Ask, now | Wrong, before | Wrong, now |
|---|---|---|---|---|---|
| 1, 2, 3, 4 or 6, and staying so | 296,188 | 16,903 | 16,903 | 6,180 | 6,180 |
| 3 to 4 | 60,034 | 3,640 | 3,824 | 1,193 | 1,182 |
| 5 | 53,555 | 9,925 | 7,277 | 918 | 599 |
| 7 | 49,441 | 14,443 | 11,074 | 758 | 415 |
| 1 to 7 | 60,373 | 5,363 | 4,523 | 1,087 | 982 |

Fewer rows ask with five and seven pages because of section 3. In the made-up shops with every row alike most wrong checks are of pieces swapped between two visits, which no visit can see.

## Acceptance criteria

1. The played shop above: with pages 1 and 3 seen first, and 1, 2 and 3 seen a day later, no row past the first page has a check, and the first page's has. The same with the visits the other way round.
2. Two visits that count alike keep the check, also where both count too few.
3. Hovered on page 3 of five, counted as page 2 of 3, and then page 2 seen in the same visit: the check holds, and is stored as slot 14.
4. From three pages to four in an open shop: the checks past the first page have no slot, as before.
5. A visit stored without its number gives the checks of its first page only.
6. An older database gets the column. LeafPeek of commit 741b14f4 opens the new database and writes into it.
7. In made-up shops of 1 to 7 pages, with sales, removals, pieces put up, visits that end early, a hidden bar and unread names, wrong checks rise in no line, and shops that keep up to four pages ask no more.

## Risks

- **A shop that goes from three pages to four or back** asks again past its first page, once.
- **Two visits that both count too few** agree, so their slots match, but pages that lie apart count as neighbours. Where a piece is taken out, the row that moves up from an unseen page can look like one of the next page seen.
- **A last page at `7?`** beside a middle page of the earlier visit: where both show alike rows in the same places, the check goes to the last page, as before. A rule against it took away at most 16 wrong checks a line, and made shops of two and three pages ask more. Not built.
- **Prices sold** go by the stored numbers, which can still be too low.
