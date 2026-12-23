# Spec: two market values, "sold" and "listed", in place of one

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit 3bf29b5e. Built after two items: a sold row's price ("the sold rows' item") and
the mark on rows that need a hover ("the hover item"). Their labels are taken as given here.

The **sold value** is what buyers paid for an item, from rows that were sold when scanned and from sales LeafPeek noticed. The **listed value** is what shops ask for it, from rows for sale:
today's market value without its rule for 10 sales.

## Capability changes

Changed: `leafpeek.capabilities/plugins/market-analyzer`: two values, and which one a price is compared with. New term: `leafpeek.taxonomy/market-value`.

## Problem

There is one value (`prices.usual`, `MA/prices.py:54`): the middle of what 3 or more shops ask, or of 10 or more noticed sales. LeafPeek noticed 1 sale in the records on this Mac and 2 on the
owner's PC, so it is always the asking price. Rows found already sold are stored, but no price uses them.

## Goals

Each item has both values, each from its own prices and always with its word. The player's own shop shows both, other shops the sold one (the owner, 2026-12-22).

## Non-goals

- What is recorded, the database, the readers, prices kept apart by server, anything under `leafpeek/platform/`, and what counts as a *new* sale (`MA/visits.py:377`).
- Values for equipment. Its item (`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-…`) gives them by price group, by handing the calculation only that group's rows.
  A noticed sale has no stats and no visit (`Store.sales`), so it fits no group: that item leaves such sales out, or stores more.

## Design

### 1. How the values are made

| | Sold | Listed (as today) |
|---|---|---|
| Prices taken | every sold row and noticed sale in the look-back | the rows for sale in each shop's newest visit that had the item |
| One price for each shop | the middle of the different prices it sold at | its lowest |
| The value | the middle of the shops' prices, less joke prices (`prices.middle`) | the same |
| Needed | **3 different shops** | 3 different shops |

- **As today:** the shop whose rows are judged is left out, the player's own shop counts for others, and two characters of one seller are two shops. Joke prices are those below a tenth or above
  ten times the first middle; shops are counted before these are dropped.
- **In the code** `sold_from` and `listed_from` take rows. `values` reads the store once and gives both; the page hands over the rows it has read anyway.
- **Within one shop each different price counts once.** Weighing by rows was measured: 4 of 291 shops' items sold at several prices, and neither a shop's price nor any of the 23 values differs. So
  the simpler rule stays. Its weak side: 40 rows at 1,000 and one at 5,000 make 3,000, and two shops that each also sold one at 1 meso pull a value from about 1,000 to 500.5.

**Why 3 shops.** Items that are not equipment and not a name of different items; most of these records are of one day:

| Shops needed | 1 | 2 | **3** | 4 | 5 |
|---|---|---|---|---|---|
| Items with a sold value, shared from a browser (197 items) | 141 | 50 | **22** | 12 | 9 |
| The same, LeafPeek's own capture (102 items) | 39 | 7 | **1** | 0 | 0 |

Two shops cannot show which of two prices is the odd one; four would halve the items. On the owner's PC 205 names, 61 of them equipment, reach 3 shops. **The look-back is `lookback_days` for both,**
7 at the start as today: the records (1.2 and 6.1 days) are too short to measure a better one. The plan has the count for the owner's PC.

### 2. One sale counts once

- **In the value** one price for each shop settles it, with nothing new stored: a sold row seen again at a later visit (3 of 453), several alike in one visit (42), and a noticed sale that is also a
  sold row all give the same shop and price. Noticed sales are still needed: a stack that falls leaves no sold row.
- **"Rows sold"** on the web page is, for each shop and price for one, the most sold rows seen in one visit or the number of noticed sales, whichever is larger. So when a stack that was seen falling
  sells out, the count does not fall and no sale counts twice. It can be too low.
- **"Average sold"** takes each shop's different prices once, since the game does not show how many pieces a sold row held (`leafpeek/builtin/player_shop.py:490`). **"Rows listed" and "Average
  listed"** stay as today, a row counted at each visit that saw it, but without sold rows.

### 3. How good a sold price is

- **It is the price listed when it sold,** which the buyer paid. When is not known: a sold row counts while it was seen within the look-back, an old sale first scanned today as today's.
- **The sold value is a low figure by its nature:** what sells was priced low. Of the 29 rows for sale with a sold value in the records, 9 read as bad deals and none as good.

