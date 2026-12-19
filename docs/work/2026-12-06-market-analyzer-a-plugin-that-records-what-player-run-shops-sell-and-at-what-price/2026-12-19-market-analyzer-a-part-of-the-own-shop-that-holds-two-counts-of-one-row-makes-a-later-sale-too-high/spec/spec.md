# Spec: one row of the player's own shop is one row, whatever counts a part saw of it

Status: accepted on 2026-12-19 with all four decisions as advised. One rule was added while it was planned ("Amended while it was planned"). The figures below were measured before that, with trial
copies of `visits.py` outside the repository; those of the code as built are in the first implement round.

## Capability changes

- **Changed: `plugins/market-analyzer`.** A part of the player's own shop lists a row once, at the count it had when the part first saw it. The sales of such a row are no longer
  counted too high, and more real sales are recorded. The gaps that speak of "every count seen within a part" and of a row taken out are corrected.

## Problem

The player's own shop is cut into parts while it is open, and each part is compared with the one before.

When the scroll bar is not read, the rows that two pictures in a row show are added to the part (`visits.py:254` and `:256`). `Visit.add` (`:192`) knows a row by everything it
shows, its count included. So a row that fell from 4 to 3 becomes a second row beside the first.

`compare` (`:323`) adds up the stock of all rows of an item. Two things go wrong:

- **Too many.** When both parts hold two counts, each part's stock is too high by a different amount, and the difference is counted as sold.
- **Too few.** When only the earlier part holds two counts, it seems to have more rows than the later one, and the test in `:339` skips the item. This is far more common.

### The smallest shop that shows it

One row, in a list too short to scroll. Each look is two pictures alike.

| Look | Count | Bar | Part 1 holds | Part 2 holds | Sale recorded |
|---|---|---|---|---|---|
| 1 | 4 | read | 4 | | |
| 2 | 3 | **not read** | **4, 3** | | |
| 3 | 2 | read | 4, 3 | 2 (the cut) | none, since 1 row is fewer than 2 |
| 4 | 1 | **not read** | 4, 3 | **2, 1** | 7 - 3 = **4, where 3 were sold** |

Looks 2 and 4 put the second count in. The comparison made when part 2 is written after look 4 counts too much.

- **A long list** does the same: it was run with six more rows below, and the row in the first place.
- **The same overlap over several parts:** 3, 2, 1, 0 with every second look not read gives parts (3, 2), (2, 1), (1, 0), and 2 + 2 = 4 sales where there were 3. This is how the made-up shops show it.
- **Nothing shorter does it.** All 18,932 orders of two to six looks at one row were tried, with counts falling from 4 and the bar read or not. With two or three looks none is too high; with
  four, 10 of 1,120; with five, 80 of 4,032; with six, 402 of 13,440.

## Goals

1. One row with two counts in one part is one row.
2. Two rows seen together in one picture stay two.
3. No sale is recorded that did not happen because of this fault, and none of the other kinds becomes more common.

## Non-goals

- Other players' shops. Their visits also keep both counts of a row, which the capability's gaps say. They must be recorded exactly as before.
- The repository was searched for the same fault: `Visit.add` is the only place that gathers rows this way.
- Records already stored are not changed.
- A row whose price changes, and a picture's number that may mean items and not bundles (it has its own item).

## Design

### The ways that were tried

| | Way | Two real rows never in one picture |
|---|---|---|
| A | **Place.** An item that the top view holds takes its rows from the view alone | the lower one is never listed |
| B | **Stock only falls.** A count no higher than a row's newest one is that row, sold from. The part keeps the row's first count | listed once the higher one is seen again |
| B2 | As B, but the part keeps the newest count | as B |
| C | **One picture.** A part holds no more rows of an item than one picture showed | the lower one is never listed |
| D | **Sales by place.** A part begun by a cut counts only what fell at each place in view. It needs a change in `main.py` too | listings stay doubled |
| G | **The guard,** added to another way: see "The last place in view" below | |

### What was counted

400 made-up shops of each of the six kinds in the scroll bar item's round, with the same seeds. The figures of today's code are the same as in that round. Each cell is items recorded / too many / shops with too many.

