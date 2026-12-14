# Record each hovered listing's stats with the scan, so clean and scrolled listings can be told apart

Shop rows show only an item's name, so the Market Analyzer's scans cannot tell a clean Blue Avenger's listing from a
scrolled one's. The scroll-price item (2026-12-14-market-analyzer-prices-a-scrolled-item-...) therefore takes a low figure
for the clean price (the lower quartile of each shop's newest listing of the name), which is wrong when fewer than a
quarter of the listings are clean, and every meso of clean price adds about 15 mesos to a cost to make.

What it asks for: when the mouse rests on a player-shop row and the item's description is read whole (the pairing the
scroll-price item builds, with its edge guard), record the description's stats and `(+N)` with that listing, so that the
clean price can be taken from listings known to be clean (no `(+N)`, nothing added beyond a clean roll), and scrolled
listings can be compared with each other.

Needs (for spec): where in the store the stats go (a table keyed by listing), what happens to listings never hovered
(most of them), and whether the page shows the stats.

Origin: the scroll-price item's review round of 2026-12-14 (finding 6), filed as a follow-up at low priority.
