# Spec: two market values, "sold" and "listed", in place of one

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit 3bf29b5e, and for the labels of 41f54125 (`origin/hovered-row-labels`). Built after a sold row's price, the marks on
rows that need a hover, with their part on the web page ("the hover item"), and the hovered row that keeps its values. Their labels are taken as given here.

The **sold value** is what buyers paid, from rows sold when scanned and sales LeafPeek noticed. The **listed value** is what shops ask, from rows for sale: today's value without its rule for 10 sales.

## Capability changes

Changed: `leafpeek.capabilities/plugins/market-analyzer`: two values, and which one a price is compared with. New term: `leafpeek.taxonomy/market-value`.

## Problem

There is one value (`prices.usual`, `MA/prices.py:54`): the middle of what 3 or more shops ask, or of 10 or more noticed sales. LeafPeek noticed 1 sale in the records on this Mac and 2 on the
owner's PC, so it is always the asking price. Rows found already sold are stored, but no price uses them.

## Goals

Each item has both values, each from its own prices and always with its word. The player's own shop shows both, other shops the sold one (the owner, 2026-12-22).

## Non-goals

- What is recorded, the database, the readers, prices kept apart by server, anything under `leafpeek/platform/`, and what counts as a *new* sale (`MA/visits.py:377`).
- Values for equipment. Its item (`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-…`) gives them by price group, by handing the calculation only that group's rows. A noticed sale
  has no stats and no visit (`Store.sales`), so that item leaves such sales out, or stores more.

## Design

### 1. How the values are made

| | Sold | Listed |
|---|---|---|
| Prices taken | every sold row and noticed sale in the look-back | the rows for sale in each shop's newest visit that had the item, **sold or not** |
| One price for each shop | the middle of the different prices it sold at | its lowest |
| The value | the middle of the shops' prices, less joke prices (`prices.middle`) | the same |
| Needed | **3 different shops** | 3 different shops |

- **As today:** the shop whose rows are judged is left out, the player's own shop counts for others, and two characters of one seller are two shops. Joke prices are those below a tenth or above
  ten times the first middle; shops are counted before these are dropped. **In the code** `sold_from` and `listed_from` take rows, `values` reads the store once for both, and the page hands over its rows.
- **A shop that sold out has no listed price.** Today `_newest_by_shop` (`MA/prices.py:45`) leaves out the sold rows first. So a shop with an item for sale on Monday and only sold rows of it on
  Tuesday still counts with Monday's price. Now the newest visit is found first, then its rows for sale. "Lowest now", "Highest now", who lists it now and the verdict's clean piece (`prices.low`) follow.
- **Measured on copies of both records,** over 7 and over 30 days: of 63 values (20 of items, 43 of equipment names) **none changes and none goes**, nor does any of 569 lowest prices. That says
  little, since only 1 of 127 sellers and 5 of 51 were seen more than once.
- **Within one shop each different price counts once.** Weighing by rows was measured: 4 of 291 shops' items sold at several prices, and neither a shop's price nor any of the 23 values differs. So
  the simpler rule stays. Its weak side: 40 rows at 1,000 and one at 5,000 make 3,000, and two shops that each also sold one at 1 meso pull a value from about 1,000 to 500.5.
- **Why 3 shops.** With 1, 2, **3**, 4 or 5 shops needed, 141, 50, **22**, 12 or 9 of 197 items have a sold value in the records from a browser, and 39, 7, **1**, 0 or 0 of 102 in LeafPeek's own capture
  (without equipment and names of different items). Two shops cannot show which price is the odd one; four would halve the items. On the owner's PC 205 names, 61 of them equipment, reach 3 shops.
- **The look-back is `lookback_days` for both,** 7 at the start as today: the records (1.2 and 6.1 days) are too short to measure a better one. The plan has it counted on the owner's PC.

### 2. One sale counts once