| Kind | Sold | Today | A | B | C | D | **B with G** |
|---|---|---|---|---|---|---|---|
| Short, only sales | 5,632 | 4,046 / 4 / 3 | 5,263 / 0 | 5,290 / 0 | 5,290 / 0 | 5,263 / 0 | **5,290 / 0** |
| Short, put in and taken out | 8,429 | 5,452 / 4 / 1 | 7,123 / 0 | 7,157 / 0 | 7,157 / 0 | 7,118 / 0 | **7,157 / 0** |
| The same, equal stacks | 8,614 | 5,017 / 30 / 10 | 6,371 / 22 / 7 | 6,380 / 22 / 7 | 6,384 / 22 / 7 | 7,216 / 34 / 8 | **5,508 / 2 / 1** |
| Long, only sales | 13,640 | 7,621 / 0 | 9,932 / 0 | 9,994 / 0 | 9,994 / 0 | 9,932 / 0 | **9,994 / 0** |
| Long, put in and taken out | 9,647 | 5,009 / 3 / 1 | 6,456 / 0 | 6,497 / 0 | 6,497 / 0 | 6,452 / 0 | **6,497 / 0** |
| The same, equal stacks | 9,868 | 4,791 / 46 / 15 | 6,355 / 80 / 21 | 6,305 / 74 / 20 | 6,341 / 80 / 21 | 6,558 / 190 / 39 | **4,282 / 0** |
| **All six** | 55,830 | 31,936 / 87 / 30 | 41,500 / 102 / 28 | 41,623 / 96 / 27 | 41,663 / 102 / 28 | 42,539 / 224 / 47 | **38,728 / 2 / 1** |

"Equal stacks" are several stacks of one item at one price. In the other kinds each item stands in the list once.

