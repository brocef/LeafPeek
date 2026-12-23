# Market Analyzer: the overlay marks shop rows whose stats need a hover

## What and why
The owner, through the session on the Windows computer:

> Also the market analyzer overlay UI should show whether or not the user needs to hover an item in a shop in order to ingest its stats (2026-12-21)

> didn't we add a market analyzer thing where it would show you in the overlay if it's waiting for the user to hover over equipment to see the stats? (2026-12-22)

It was agreed, and is described in the spec of "Market Analyzer: record the price of a piece of equipment only after its stats and upgrade slots were read" (that item is called "the rule" below). Only the reader for it is built. This item takes the mark out of the rule, so that it comes first.

## Product changes
In a player's shop, each row for sale with equipment that can be scrolled has a small mark while LeafPeek has not read its stats, such as "hover to check". The mark goes once a hover has read them. A row that was hovered but could not be read says so in other words.

## In
- Which rows need it: pieces that can be scrolled, by the item table's `slots` (the owner, 2026-12-20: "Hover is only necessary for equips which can be scrolled."). The seven pieces without a number count as scrollable.
- Tying a hover to its row, as the rule's spec, section 2, describes it.
- How long a check holds: the owner's answer of 2026-12-22 (the rule's newest comment), as far as it is needed here.
- A setting to turn the marks off.

## Out
- Which prices are recorded, and the usual price: the rule. **Until it is built, prices are recorded as today,** and the mark must not claim otherwise.

## For the spec
- What the mark is good for before the rule is built, said honestly: what does the player get from a hover today?
- Whether the checks are stored now, so that the rule can use them later without a new hover. Lean: yes, all that was read.
- How it stands beside the values of the row, and what a sold row shows (the item on sold rows).
- Sharing from a browser: descriptions are read there too since 2026-12-21.

## References
- The rule's spec, sections 2, 3 and 5, and its comments.
- `leafpeek/plugins/market_analyzer/main.py`, `verdict.py`; `equipment_numbers`, the reader's value that is built.