- **In the value** one price for each shop settles it, with nothing new stored: a sold row seen again at a later visit (3 of 453), several alike in one visit (42), and a noticed sale that is also a
  sold row all give the same shop and price. Noticed sales are still needed: a stack that falls leaves no sold row.
- **"Seen sold"** on the web page counts what LeafPeek saw, not rows or pieces, which the records cannot tell. For each shop and price for one it is the most sold rows in one visit or the number of
  noticed sales, whichever is larger. A noticed sale is one, however many pieces went. So a stack of 10 seen at 6, at 2 and then sold out counts 3, and a sold bundle of 200 counts 1. A row sold,
  listed again at the same price and sold again counts 1, or 2 where both sales were noticed. The number never falls when a stack sells out.
- **"Average sold"** takes each shop's different prices once, since the game does not show how many pieces a sold row held (`leafpeek/builtin/player_shop.py:490`). **"Seen listed" and "Average listed"**
  do the same with rows for sale, once however many visits saw them, since they stand beside the other two.

### 3. How good a sold price is

- **It is the price listed when it sold,** which the buyer paid. When is not known: a sold row counts while it was seen within the look-back, an old sale first scanned today as today's.
- **The sold value is a low figure by its nature:** what sells was priced low. Of the 29 rows for sale with a sold value in the records, 9 read as bad deals and none as good.

### 4. What is shown where, and what a price is compared with (answered by the owner)

Two questions were open when this was written, and a first build took the sold value, or the listed one where too few were seen sold, for both. The owner has answered them:

- **What another player's shop shows** (22 December 2026): "we should show two market values for items: bid and ask, when opening your own shop and only show bid when browsing other shops". Bid is the sold value, ask the
  listed one. So another player's shop never shows a listed value, nor few prices that shops ask.
- **What the percent compares with** (23 December 2026): "Sale price or "-" if not enough sales data". So the percent, its colour and the deals compare with the sold value alone, on the game and on the page.

What follows, decided by the orchestrator on 23 December 2026:

- **`-` stands where the percent would be,** in black on white. A mark (`hover to check`, `could not read`) and the name of a price group keep that place, since they say more. Sold rows have no percent and so no `-`.
  It is the first label to give way where room is short.
- **The name of a checked piece's price group stands there in the player's own shop too,** and first on a sold row, wherever no sold value is known. Else nothing would say what the listed value is for.
- **`-` also stands for a market value that is not known,** where `?` stood, so that one sign means one thing. The web page keeps its own dash, `–`.
- **What a scrolled piece costs to make** still comes from rows for sale (section 7).

Fewer rows have a percent so: of 208 rows for sale from a browser 60 had a value of either kind, and 29 a sold one.

### 5. On the game

| The row | Another player's shop | The player's own shop |
|---|---|---|
| both known | `-12%` `1,050, market sold 1,190` | `-12%` `1,050`, below it `market sold 1,190, listed 1,300` |
| only listed | `-` `430, market -` | `-` `430`, below it `market sold -, listed 450` |
| only sold | `+23%` `640, market sold 520` | `+23%` `640`, below it `market sold 520, listed -` |
| neither; a name of different items | `-` `77, market -` on one line | the same |
| equipment, for sale or sold | `hover to check` `1.20M, market -` on one line | the same |
| the same once checked, only listed | `clean, average` `12,000, market -` on one line | `clean, average` `12,000`, below it `market sold -, listed 15,000, 3d ago` |
| a sold row (dark, no percent) | `880, market sold 1,190` | `880`, below it `market sold 1,190, listed 1,300` |

- **Why "market" stays:** beside a sold row, `880, sold 1,190` reads as this row's own price. The bare `sold 1,190` is used only beside a row for sale, where text is too large for more.
- **Two lines in the own shop,** since its price and both values do not fit on one at text size 1. In a bundle the lower one ends in `each`. Where it is too short, "market" goes: `sold 12,000, listed 13,500`.
  Beside a sold row "market" must stay, so the sold value moves up into the free room: `11,000, market sold 12,000`, below it `market listed 13,500`.
