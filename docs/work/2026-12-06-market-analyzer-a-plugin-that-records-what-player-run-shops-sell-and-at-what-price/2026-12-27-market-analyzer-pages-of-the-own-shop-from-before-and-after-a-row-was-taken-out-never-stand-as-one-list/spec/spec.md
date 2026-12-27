# Spec: pages of the own shop from before and after a row was taken out never stand as one list

## Capability changes

`plugins/market-analyzer`, changed: a row taken out of the player's own shop while its pages are looked at counts no sale. No other capability changes.

## Problem

The visit to the player's own shop is cut into parts when two pictures agree that the first page changed (`Visits._at_top` in `visits.py`). The finished part then held its old first page
(`Checks.hold`) beside whatever the other pages showed last. `top_gone` was to say when these do not go together, but nothing set it where the first page had been seen changed in one picture only.
With 14 to 19 rows and two alike rows at the place where a page ends, 15 were counted as sold where nothing sold.

`Listed._follow` in `stocking.py` breaks the same rule within one page. In a list that is shorter now, a row that does not read kept what had stood in its place, though the rows below the one taken out moved up.

## Goals

- When rows moved on the first page, the finished part is the shop as it was when that page was last read whole and agreed with the part.
- The next part knows of the other pages only what was read since the change was first read.
- In a list that became shorter, a row that does not read is known only above a row that surely still stands in its place.

## Non-goals

- Other players' shops, which are not cut into parts: 0 made-up sales in the same cases.
- A change in place on the first page, which is taken for a sale: the pages go together as before. In slot 6 it can also be a row that moved up from slot 7, where the two are alike. That fault is older than
  sales by place and has an item of its own: `2026-12-27-market-analyzer-a-row-taken-out-at-the-end-of-the-first-page-with-one-alike-on-the-next-page-counts-no-sale`.
- The rare cases that the item on the counting by place names, which the owner decided to leave.

## Design

One rule, said once: `Checks.together` keeps what is known of all pages at each picture that shows the first page whole and as the part has it. `Checks.part_from` puts the finished part back to that,
and takes from the next part what was read of other pages before the change. It is used when the list itself changed (`OTHERWISE`), and not for a change in place.

The first part since the opening counts what it sees sold itself, on the pages as they are. Put back to an earlier time, what it counted would be counted again by the next part. So it ends with the new
first page, at the counts down to which it counted, and with the pages read since the change.

## Acceptance criteria

1. 13 to 19 rows, the last page with a row like the first one and without, a row of the first page taken out, the first page looked at for one or two pictures with or without an unread row, then the other
   pages in several orders: nothing is counted.
2. A row taken out between the last look while the shop is stocked and the opening, with the last row unread in the first picture: nothing is counted.
3. The evenings of `test_no_evening_counts_more_of_an_item_than_was_sold`, now with looks of one picture followed by all pages in any order, count nothing too many.
4. 500 evenings of each kind find at most 1 in 100 fewer true sales of the own shop than before.

## Risks

- Fewer true sales: what sold on a later page between the last whole look at the first page and the change is found only if that page is looked at again. Measured: 0.1 to 0.4 in 100 in the usual evenings and those with
  glances, 1.0 in 100 in the reviewer's, which have far more alike rows and more rows taken out.
