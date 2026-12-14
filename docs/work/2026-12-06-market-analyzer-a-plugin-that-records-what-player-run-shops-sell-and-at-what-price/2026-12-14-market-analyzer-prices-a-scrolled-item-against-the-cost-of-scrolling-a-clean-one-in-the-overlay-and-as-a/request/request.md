# Market Analyzer prices a scrolled item against the cost of scrolling a clean one

The owner asked (chat, 2026-12-14) for a price calculator for scrolled equipment, so that checks like the one done by hand
that day become routine. When the owner looks at a scrolled item in a shop, the Market Analyzer should say whether its
price is a good or a bad deal. The scroll prices should be part of that judgement: what it would cost, on average, to buy
a clean one and scroll it to the same stats.

The owner's answers (chat, 2026-12-14):
- **Prices come from our own scans only:** what the Market Analyzer has recorded in shops. Nothing is fetched from the
  internet. When a needed price has not been seen yet, say so and give no estimate.
- **Both forms:** in the Market Analyzer, hovering a scrolled item in a shop shows the verdict in the overlay; and a
  command for checks by hand, for example `leafpeek price "Blue Avenger" --stats LUK+10 DEX+3`.

## The check done by hand (2026-12-14), as the model

A Blue Avenger (F) (+6): DEX 9 (6 base +3), LUK 10 (0 base +10), MaxMP +5, Weapon Def. +83, 0 slots left, asking
3,999,999. The Mac session's answer:
- A clean one is worth about 12,000 (the owner's figure, and the Market Analyzer's lows).
- Overall stat scrolls: 10% gives +3, 60% gives +2, 100% gives +1 (the owner confirmed the +1). Read from the scroll
  descriptions ("Success rate: 10%, DEX +3").
- The cheapest order of scrolls over the slots, solved exactly: a failed scroll uses its slot and does nothing else, and
  an item that can no longer reach the target is set aside and a fresh clean one started. Expected cost: about 2.16M.
- Comparable listings and sales gave the rest: 2.0-2.5M fair, 4M high.

## Needs (for spec to settle)

- The hovered item's stats: the description gives them on the Mac. On Windows the stat values (bold12) and many name
  letters are not learned yet (2026-12-13-learn-the-small-bold-letters-bold12-of-equipment-stat-values-from-windows-pictures).
- Scroll prices by tier: overall stat scrolls are mostly missing from the scans, because their shortened names are dropped
  (2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-the-icon-shows-the-scroll-s-tier).
- The clean item's price, and each scroll's effect and success rate (from descriptions, or a table).
- Which slot count each item has, and how base stats vary on a clean item (the Avenger's base DEX 6).

## Origin

The owner, 2026-12-14, after the Blue Avenger price check.

## References

- leafpeek/plugins/market_analyzer/: prices.py and main.py.
- The Mac session's price research of 2026-12-14 (summarised above).