- **So both values stay up to text size 1.32,** for every price tried (to 99.9M, single and in bundles). **Wherever the two lines do not both fit, there is one line, at any
  text size:** above 1.32, where the row's height has no room for two, or where a description covers one of them.
  - Beside a row for sale the own price gives way, then "market", then **the percent before one of the two values,** since the owner asked for both. From 1,190 on, both stay up to 1.35 to 1.71, by their length.
  - Beside a sold row two known values from 1,190 on stay up to 1.35 at most, then the sold one. The last thing left is the row's own price.
- **The row under the mouse** mostly keeps its labels, since the description begins 23 interface pixels below the mouse. At text size 1 both lines stay with the mouse 9 or more of the row's 36 pixels
  down; from 3 to 8 there is one line with both values; from 0 to 2, as in the rows below, the percent alone, and beside a sold row nothing. At 1.32 these are 13, 6 to 12 and 0 to 5.
- **The marks of equipment** (`hover to check`, `could not read`) stand first in their row. Of 5,250 names none has both a mark and a market value, so no mark meets two lines. Nothing here counts alike rows.
- **Unchanged:** colours, the panel's words, the own last price, covered rows, the "To sell" dialog and its known limit.

### 6. On the web page

| Place | Shows |
|---|---|
| "Shop open now", another's shop | one column "Market value", the sold one, with `sold in 3 shops, last seen 6 days ago` under it, or `–` and `too few seen sold`. Opening the row shows both |
| "Shop open now", the own shop | two columns, "Market, sold" and "Market, listed"; `too few seen sold` or `too few prices yet` where one is missing. The hover item's stats stay where it puts them |
| The line below that table | adds "The percent compares with the sold value; it is “–” where too few were seen sold." |
| "Items recorded" | "Sold" and "Listed" are now the two values, each with its count under it, such as `seen sold 9 times`. "Usual price" goes |
| An item in full | "Sold" and "Listed" with what they rest on, the sold one's age too, then as today "Your last price", "Lowest now", "Highest now"; "Average sold", "Average listed", "Seen sold", "Seen listed" |
| Its chart | the sold rows as points, once for each shop and price, where first seen in that time; lines "Sold" and "Listed" in place of "Usual" |
| Who lists it now | "Against usual" becomes "Against sold", with `–` where there is no sold value |

The age is that of the newest sold row or sale behind the value; below one day it says `last seen today`. Outside "Shop open now" the page looks back 7 days and leaves no shop out, as today.

### 7. Everything else

- **The verdict on a scrolled piece, and `leafpeek price`,** use the listed value for scrolls, as now in practice, and `prices.low` for the clean piece, since one buys from rows for sale. A sold value never
  fills in for a missing one, and section 4 does not change them.
- **Settings keep their names, defaults and limits,** so nothing a player set is lost. Only their descriptions change. `lookback_days` holds for both values.
- **Equipment has neither value,** until its own item. On the game it says `1.20M, market -`. On the page its "~" usual price goes, since it mixed clean and scrolled pieces: "–", with
  `depends on its stats`. 32 of 265 names (browser) and 11 of 172 (own capture) have one today. Its other figures and its chart
  stay. A name of different items has no value beside a row, and both with a warning in its page's figures, as today.

## Acceptance criteria

Area 512 × 400 at (100, 50), scale 1, text size 1. Opal: sold 1,190 and listed 1,300, own last price 1,100, 3 days ago; Garnet: listed 450; Topaz: sold 520; Diamond: sold 1.20M, listed 1.35M.
Tried in a copy outside the repository, on the newest code: 1 to 7, 12, 11 on the game, and 8's counts.