- **B2** records 38,813 and 130 too many, in 40 shops. It is worse, because a sale must then be found in the part where it happened, which is often not compared.
- **B and D together** give the same sales as D.
- **G without B** (today's code with the guard) records 29,688 and 17 too many, in 8 shops. So the guard alone is not enough.
- **C with G** is as good as B with G in these six kinds (38,745 and 2), but not in a list that is scrolled, below.

### Harder shops

Sixteen more kinds, 400 shops each, were made for this spec. Each cell is items recorded / too many / shops with too many.

| | Sold | Today | B with G | C with G |
|---|---|---|---|---|
| Long lists that are also scrolled (4 kinds) | 47,239 | 19,182 / 88 / 36 | 25,903 / **10 / 4** | 28,022 / 30 / 13 |
| Bar read 3 times in 10, shop opened again, or name read late: each item once (6 kinds) | 54,409 | 22,420 / 138 / 47 | 38,268 / **0** | 35,835 / 0 |
| The same with equal stacks (6 kinds) | 55,336 | 22,368 / 176 / 70 | 27,883 / **98 / 30** | 25,733 / 98 / 27 |

### Rows listed

| | Today | B with G |
|---|---|---|
| Items listed as two rows or more where there is one, in the two kinds with only sales | 1,515 of 34,207 | **0** of 34,207 |
| Real rows that two pictures in a row showed but the part does not list, six kinds | 97 | 157 |
| The same, scrolled lists | 1,770 | 2,912 |

### Advice: B with G, in `visits.py` alone

**B, how a part knows that two counts are one row:**

1. The part remembers two things of each row: the count it had first, and its newest one.
2. A picture's rows are matched to the part's rows of the same item, price and bundle, highest count first. A count no higher than a row's newest one is that row. Two rows of one picture are never matched to one row.
3. A count that fits no row is another row. Stock only falls, so a higher count seen again after a lower one also shows that there are two rows, and then both are listed.
4. The part lists each row at its first count. The sale is then found by the next part, which is compared.
5. A sold row is the lowest count of all.
6. At the top of the list, only places read in this picture are matched. A covered place still has its old count in the view and would look like a higher count seen again.
7. Rows gathered before the character's name is known follow the same rule (`steady`, `:247`). Other players' shops keep today's way of gathering.

**The last place in view (G).** Way B alone is not enough: 96 items too many where today's code has 87. The doubled rows had been hiding sales that did not happen.

- They come from the limit that `compare` names. A stack in the sixth place is taken out, and another of the same item at the same price comes up from below the view. It looks like a sale.
- `rows_moved_up` (`:114`) explains a change only by a row known to have been below, so it does not see this.
- With G, the last places in view may have been filled from below, if the part holds several rows of that item at that price. Such a change is not compared.
- **The cost:** 2,895 fewer items recorded over the two kinds with equal stacks (41,623 to 38,728), for 94 fewer too many. Where each item stands in the list once, nothing changes.

### Amended while it was planned (2026-12-19)

The belief that stock only falls must never make a sale too many when it is wrong. Way B alone does not keep that: one stack at 3 (bar read), raised to 4 (not read), sold down to 1 (read) and raised to
2 (not read) gives 4 sales where there were 3, because both parts then hold two counts again.

- **The rule:** a part counts no sale of an item of which it holds more rows than any one picture showed.
- **Every order** of two to five looks at one stack with counts from 1 to 4 was tried, 37,440 in all. Way B alone is too high in 37 of them and today's code in 114. With the rule none is.
- **The cost:** 3 recorded items over the six kinds (38,728 to 38,725). In scrolled lists 1,704 (25,903 to 24,199), since two equal stacks there are often never in one picture.

### What is missed, or still wrong

- A sale in the last place in view, when the item has several stacks at that price. This also holds for a list of exactly six rows.
- A real second row with a lower count is not listed if it was never in one picture with the first, and the first was not seen again after it. In a scrolled list this is more common than today.
- A row that sold while the bar was not read is listed at its old count until the top of the list is read. Today both counts are listed. If the shop closes first, the next visit finds the sale.
- **Sales that did not happen,** which no way here removes: a row is taken out and another sells while both places are covered (the 2 items above, in one shop); and each of two parts saw a different stack
  of an item. In the harder kinds with equal stacks the 98 were not sorted one by one.

### Real pictures and other players' shops

- All 1,890 recorded pictures were replayed. Visits, listings and sales stay at 85, 682 and 1, and **every stored row is the same.**
- With every shop taken as another player's: 85, 690 and 1, every stored row the same. So are 800 made-up shops shown as another player's.
- With every shop taken as the own one, as a harder trial: the same visits, sales and rows; in two of the recordings the rows are stored in another order.
- One picture shows two rows of one item at one price with different counts for 4 of the 558 items seen. So real equal stacks exist.

### Records already stored

They stay as they are. A stored part is used for one thing after the change: the shop's newest one is compared with the first new part.

- **It can still make a sale too high, once for each item.** Example: the stored part says (3, 2) for a row that stands at 2. The owner has put in a second stack of 1. The new part says (2, 1), and
  5 - 3 = 2 items are recorded that were not sold then. With one row in the new part, the item is skipped instead, and a sale may be missed.
- **How often:** in 2,400 made-up shops, LeafPeek was stopped half way with today's code and started again with the new. The last stored part listed an item too often in 60 shops (2 to 17 of 400 in each kind).
  None of them led to a sale too many: the 3 items too many after the restart, in 2 shops, are there as well when the new code runs from the start.
- **In the real databases** there is one visit of the own shop. It lists 4 items, one of them with two different counts. Whether that is one row or two cannot be told from the record. No sale was recorded.

## Acceptance criteria

1. The shop of "The smallest shop that shows it" records 3 sales and not 4, with no other row and with six more. The test fails today.
2. The shop with 3, 2, 1, 0 records 3 sales and not 4, each part lists the row once, and the sales are 1, 1 and 1. The test fails today.
3. Every order of two to four looks at one row (1,460 orders) records no more than was sold. The test fails today.
4. Two rows of one item at one price with counts 5 and 3 in one picture are listed as two, also with the bar not read. When the first then falls to 4 and 2 as in the trial, 3 sales are recorded.
5. A lower count seen first while scrolled, and a higher one later, are two rows. So are 5, then 3, then 5 again.
6. A covered place at the top does not make a second row of a row that fell meanwhile.
7. A stack in the sixth place taken out, with another of the same item and price coming up from below, is no sale. The test fails today. A fall in the sixth place of an item with one stack is still a sale.
8. Counts read before the character's name is known do not make a second row.
9. The six kinds of made-up shops give the figures of "B with G" above, with the same seeds.
10. Over the 1,890 pictures every stored row is the same, and other players' shops are recorded as before.
11. The existing tests of the Market Analyzer pass unchanged. With the trial copy they do: 281 passed, in its four test files.
12. `docs/design.md` (the part on rows taken out) and the capability say what is compared, listed and missed now.

## Risks

- **"Stock only falls" is a belief.** If the owner can put more items into a stack that is already in an open shop, the higher count is taken as a second row. That lists one row too many and can
  miss a sale, but with the rule added while it was planned it makes none too many. It was not seen in a recording.
- **The made-up shops decide how often things happen.** They change far more often than a real shop, so the figures compare the ways and do not say how often a real sale is wrong.
- **A part changes after it was first written,** when a higher count is seen again. Its record is then written again, as happens today with every new row.

## Decisions needed

1. **Way B with the guard?** Advised: yes.
2. **Is the guard's cost right?** It misses real sales in the last place in view where an item has several stacks at one price. Advised: yes, since a sale that did not happen is worse. Without it, more sales that did not
   happen are recorded than today.
3. **Leave the stored records alone?** Advised: yes. No made-up shop gained a sale too many from them.
4. **Leave `main.py` alone?** Advised: yes. Sales by place (D) is the only way that needs it, and it is the worst where stacks are equal.

## QA plan (for the orchestrator to post as a comment)

- **Product change:** sales in your own shop are counted right when the same item sells several times while something covers the scroll bar. Leave your shop open with one item of which you have
  at least four. Let it sell one or two at a time, sometimes with a description lying over the scroll bar and sometimes with the bar in plain view. The Market Analyzer's page then shows as many sold as really were, and the item once in your shop's listings.
- **Also:** put two stacks of one item into your shop at one price, with different numbers. The page lists both.
- **Also:** with more than six rows, take out the sixth when the seventh is the same item at the same price. No sale appears.
- **Should not change:** other players' shops are recorded as before, and so is your own shop when the scroll bar is always in view and each item stands in it once.
- **Needed:** LeafPeek with the game open, an own shop in the Free Market, and a buyer.
- **Not tested:** putting more items into a stack of an open shop; several sales while the place itself is covered; and records made before this change.
