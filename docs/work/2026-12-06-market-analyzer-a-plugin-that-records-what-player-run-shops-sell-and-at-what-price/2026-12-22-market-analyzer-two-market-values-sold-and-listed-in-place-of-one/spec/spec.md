# Spec: two market values, "sold" and "listed", in place of one

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit 3bf29b5e. Built after two items: a sold row's price ("the sold rows' item") and
the mark on rows that need a hover ("the hover item"). Their labels are taken as given here.

- **Sold value:** what buyers paid for an item, from rows that were sold when scanned, and from sales LeafPeek noticed.
- **Listed value:** what shops ask for it, from rows for sale. This is today's market value without its rule for 10 sales.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: two values, and which one a price is compared with.
- New term: `leafpeek.taxonomy/market-value`.

## Problem

There is one value (`prices.usual`, `MA/prices.py:54`): the middle of what 3 or more shops ask, or of 10 or more noticed sales. LeafPeek noticed 1 sale in the records on this
Mac and 2 on the owner's PC, so in practice it is always the asking price. Rows found already sold are stored, but no price uses them. So a player cannot tell what buyers pay.

## Goals

Each item has both values, each from its own prices, and wherever one is shown its word stands with it. The player's own shop shows both, other shops the sold one (the owner, 2026-12-22).

## Non-goals

- What is recorded, the database, the readers, prices kept apart by server, anything under `leafpeek/platform/`, and what counts as a *new* sale (`MA/visits.py:377`).
- Values for equipment. Its item gives them by price group; both functions below then get only that group's rows.

## Design

### 1. How the values are made

| | Sold | Listed (as today) |
|---|---|---|
| Prices taken | every sold row and noticed sale in the look-back | the rows for sale in each shop's newest visit that had the item |
| One price for each shop | the middle of the different prices it sold at | its lowest |
| The value | the middle of the shops' prices, less joke prices (`prices.middle`) | the same |
| Needed | **3 different shops** | 3 different shops |

As today: the prices of the shop whose rows are judged are left out, and the player's own shop counts for other shops. Joke prices are those below a tenth or above ten times the first middle,
and shops are counted before these are dropped.

**Why 3 shops.** Items that are not equipment and not a name of different items; most of these records are of one day:

| Shops needed | 1 | 2 | **3** | 4 | 5 |
|---|---|---|---|---|---|
| Items with a sold value, shared from a browser (197 items) | 141 | 50 | **22** | 12 | 9 |
| The same, LeafPeek's own capture (102 items) | 39 | 7 | **1** | 0 | 0 |
| A value from so many shops is over 25% off the one from all: 9 items sold in 5 shops or more | 7% | 8% | **3%** | | |

Two shops cannot show which of two very different prices is the odd one; four would halve the items; 10 sales would leave 1. On the owner's PC 205 names, 61 of them equipment, were sold in 3 shops
or more. The third line is thin evidence, but points the same way.

**The look-back is `lookback_days` for both, 7 at the start.** Both values then tell of the same time, and the player can choose up to 30 days. **7, 14 and 30 days give the same counts here:**
the records span 1.2 and 6.1 days. So 7 is kept because it is today's, not because it was measured to be best; the plan has the count for the owner's PC. Today's search for a shorter time with 10 sales goes.

### 2. One sale counts once

One price for each shop settles every case without storing anything new:

| Case | In the records here | Effect on the value |
|---|---|---|
| The same sold row seen at a later visit; several alike in one visit | 3 of 453 different sold rows, all within the hour; 42 | none: the same shop and price |
| A noticed sale that is also a sold row | 0 of 1; that sale was a stock that fell | none. Noticed sales are still needed: a stock that falls leaves no sold row |
| The same item listed and sold again at the same price | none seen | none |
| One shop sold it at several prices | 7 of 440 | the shop's middle price |

