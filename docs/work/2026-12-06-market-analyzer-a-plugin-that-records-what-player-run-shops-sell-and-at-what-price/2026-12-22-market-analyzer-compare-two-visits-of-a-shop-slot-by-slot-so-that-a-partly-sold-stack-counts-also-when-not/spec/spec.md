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

The columns "New" are of the first version of the rule; the mends below cost it less than one point of the true sales. "Made up" is summed over an evening here, so a missed sale can hide one that was made up; the pairs below are counted one by one. In half of the evenings the seller also took out a row now and then (a chance of 4% at each look).

## Goals

- A sale that is not certain is not counted.
- A stack sold from counts when its place was seen in both visits, whatever else was not.
- Records from before the slots keep their sales, and a visit can still be compared with one.

## Non-goals

- Telling a restocked shop that shows the same rows, in the same order, none with a higher count, from one that sold. Nothing seen differs.
- A place that two visits saw and one between them did not. Each visit is compared with the one before it, so such a sale is lost for good. Comparing with older visits too would find it, and is an item of its own if it is wanted.
- Sales hidden by a new price: the row is taken out and put up at the end.
- Counting old records again. Their pictures are gone.
- The checks of equipment (`later.py`), which compare lists by a rule of their own: there the fewest changes decide, since the question is which piece a row is. Here the least that sold decides.

## Design

### The rule

A shop's list changes in three ways: a row is sold from, a row is taken out and those below it move up, and a row is put up at the end. In an open shop nothing is put up.

- **A way** is one explanation of the later list by the earlier one: which rows were taken out, with all others in their order, each showing the same item, price and bundle with a count that is no higher; a sold row stays sold. A row that was not read, then or now, fits everything.
- **What sold for certain** of an item at a price is the least that any way gives it. A row that disappeared counts nothing.
- **A list's end and its pages** are often not known. Then each length and number of pages that fits what was seen is tried.
- **While neither visit knows the number of pages, two and three are tried.** `stocking.Listed` takes a middle page that nobody saw not to exist. That holds for a shop followed while it is stocked; here it made up sales, when a row taken out brought a page's rows into sight that nobody had known of.
- **Ways with one row more taken out** than the fewest needed are tried as well, since taking out one row is ordinary. With two more, about 2 points fewer of the true sales are found, and the one made-up pair of the table's last row is gone.
- **Throwing stars sell whole.** Another number of them is another stack, and a sold stack is one item, as in `visits._sold_from`.
- **When rows must have been put up,** only ways in which none was taken out count: the list grew at its end. Where rows were put up and taken out, or a count rose, the seller set the shop up anew, and nothing is counted.

It is a module of its own, `slot_sales.py`, without the database and without drawing.

Measured pair by pair, 20,000 made-up pairs each, 1 to 18 rows, many of them alike, 4% of the rows not read, all or some pages in sight:

| Rows taken out between the two sights | Pairs with a made-up sale | True sales found | With a middle page taken not to exist |
|---|---|---|---|
| none | 0 | 66.6% | 0 pairs, 66.7% |
| one | 0 | 62.6% | 30 pairs, 62.3% |
| two | 1 | 58.1% | 34 pairs, 57.5% |

### What a visit says of a place

- **The last row that two pictures in a row showed alike:** item, price, count and sold mark together. What one picture alone showed after it is left out, and the place keeps what it had: a sale seen once and never again is lost, and a misread one is not counted. The comparison goes from the last sight of one visit to the last sight of the next, so what sells during a visit is in the difference to the visit before, and each sale falls into exactly one difference. The request supposed that the first count of a visit is needed too. It is needed only where a visit counts sales itself (below).
- **A row that only ever one picture showed** counts as not read, so it fits everything. Today one misread low count does no harm, since the listings keep every count that was read; by places it would be a sale. (Changed 2026-12-27: its item and price were to count, but a misread item would then make the whole shop look set up anew.)
- **A count read before the own shop opened** is not known either (`Visit.opens`): it can be old.
- **While the scroll bar is not read,** a picture counts for no place: the page can have been turned, and two pages can look alike.
- **A change that a row taken out explains too** (the last changed place of a page and all after it show what the one below each could show now) makes the later pages not known until they are looked at again, nor how many rows the last one has. Where a page that this visit did not see can lie right after the changed one, any row can have moved up from it. Else a stack that moved up would stand there too, and its old place would pass for sold from.
- **A sale can go again with its row.** A record is worked out anew at each write, from the last sight. When a row goes later in the same visit, so that nobody can tell where the stack stands, a sale that was stored is taken out of the record. Keeping it was built and dropped: a false sale, which the next look at the other page
  puts right now, then stayed for good. An item of its own.
