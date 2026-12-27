# Shop slots: a last page whose few rows look like those of the first page is taken for another list, so the middle page has no number

`ShopSlots._another` (`leafpeek/helpers/shop_slots.py`) takes a page not seen before for the same page of another list when more than half of its rows that are alone of their kind are on a page known already. A last page with one row, like one of the first page, is always taken so. Everything known of the list is then forgotten at every look at that page, the number of pages too.

**What the player notices:** in a shop with 13 or more rows and such a last page, the rows of the middle page have no number in the Debugger, a hover's check there is not kept for its slot, and since 27 December 2026 no sale on that page is counted.

**Wanted:** the page counts as another list's only when nothing else explains it as well. A page that shows as many rows as the one it is like, each at the same place, is one; a single row on a last page is hardly that.

**To reproduce:** 13 rows, the last one like the first one, all three pages looked at in order. Then `pages` is not known, and `slot_of` gives the middle page no number.

## Origin

Finding 6 of the review of `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`, 2026-12-27. The fault is older than that change.

## References

- `leafpeek/helpers/shop_slots.py`: used by the Debugger and the Market Analyzer, which must stay alike.