### 4. Two choices, each one line of code

The owner may still answer both, independently; until then the lean is built. It gives 60 of 208 rows for sale from a browser a value; the sold value alone 29.

| | `prices.shown`: the value beside a row in another player's shop | `prices.against`: what the percent, its colour and the deals compare with |
|---|---|---|
| The lean | `sold or listed` | `sold or listed` |
| The other answer | `sold`: never the listed one | `listed`: always |
| Then, by section 5's rows | only listed: `-4%` `430, market ?` | both known: `-19%`; only sold: no percent |
| Texts that change | on the page `too few seen sold` for `too few prices yet`; the description of `show_values` | the page's line below the table; the descriptions of `show_deals`, `good_deal_percent` and `bad_deal_percent` |
| Tests that change | the lines "only listed" of criteria 3 and 8 | the percents and deals of criteria 3, 4, 6 and 8 |

Either also changes its sentence in the README, `docs/design.md`, the release notes and the capability. **The other tests hold under all four combinations** once their helpers make both values at
one price: in the copy the same 58 of 579 cases need a change under each. **With the first answer alone a percent stands beside `market ?`,** made from a value not shown.

### 5. On the game

| The row | Another player's shop | The player's own shop |
|---|---|---|
| both known | `-12%` `1,050, market sold 1,190` | `-12%` `1,050`, below it `market sold 1,190, listed 1,300` |
| only listed | `-4%` `430, market listed 450` | `-4%` `430`, below it `market sold ?, listed 450` |
| only sold | `+23%` `640, market sold 520` | `+23%` `640`, below it `market sold 520, listed ?` |
| neither; equipment; a name of different items | `77, market ?` on one line | the same |
| a sold row (dark, no percent) | `880, market sold 1,190` | `880`, below it `market sold 1,190, listed 1,300` |

- **Why "market" stays:** beside a sold row, `880, sold 1,190` reads as this row's own price. The bare `sold 1,190` is used only beside a row for sale, where text is too large for more.
- **Two lines in the own shop,** since both values do not fit on one at text size 1. In a bundle the lower one ends in `each`. Where it is too short, "market" goes: `sold 12,000, listed 13,500`.
  Beside a sold row "market" must stay, so the sold value moves up into the free room: `11,000, market sold 12,000`, below it `market listed 13,500`.
- **So both values stay up to text size 1.32,** for every price tried (to 99.9M, single and in bundles). Above it only one line fits the row's height:
  - Beside a row for sale the own price gives way, then "market", then **the percent before one of the two values,** since the owner asked for both. From 1,190 on, both stay up to 1.35 to 1.71, by their length.
  - Beside a sold row two known values from 1,190 on stay up to 1.35 at most, then the sold one. The last thing left is the row's own price.
- **Unchanged:** colours, the panel's words, the own last price, the marks, descriptions, covered rows, the "To sell" dialog and its known limit.

### 6. On the web page

| Place | Shows |
|---|---|
| "Shop open now", another's shop | one column "Market value", from `prices.shown`, with `sold in 3 shops, last seen 6 days ago` or `listed by 4 shops` under it. Opening the row shows both |
| "Shop open now", the own shop | two columns, "Market, sold" and "Market, listed"; `too few prices yet` where one is missing. The hover item's notes go in the first |
| The line below that table | adds "The percent compares with the sold value, or with the listed one where too few were seen sold." |
| "Items recorded" | "Sold" and "Listed" are now the two values, each with its count under it, such as `9 rows`. "Usual price" goes |
| An item in full | "Sold" and "Listed" with what they rest on, the sold one's age too, then as today "Your last price", "Lowest now", "Highest now"; "Average sold", "Average listed", "Rows sold", "Rows listed" |
| Its chart | the sold rows as points, once for each shop and price, where first seen in that time; lines "Sold" and "Listed" in place of "Usual" |
| Who lists it now | "Against usual" becomes "Against sold" or "Against listed", whichever was used, and "Against market" with neither |

The age is that of the newest sold row or sale behind the value; below one day it says `last seen today`. Outside "Shop open now" the page looks back 7 days and leaves no shop out, as today.

### 7. Everything else