- **A last page whose number is not certain** (`7?`) is the last page all the same, and is compared as that.

### The own shop's parts

A part ends when two pictures show a change at the top, and the next part takes over what the places showed. So the part that ends already holds the new counts, and the sale would fall between the two.

- **The part that ends keeps what its places showed before that change;** the next one has it (`Checks.hold`).
- **The first part since the opening** counts what it sees sold itself (`Watched`, `Listed`). It counts all of that, and the next part is compared with its last counts. Whole stacks are the exception: `Watched` leaves them to the next part, whose record needs the sold row beside the sale (`Store._stacks_sold`). So the first part keeps such a place as it was before it sold.
- **A part begun by a change otherwise** (`compared` is False: a row was taken out) is compared by places all the same, since a row that moved up is one of the ways.
- **The price of that:** where stacks are alike, or the page right after is not surely known, a true sale near the end of a page puts the later pages in doubt too, though no row was taken out. What sold on them counts once they are looked at again, and is lost if they are not.
- **The other way round:** a full page that can be the one it was with every row moved up tells that a row went from a page before it. The pages before are then not known until they are seen again.
- **A page surely read only after a later one** has nothing in its own visit to be compared with. It is compared with the visit before in the same way, and the later pages are not known, in that comparison alone, where a row can have gone in between. Rows that are the only ones of their kind and stand where they stood have not moved.
- **13 rows are 12 once one is taken out,** and the second page is the last. Where a full last page can be one that was seen between the others until then, only its rows count, as the last page of a list whose length nobody knows.
- **A risk that stays:** a visit that ends with an old first page and a second one first seen after a row went keeps both, and the next visit can take the stack that moved up for sold from. Mostly that was so before this change too, but not always: in another player's shop of 18 rows of which the sixth went, 55 are counted now and none were before.
  Nothing in such a visit differs from an ordinary one, which also sees the first page first. The only mend is not to count at the first page's last place then. Tried, it cost 1 to 7 of 100 true sales in every kind of shop, so it was left.
- **Not told from sales:** two rows gone at once (14 rows to 12, 13 to 11), one gone from a list that looks like 19 rows, and one covered row among seven alike.
- **After a row was taken out** a place that did not read is not known in the next part: what stood there can have moved. And a part that ends says nothing of the number of pages when the list has become one page since.
- **Where a LeafPeek takes over another's sum** since the opening, a place that it saw only while the shop was stocked says nothing: what is gone from it can be in that sum.
- **Rows after the length that a part began with** were put up since, where that length is known, and are no rows of the part before.
- The rows listed 0 times and `Visit.counted` stay as they are where `compare` still decides.

### Which rule applies

By places where both visits have them. `compare` decides only against a record that an older LeafPeek wrote without places. Where one of two new records has none, since the scroll bar never read or no two pictures agreed, nothing is counted: `compare` would count from the listings, which keep a row's first count, what the places had counted already. So a new record needs a mark that says it is one. A finished record without places is passed over: the next visit is compared with the one before it, or what sold until then would be lost. A visit of an older LeafPeek has slots whose last counts one picture showed: they are taken as known, as they are the best there is, and only once for each shop.

An item's old price (`was`) comes from `compare` as before.

### What is needed of `store.py`

As built on 2026-12-27, on main with `store-two-writers` and its follow-up in it.

1. **A table `places`**: of each visit the number of pages, and of each place its number, item, price, bundle, count (null where it is not known), whether it is sold, and whether it is a stack that sells whole. `slots` stays as it is, since it holds what one picture alone showed, which the page and the checks need.
2. **That a visit has a row there is the mark** that its sales go by places. It was to be a column on `visits`. A table needs no change of an old one, and an older LeafPeek leaves it alone.
3. **`previous`** gives the earlier visit's rows, places and mark together (`Record`), and `_compared_with` passes over a record without places, never from one opening of the own shop to another.
4. **`_shared`** compared with `compare(rows, visit.rows)`. One function takes its place (`visits.sold_since`), which gets both records and chooses by "Which rule applies". The rest can stay: each record's sum since the opening is then one of least amounts, and the largest of several such sums is still certain.
5. **`_as_of`** takes away what another record saw sold after this visit read its rows. Taking away too little lets the next visit find the rest once more, so here the least is the wrong side. The most that can have sold is worked out over the same ways. That is taken away (`slot_sales.most_sold`). Where the one sight cannot have become the other, the other record says nothing. (Changed 2026-12-27: an item whose least and most differ was to say nothing at all. Taking away the most is as safe and loses less.)

