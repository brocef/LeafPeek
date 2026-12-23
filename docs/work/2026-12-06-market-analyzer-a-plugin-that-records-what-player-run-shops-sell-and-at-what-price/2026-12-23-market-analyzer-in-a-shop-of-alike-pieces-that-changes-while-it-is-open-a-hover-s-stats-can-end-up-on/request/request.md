In a shop with several rows alike in item and price, a check read by hovering can end up on another of those pieces when the shop changes during the same visit.

**Found** on 23 December 2026 by the code review of the later visits, in made-up shops played through the analyzer: in about 400 of 40,000 rows of shops with many alike pieces that changed while they were open. In shops where no two pieces are alike there was none in 1,200 shops.

**One cause is known** and stands in the design as a limit: a piece taken out among alike ones, with an alike one moving up from a page not in sight, changes nothing that can be seen. The review did not sort all 400 by cause.

**Asked for:** sort them by cause, and close those in which a picture showed something that speaks against the check. It costs a hover at most to ask again; a wrong check puts a piece's stats beside another piece, and later a price in a wrong group.

The code is `leafpeek/plugins/market_analyzer/checks.py` (`moves`, `_move`) and `leafpeek/helpers/shop_slots.py`. No market price uses checks yet, so this should be settled, or its size accepted, before the pricing rule does.
