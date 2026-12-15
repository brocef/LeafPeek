Market Analyzer: when hovering equipment in a shop, the worn item's taller box may push both boxes up together, shifting the hovered points without at_edge; capture it and guard the verdict and _name_line.

Found in the review of the scrolled-item price item
(2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a). When
the hovered item's description shows beside the description of the item of that kind the player is wearing, and the worn
item's description is taller, the game may move both boxes up so that the taller one fits above the screen's bottom. The
hovered item's own box then does not reach the edge, so `Description.at_edge` stays false, yet the box is no longer where
`descriptions.hovered_points` assumes the mouse put it, and the verdict could be paired with the wrong shop row. The same
holds for `descriptions._name_line`'s edge guard.

The collection task `tasks/worn-item-taller-description.yaml` asks the owner for captures of it. With them: see whether
the game moves both boxes together, and if it does, have the verdict (and `_name_line`) refuse when the worn item's box
reaches near the edge.
