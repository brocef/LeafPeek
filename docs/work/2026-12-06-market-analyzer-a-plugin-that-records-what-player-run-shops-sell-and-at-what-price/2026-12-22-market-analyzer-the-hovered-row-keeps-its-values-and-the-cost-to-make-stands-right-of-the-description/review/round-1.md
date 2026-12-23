---
verdict: rejected
judges: 1
---

# Review round 1

23 December 2026, after the merge. A separate reviewer that did not write the code read 41f54125, 51706609 and 1d4769ad, and judged them as they stand in dbf7829a. The orchestrating session wrote this round.

## Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, the hovered row keeps its labels | **Not met for the first row** | Finding 1 |
| 2, the maker's line | Met where LeafPeek sees the pointer's hand | 1,920 places of the mouse, with and without the line and the hand |
| 3 and 4, where the cost to make stands | Met | `tests/test_market_scroll_overlay.py` |

Six rules were broken in a copy, and a test failed each time.

## To be mended

1. **The first row loses its labels** when the hand makes row 1 unread and the description covers rows 2 to 6: no row is read then, and what was remembered is dropped. The test leaves the rows below readable, so it passes.
2. **`docs/design.md`** still says in one place that the verdict stands below the description.
3. **Small:** with the mouse at a row's left end, the cost to make lies over the percents of two rows below. To be mended if it is a small change.

## Left as it is

- Without the hand in sight, with a maker's line and the mouse on a row's top two pixels, that row's labels reach under 3 pixels into the box.
- **For the owner:** the percent is drawn over an open description beside every covered row. The design wants it so, and it is older than this item, but it hides stats.
