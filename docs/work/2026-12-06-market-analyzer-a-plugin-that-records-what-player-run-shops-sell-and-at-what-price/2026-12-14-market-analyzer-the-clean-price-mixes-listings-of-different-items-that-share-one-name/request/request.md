Market Analyzer: the clean price mixes listings of different items that share one name (Blue Moon top and earring).

Found in the review of the scrolled-item price item
(2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a).
Shop rows show only an item's name, so the scans cannot tell apart two different items with the same name. Blue Moon is
both a top (1041078) and an earring (1032011): `prices.low`, the clean price, takes the lower quartile of every shop's
newest listing of "Blue Moon", earrings and tops together, and the cost to make either one rests on that mixed figure.
(`leafpeek price` already asks for `--id` when such items differ, but the price it then uses is still the mixed one.)

The existing follow-up that records a hovered listing's stats with the scan,
`2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-so-clean-and-scrolled-listings-can-be-told`,
would also record which item a listing is (its description's type), and so could split the listings of one name by item.
This item may be folded into that one when it is planned.
