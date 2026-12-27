# Spec: a short last page like rows of another page is a page of its own

## Capability changes

`plugins/market-analyzer`, changed: sales on the middle page of a shop with 13 or more rows count also when its last page shows rows like those of another page.

## Problem

`ShopSlots._another` (`leafpeek/helpers/shop_slots.py`) says that the bar moved and not the page when a page not seen before shows mostly rows of one that is known. It asked only whether most of the new page's rows
are on the other page. A last page with one row, like one of another page, always passed, and all that was known of the list was forgotten at each look at it. The middle page then had no number in the
Debugger, its hover checks were not kept for their slots, and no sale on it counted.

## Goals

- 13, 14, 19 or 20 rows, the last page like one or two rows of another page: once every page was seen, in any order, each row has its number.
- Where the list really changed, or another shop is open, nothing of the list before stays.
- The Debugger and the Market Analyzer go by the same class, so they stay alike.

## Non-goals

- Two full pages with the same wares: they are still taken for one page where the bar moved. Nothing in sight tells the two apart.
- `RememberedShop` (the rows that a description covers) and a last page first seen with three or more covered empty places: as before the change, found by the review. Both show or keep less, and nothing wrong.

## Design

Both ways round: most of the new page's rows are on the other page, and most of the other page's rows are on the new one. A row that does not read counts for the second question as if it could be one of them, so that a cover does not
make a changed list look like the same one.

## Acceptance criteria

1. The tests of `tests/test_shop_slots.py` for a short last page (every order of the pages, 13, 14, 19 and 20 rows), for a middle page that became the last one (one or two rows taken out, with and without unread rows),
   for a last page that is followed by another now, and for another shop pass. Those for the short last page fail before the change.
2. In random shops that change while they are looked at, wrong numbers are about as rare as before, and more rows have their certain number.
3. The evenings of the Market Analyzer count nothing too many.

## Risks

- Three or more rows that go at once, without the page in sight telling it: the last page can have a wrong certain number until something contradicts it (the review; 14 rows less 3 gives 13 in place of a likely 7).
- Where a list really changed and only few of the old page's rows are left on the new one, it is taken for the same list. In random shops with very many changes (one in five looks) up to 58 of 21,000 looks had a wrong number, against 42 before; with changes in one of twenty, 13 against 12.