1. Shop A with the same sold row in three visits (four alike in the last) and shop B with one: no sold value. A noticed sale by B adds none. One by C gives 900 from 800, 900 and 1,000, "sold in 3 shops".
2. Without shop C: none. A fourth shop at 90,000 leaves 900. After 8 days: none. Shop A at 800 and 1,200 counts as 1,000. Sold rows never make a listed value, nor rows for sale a sold one.
   Four shops ask 500, 900, 1,000 and 1,100: listed 950. The first is seen again with only its sold row: 1,000, and "Lowest now" is 900. A shop that sold one at 1,000 and asks 1,200 counts with 1,200.
3. Another's shop: every line of section 5's table. `+23%` stands at (339, 218), `1,050, market sold 1,190` above `yours 1,100, 3d ago`. With a sold Opal at 10 too: "1 good deal, 1 bad deal".
4. The own shop, every line too: `-12%` and `1,050` at y 210.4, `market sold 1,190, listed 1,300` at (339, 224). Bundle of 200 for 90,000: `450 each`, `market sold -, listed 450 each`.
5. On the game and in "Shop open now", in another's shop and the own: Opal `-12%`, Topaz `+23%`, Garnet and Ruby the sign and no deal, with the listed value in the own shop alone. The sign is black on white, takes no other label's room, and
   stands neither on a sold row nor beside a mark or a price group's name. A checked piece without a sold value has that name in both shops, for sale and sold.
6. Diamond at 1,050,000 in the own shop: at 1.33 percent and `sold 1.20M, listed 1.35M`; at 1.5 the latter alone; at 2 percent and `sold 1.20M`. In another's at 1.5: `market sold 1.20M`.
   With 12,000 and 13,500, a sold row at 11,000 in the own shop: at 1.3 the two lines of section 5, as a bundle also at 1.2, with `each`; at 1.33 `market sold 12,000`. Both values at every size to 1.32.
7. No label beside a sold row begins with "sold". Nothing passes the area's edges at sizes 0.6 to 2.5. `show_values` off: the percent and the own price stay. `show_deals` off: the values stay, and the sign goes.
8. The page: every line of section 6's table, for an item with both values, one and none, and for equipment. "Seen sold" is 1, 2 and 3 as a stack of 10 falls to 6, to 2 and sells out, and section 2's for a
   bundle and a row listed again. A row for sale in three visits: "Seen listed" 1.
9. A verdict and `leafpeek price` give the same with sold rows of further shops, and with 10 noticed sales. With only sold prices for a scroll, its price is missing.
10. An older settings file keeps every value. A database made by the code just before this item has the same tables and columns once opened; the oldest gets only what earlier items add. Both give sold values.
11. On the game, `Store.listings` and `Store.sales` are each called once for each item of an open shop, until the next write or for a minute. On the page, once for each line and for an item in full.
12. The mouse on the second of three Opals in the own shop, at all 36 heights, at sizes 1 and 1.32, for sale and sold: what section 5 says for the row and the one below; the row above keeps both lines.

## Risks

- **An old sold value is what counts, however fresh the listed one is,** as the owner chose "sold". Three shops sold at 500 six days ago and ten ask 1,000 now: a row at 900 says `+80%`, today `-10%`. The page tells the age.
- **A visit that saw only an item's sold row,** with another for sale further down the list, leaves that shop out of the listed value until it is seen again.
- **Most rows have `-` at first,** until 3 shops were seen with the item sold. More of the own shop's chat is covered, by two lines a row. It was not tried on the running game, nor drawn with Windows' own text.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, another player's shop and your own, with items that are no equipment. Not tested: equipment's values, which come later.

1. **Open another player's shop.** Rows say a percent and `market sold` with a price, or `-` and `market -` where too few were seen sold. Is that clear? More prices are red, since what sells was priced low.
2. **Open your own shop.** Below each row's price stand both values, or "-" for one that is missing. Is that readable, and not too much?
3. **On the web page,** open an item from "Items recorded". Both values stand there with the number of shops, and sold rows are on the chart. Equipment loses its "~" price, a mix of clean and scrolled.
