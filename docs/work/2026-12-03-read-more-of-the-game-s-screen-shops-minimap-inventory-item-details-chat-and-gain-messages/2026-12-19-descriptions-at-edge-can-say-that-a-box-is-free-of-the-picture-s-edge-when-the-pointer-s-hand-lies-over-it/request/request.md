# Descriptions: at_edge can say that a box is free of the picture's edge when the pointer's hand lies over it

`at_edge` says whether a description's box touches the picture's edge, where the game may have moved it. With the pointer's hand over the box it was sometimes
False for a box that does touch the edge. That is the dangerous direction: the Market Analyzer's verdict then trusts the box's place to find the hovered row.

**It does no harm today, as far as is known.** In every case found the stats were unread too, and the verdict needs them. It would matter once a rule uses `at_edge` without
the stats, or reads more under a hand. So the priority is low.

## What is known

- **LeafPeek's own capture:** 4 of 538 made boxes with a hand over them.
- **A browser's pictures at double size:** 17 of 2,145.
- The rule measures how far the box's colour runs along its margins (`_box_touches_edge` in `leafpeek/builtin/descriptions.py`). It takes the longest of several margins, so that a
  hand over one of them does no harm. Which margins the hand covered in these cases was not looked at.

## What should happen

A box at the edge is never called free. Where the margins do not show it, `at_edge` is True, as it already is when nothing says where the box ends. Boxes that are free and not under a
hand must stay free, or the verdict appears less often.

## Origin

The first implement round of `2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size` ("Known limits"), on 2026-12-19. The fault is older than that item.

## References

- `2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a`: it made the rule, and its verdict uses it.
- `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read`: its second part pairs hovered descriptions with rows.

No blockers.