- **The verdict on a scrolled piece, and `leafpeek price`,** use the listed value for scrolls, as now in practice, since one buys from rows for sale. A sold value never fills in for a missing one.
- **Settings keep their names, defaults and limits,** so nothing a player set is lost. Only their descriptions change. `lookback_days` holds for both values.
- **Equipment has neither value,** until its own item. On the game it says `1.20M, market ?`, as today. On the page its "~" usual price goes, since it mixed clean and scrolled pieces: "–", with
  `depends on its stats`. 32 of 265 names (browser) and 11 of 172 (own capture) have one today. Its other figures and its chart stay.
- **A name of different items** has no value beside a row, and both with a warning in its page's figures, as today.

## Acceptance criteria

Area 512 × 400 at (100, 50), scale 1, text size 1. Opal: sold 1,190 and listed 1,300, own last price 1,100, 3 days ago; Garnet: listed 450; Topaz: sold 520; Diamond: sold 1.20M, listed 1.35M.
Percents and words are the lean's. Tried in a copy outside the repository: 1 to 7, and of 8 the count of sold rows.

1. Shop A with the same sold row in three visits (four alike in the last) and shop B with one: no sold value. A noticed sale by B adds none. One by C gives 900 from 800, 900 and 1,000, "sold in 3 shops".
2. Without shop C: none. A fourth shop at 90,000 leaves 900. After 8 days: none. Shop A at 800 and 1,200 counts as 1,000. Sold rows never make a listed value, nor rows for sale a sold one.
3. Another's shop: every line of section 5's table. `+23%` stands at (339, 218), `1,050, market sold 1,190` above `yours 1,100, 3d ago`. With a sold Opal at 10 too: "1 good deal, 1 bad deal".
4. The own shop, every line too: `-12%` and `1,050` at y 210.4, `market sold 1,190, listed 1,300` at (339, 224). Bundle of 200 for 90,000: `450 each`, `market sold ?, listed 450 each`.
5. Each other answer of section 4, by `monkeypatch`: `shown` gives Garnet `-4%` `430, market ?`; `against` gives Opal `-19%`, Topaz no percent, and "1 good deal, 0 bad deals". The own shop's words stay.
6. Diamond at 1,050,000 in the own shop: at 1.33 percent and `sold 1.20M, listed 1.35M`; at 1.5 the latter alone; at 2 percent and `sold 1.20M`. In another's at 1.5: `market sold 1.20M`.
   With 12,000 and 13,500, a sold row at 11,000 in the own shop: at 1.3 the two lines of section 5, as a bundle also at 1.2, with `each`; at 1.33 `market sold 12,000`. Both values at every size to 1.32.
7. No label beside a sold row begins with "sold". Nothing passes the area's edges at sizes 0.6 to 2.5. `show_values` off: the percent and the own price stay. `show_deals` off: the values stay.
8. The page: every line of section 6's table, for an item with both values, one and none, and for equipment. Two falls of one stack and then its sold row: 3 rows sold, never fewer.
9. A verdict and `leafpeek price` give the same with and without sold rows and with 10 noticed sales. With only sold prices for a scroll, its price is missing.
10. A settings file made before is read with every value kept. A database made before gives sold values at once, with no table or column added.
11. An open shop works out each item's two values once, until the next write or for a minute, and each line or item in full on the page reads its rows once.

## Risks

- **An old sold value goes before a fresh listed one,** as the owner chose "sold". Three shops sold at 500 six days ago and ten ask 1,000 now: a row at 900 says `+80%`, today `-10%`. The page tells the age.
- **When the third shop's sale is seen,** percent and word change. More of the own shop's chat is covered, by two lines a row. It was not tried on the running game, nor drawn with Windows' own text.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, another player's shop and your own, with items that are no equipment. Not tested: equipment's values, which come later.

1. **Open another player's shop.** Rows say `market sold` with a price, `market listed` where too few were seen sold, or `market ?`. Is it clear which is which, also beside a sold row?
   More prices are red than before, since what sells was priced low.
2. **Open your own shop.** Below each row's price stand both values, or "?" for one that is missing. Is that readable, and not too much?
3. **On the web page,** open an item from "Items recorded". Both values stand there with the number of shops, and sold rows are on the chart. Equipment no longer
   has a price with "~": it mixed clean and scrolled pieces, and gets its own values later. Your settings are as you left them.
