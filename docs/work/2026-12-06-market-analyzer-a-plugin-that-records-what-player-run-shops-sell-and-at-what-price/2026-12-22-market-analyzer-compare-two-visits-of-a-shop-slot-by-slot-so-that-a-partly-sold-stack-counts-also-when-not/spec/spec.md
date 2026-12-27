# Spec

## Capability changes

Changed: `plugins/market-analyzer`. The sales between two visits of a shop are found by the places of its rows, and only what surely sold counts.

## Problem

`visits.compare` knows rows by what they show. It counts an item's drop when as many of its rows at that price were seen as before. Two faults follow:

- **Made-up sales.** Two visits that each missed another row of the item, or a shop that the seller set up anew, look like sales.
- **Missed sales.** Nothing counts when a visit did not page to every stack of the item.

Measured with made-up evenings, on the two rules alone and not on the plugin (the scripts are on the Windows computer; the tests of criterion 7 replace them). 1,440 evenings each, shops with 5, 10 and 16 rows, with and without second stacks, four ways of looking at the pages. "Made up" is what a rule counted beyond the true sales of an item, in items:

| Between two visits, with a chance of 15% | True sales | Today: made up | found | New: made up | found |
|---|---|---|---|---|---|
| nothing else | 359,012 | 20,272 in 220 evenings | 52% | 0 | 64% |
| a row is put up at the end | 410,292 | 21,091 in 284 | 49% | 354 in 14 | 59% |
| the same rows with other counts | 513,250 | 440,284 in 1,242 | 59% | 27,568 in 280 | 53% |
| the same, in another order | 512,080 | 379,517 in 1,238 | 59% | 3,688 in 49 | 52% |
| half of the rows are others | 448,853 | 254,690 in 1,142 | 52% | 16,510 in 176 | 53% |

In half of the evenings the seller also took out a row now and then (a chance of 4% at each look).

## Goals

- A sale that is not certain is not counted.
- A stack sold from counts when its place was seen in both visits, whatever else was not.
- Records from before the slots keep their sales, and a visit can still be compared with one.

## Non-goals

- Telling a restocked shop that shows the same rows, in the same order, none with a higher count, from one that sold. Nothing seen differs.
- Sales hidden by a new price: the row is taken out and put up at the end.
- Counting old records again. Their pictures are gone.
- The checks of equipment (`later.py`), which compare lists by a rule of their own: there the fewest changes decide, since the question is which piece a row is. Here the least that sold decides.

## Design

### The rule

A shop's list changes in three ways: a row is sold from, a row is taken out and those below it move up, and a row is put up at the end. In an open shop nothing is put up.

- **A way** is one explanation of the later list by the earlier one: which rows were taken out, with all others in their order, each showing the same item, price and bundle with a count that is no higher; a sold row stays sold. A row that was not read, then or now, fits everything.
- **What sold for certain** of an item at a price is the least that any way gives it. A row that disappeared counts nothing.
- **A list's end and its pages** are often not known. Then each length and number of pages that fits what was seen is tried.
- **No middle page is taken to exist** when the first and the last page were seen and nothing said that there is one, as `stocking.Listed` has it. When one of the two visits knew of three pages, the other can have them too.
- **Ways with one row more taken out** than the fewest needed are tried as well, since taking out one row is ordinary. More of them only lose true sales: the limits 0, 1 and 2 made up nothing in 4,320 evenings each, and found 66%, 64% and 61%. 1 is chosen: before the number of pages was shared between the two visits, 0 made up more (325 against 285).
- **When rows must have been put up,** only ways in which none was taken out count: the list grew at its end. Where rows were put up and taken out, or a count rose, the seller set the shop up anew, and nothing is counted.

It is a module of its own, `slot_sales.py`, without the database and without drawing.

### What a visit says of a place

- **The last count** that two pictures in a row showed. The comparison goes from the last sight of one visit to the last sight of the next, so what sells during a visit is in the difference to the visit before, and each sale falls into exactly one difference. The request supposed that the first count of a visit is needed too. It is needed only where a visit counts sales itself (below).
- **A count that only one picture showed** is not known, and its row fits any count. Today one misread low count does no harm, since the listings keep every count that was read; by places it would be a sale.
- **A count read before the own shop opened** is not known either (`Visit.opens`): it can be old.
- **A last page whose number is not certain** (`7?`) is the last page all the same, and is compared as that.

### The own shop's parts

A part ends when two pictures show a change at the top, and the next part takes over what the places showed. So the part that ends already holds the new counts, and the sale would fall between the two.

- **The part that ends keeps what its places showed before that change;** the next one has it. `Checks.before` does so now for rows that sold out, not for a count that fell.
- **The first part since the opening** counts what it sees sold itself (`Watched`, `Listed`). It counts all of that, and the next part is compared with its last counts. The rows listed 0 times and `Visit.counted` then have no work left in the comparison; the rows stay for the player's last price.

### Which rule applies

By places where both visits have slots stored; else `compare` as today. A visit of an older LeafPeek has slots whose last counts one picture showed: they are taken as known, as they are the best there is, and only once for each shop.

An item's old price (`was`) comes from `compare` as before.

### What is needed of `store.py`

Written against main; to be built once `store-two-writers` is merged.

1. **`previous`** gives the earlier visit's places too: slot, certain, item, price, bundle, count, sold, and its number of pages. All are stored.
2. **`count` in `slots` is null** where it is not known. The column allows it, and no question of `store.py` reads it.
3. **`_shared`** of that branch compares with `compare(rows, visit.rows)` and corrects with `_as_of` by the stock in the listings. Both have to go by the places as well, or an evening's sums are made by two rules. How is to be settled with that branch's author.

## Acceptance criteria

1. The three cases of the request ("Added 2026-12-26") count no sale but the true 14 of the third.
2. A stack sold from 100 to 75 in its place counts 25, also when another page was not seen in one visit.
3. With the rows above it taken out, a stack that moved up counts no sale. Where a taken-out row can be told from the rows that stayed, the sales of those count.
4. A list that grew at its end counts its sales; one with rows put up and taken out, or with a higher count, counts none.
5. One misread picture counts no sale, whatever it shows.
6. Over the own shop's parts and a restart, each sale counts once: played evenings through the plugin, with a true sum for each item, never have more than true where nothing was set up anew.
7. The evenings of the table, played through the plugin, make up no more than the table says and find no fewer.
8. A visit without slots is compared as today, in both directions. Opening an old database changes no stored sale.
9. Writing a visit takes no more than 20 ms longer with 18 rows whose pages are not known.
10. The cut recordings `own-shop-1` to `own-shop-8` count no sale.

## Risks

- **The table is of made-up shops.** How often sellers set up a shop anew, take out rows or have second stacks is a guess in it.
- **A restocked shop** that looks sold from still counts (row 3 of the table).
- **Fewer true sales are found in some shops:** with only the first page ever in sight and in shops set up anew, where part of what is found now is chance.
- **The time:** the lengths and pages that are not known multiply. The measurement compares two lists some hundred times; the plugin has to stop early.
- **Prices change:** the sums of sold items fall where false sales were counted, in new records alone.