A place that only one of two LeafPeeks saw for certain makes no sale of the other's record. The mark, `_shared` and `_as_of` were agreed with the session on the Mac on 2026-12-27; the two changes above came while building.

## Acceptance criteria

1. The three cases of the request ("Added 2026-12-26") count no sale but the true 14 of the third.
2. A stack sold from 100 to 75 in its place counts 25, also when another page was not seen in one visit.
3. With the rows above it taken out, a stack that moved up counts no sale. Where a taken-out row can be told from the rows that stayed, the sales of those count.
4. A list that grew at its end counts its sales; one with rows put up and taken out, or with a higher count, counts none.
5. One misread picture counts no sale, whether its count, its sold mark or its item is wrong, and loses none that two pictures showed.
6. Over the own shop's parts, a visit joined again within 60 seconds, a restart, and a crash between two writes, each sale counts once: played evenings through the plugin, with a true sum for each item, never have more than true where nothing was set up anew.
7. In made-up pairs of sights, with 1 to 18 rows and at most one taken out, no pair counts more of an item than was sold. The evenings of the table, played through the plugin, make up no more than the table says.
8. A record of an older LeafPeek without places is compared as today. Two new records of which one has no places count nothing, and a visit after such a one is compared with the record before it. Opening an old database changes no stored sale.
9. Writing a visit takes no more than 20 ms longer with 18 rows whose pages are not known.
10. The recordings `own-shop-1-opened-empty` to `own-shop-8-open-row-covered` count no sale. They are in the owner's data folder on the Windows computer, so the test is skipped elsewhere.
11. A row taken out of a middle page that nobody saw makes no sale of a stack that comes in sight with it.
12. A sold stack of throwing stars counts once, also in the first part since the opening; another number of them counts nothing.
13. Two LeafPeeks on one database store a sale by places once, in every order of writing that `tests/test_market_two_writers.py` plays.
14. Where the other LeafPeek alone saw a stack's count fall, at a place that is not certain here, the sale counts once: neither this visit nor the next one finds it again.

## Risks

Found by the review of 2026-12-27 and left as they are:

- **An older LeafPeek that writes between new ones** can count a sale on a later page of the own shop twice: it compares with the listing, which keeps a stack's first count. New ones cannot prevent it.
- **Two LeafPeeks of which neither saw the shop's opening,** or in another player's shop, are compared with one earlier record and find the same sales. So a visit leaves out what the other has counted in a visit at the same time (`Store._without_others`). Such a record is not what the visit is compared with as well (`Store._before_it`), or the sale would go from both. It can still go wrong: in 800 played evenings of ours 5 count too much (27 before this change), but in another player's shop, in evenings played by the session on the Mac, 28 against 29 before, so no better there. It costs true sales that only one of the two saw. What the record has stored already is not kept for that reason alone: a false sale then stayed.
- **The place at the end of the first page** counts no sale while the page after it was never seen: the row can have gone, and the one after it moved up.
- **In a shop of 13 or more rows** whose last page mostly shows rows like those of the first one, the middle page is known at no visit, since `ShopSlots` takes the last page for another list. Sales there are missed. It is an item of its own.

From before:

- **The table is of made-up shops.** How often sellers set up a shop anew, take out rows or have second stacks is a guess in it.
- **Two or more rows taken out** between two visits can still make up a sale, mostly in shops with many alike rows and pages that were not seen.
- **Pages seen at different times** can make a list that never was, when a row was taken out between them. The reviewer's played evenings made up 131 items so, in 2 of 600 evenings; those looked at were shops of one item alone.
- **A restocked shop** that looks sold from still counts (row 3 of the table).
- **Fewer true sales are found in some shops:** with only the first page ever in sight and in shops set up anew, where part of what is found now is chance.
- **The time** is small: 0.1 ms for most pairs, 2.3 ms for the worst of 60,000.
- **Prices change:** the sums of sold items fall where false sales were counted, in new records alone.