**The number of sold rows** on the web page is, for each shop, price and bundle, the most seen in one visit. A noticed sale adds 1 where that shop has no sold row at that price. It can be
too low when a shop sells the same thing twice. How many pieces a sold row held is not shown by the game (`leafpeek/builtin/player_shop.py:490`), so rows are counted, not pieces.

### 3. How good a sold price is

- **It is the price listed when it sold,** which the buyer paid. Joke and lowball trades are real rows; the middle of 3 shops and the joke rule hold them back.
- **When it sold is not known.** A sold row counts for as long as it was seen within the look-back; on the chart it stands where it was first seen in that time.
- **An old sale first scanned today counts as today's,** since nothing tells it from a new one. It is one shop's one price among three.
- **Sold tends to be lower than listed:** a middle ratio of 0.94 over 11 items with 2 shops or more of each. So more rows will read as above the market than today.

### 4. Which value a price is compared with

**The sold one, or the listed one where there is no sold value.** This is one function, `prices.against(sold, listed)`, which returns `sold or listed`. The label's words, the percent, its
colour, the counts of deals and the web page all ask it.

**The owner is being asked what a row in another shop shows without enough sales.** For "only sold, never listed" that line becomes `return sold`: such a row then says `430, market ?` and
has no percent. Tried in the copy. Of 208 rows for sale from a browser, judged by all the records, 29 have a sold value, and 60 have one or the other: the lean doubles the rows that say something.

### 5. On the game

| The row | Another player's shop | The player's own shop |
|---|---|---|
| both known | `-12%` `1,050, market sold 1,190` | `-12%` `1,050`, below it `market sold 1,190, listed 1,300` |
| only listed | `-4%` `430, market listed 450` | `-4%` `430`, below it `market sold ?, listed 450` |
| only sold | `+23%` `640, market sold 520` | `+23%` `640`, below it `market sold 520, listed ?` |
| neither; equipment; a name of different items | `77, market ?` on one line | the same |
| a sold row (dark, no percent) | `880, market sold 1,190` | `880`, below it `market sold 1,190, listed 1,300` |

- **Why "market" stays:** beside a sold row, `880, sold 1,190` reads as this row's own price. `others sold` was drawn too; "market" is as short, and is the word the labels have today, so `market ?`
  and the two earlier items' words stay true. The bare `sold 1,190` is used only beside a row for sale, where text is too large for more.
- **Two lines in the own shop,** as `yours …` has in other shops: on one line both values do not fit at text size 1. In a bundle the lower line ends in `each`.
- **Above text size 1.32** there is one line. First the row's own price gives way, then "market". In the own shop **the percent gives way before one of the two values does**, since the owner
  asked for both. At 150% that shows `sold 1.20M, listed 1.35M`; beside a sold row, and at 200%, only the first known value fits. Beside a sold row the last thing left is its own price.
- **Unchanged:** the colours, the panel's words, the own last price and its line, the marks, descriptions, covered rows, and the "To sell" dialog.

### 6. On the web page

| Place | Shows |
|---|---|
| "Shop open now", another's shop | one column "Market value", with `sold in 5 shops` or `listed by 4 shops` under it. The owner's "only sold" holds here too; opening the row shows both |
| "Shop open now", the own shop | two columns, "Market, sold" and "Market, listed"; `too few prices yet` where one is missing. The hover item's notes go in the first |
| The line below that table | adds "The percent compares with the sold value, or with the listed one where too few were seen sold." |
| "Items recorded" | "Sold" and "Listed" are now the two values, each with its count under it, such as `9 rows`. "Usual price" goes |
| An item in full | "Sold" and "Listed" with what they rest on, then as today "Your last price", "Lowest now", "Highest now"; "Average sold", "Average listed", "Rows sold", "Rows listed" |
| Its chart | the sold rows as points, once each; lines "Sold" and "Listed" in place of "Usual" |
| Who lists it now | "Against usual" becomes "Against sold" or "Against listed", whichever was used, and "Against market" with neither |

"Rows listed" no longer counts sold rows. Outside "Shop open now" the page looks back 7 days and leaves no shop out, as today.

### 7. Everything else

- **The verdict on a scrolled piece, and `leafpeek price`,** use the listed value for scrolls, as they do now in practice. They work out what making a piece costs today, and one buys from rows
  for sale. The clean price is from listings too (`prices.low`). A missing listed value stays missing; a sold one never fills in. The command prints what it prints now.
- **Settings keep their names, defaults and limits,** so nothing a player set is lost. `show_values` is the row's price and the market values; `show_deals` is the percent; `lookback_days` holds for
  both values. Only their descriptions change.
- **Equipment has neither value.** On the game it says `1.20M, market ?`, as today. On the page its "~" usual price goes, since it mixed clean and scrolled pieces: "–", with `depends on its stats`.
  Its lowest and highest price, averages, counts and chart stay. A name of different items has none beside a row, and both with a warning in its page's figures, as today.

## Acceptance criteria

Area 512 × 400 at (100, 50), scale 1, text size 1. Opal: sold 1,190 and listed 1,300, own last price 1,100, 3 days ago; Garnet: listed 450; Topaz: sold 520; Diamond: sold 1.20M, listed 1.35M.
1 to 7 were tried in a copy outside the repository; 8 to 11 were not.

1. Shop A with the same sold row in three visits (four alike in the last) and shop B with one: no sold value. A noticed sale by B adds none. One by C gives 900 from 800, 900 and 1,000, "sold in 3 shops".
2. Without shop C: none. A fourth shop at 90,000 leaves 900. After 8 days: none. Shop A at 800 and 1,200 counts as 1,000. Sold rows never make a listed value, nor rows for sale a sold one.
3. Another's shop: every line of section 5's table. `+23%` stands at (339, 218), and `1,050, market sold 1,190` above `yours 1,100, 3d ago`. Rows Opal 1,050, Topaz 640, Garnet 430 and a sold
   Opal at 10: "1 good deal, 1 bad deal on screen".
4. The own shop, every line too: `-12%` and `1,050` at y 210.4, `market sold 1,190, listed 1,300` at (339, 224). Bundle of 200 for 90,000: `450 each`, `market sold ?, listed 450 each`.
5. With `against` returning only `sold`: Garnet at 430 says `430, market ?`, with no percent; in the own shop `market sold ?, listed 450`.
6. Diamond at 1,050,000 in the own shop: at 1.33 percent and `sold 1.20M, listed 1.35M`; at 1.5 the latter alone; at 2 percent and `sold 1.20M`. In another's at 1.5: `market sold 1.20M`.
7. No label beside a sold row begins with "sold". Nothing passes the area's edges at sizes 0.6 to 2.5. `show_values` off: the percent and the own price stay. `show_deals` off: the values stay.
8. The page: every line of section 6's table, for an item with both values, one and none, and for equipment.
9. A verdict and `leafpeek price` give the same with and without sold rows and with 10 noticed sales. With only sold prices for a scroll, its price is missing.
10. A settings file made before is read with every value kept. A database made before gives sold values at once, with no table or column added.
11. An open shop works out each item's values once, until the next write or for a minute.

## Risks

- **The percent changes when the third shop's sale is seen,** since it then compares with another value. The word beside it changes with it.
- **More of the own shop's chat is covered,** as each row has two lines. Under the "To sell" dialog the known limit stays (`docs/design.md`, "The same in the player's own shop").
- **Not tried on the running game,** nor drawn with Windows' own text.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, another player's shop and your own, with items that are no equipment. Not tested: equipment's values, which come later.

1. **Open another player's shop.** Rows say `market sold` with a price, `market listed` where too few were seen sold, or `market ?`. Is it clear which is which, also beside a sold row?
2. **Open your own shop.** Below each row's price stand both values, or "?" for one that is missing. Is that readable, and not too much?
3. **On the web page,** open an item from "Items recorded". Both values stand there with the number of shops, and sold rows are on the chart. Your settings are as you left them.
