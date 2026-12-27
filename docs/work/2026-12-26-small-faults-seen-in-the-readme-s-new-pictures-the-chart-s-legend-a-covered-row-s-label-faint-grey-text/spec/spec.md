# Spec: three small faults seen in the README's pictures

## Capability changes

None. No record says what a chart's legend shows.

## Problem

1. **The legend: a fault.** `web/library/src/parts/Chart.tsx` draws a series of style "dots" with no mark as circles, but its legend showed only marks. The Market Analyzer's "Listed" is such a series (`_chart` in `leafpeek/plugins/market_analyzer/page.py`). The overlay draws no chart and no legend: it says "Open the web page for the chart" (`leafpeek/host/overlay_layout.py:761`).
2. **A row without a label: decided so, no fault.** See below.
3. **Faint grey text: a fault in two places.** See below. The owner chose the look, so this item only proposes.

### The row without a label

All six rows have labels in the README's pictures as they are committed, and in the drafts that are left. Which picture the request saw is not known. So the recording behind two of them, `four-page-shop-2026-12-25`, was played again whole. Of 478 pictures with the shop, 14 have a row with nothing beside it:

| Pictures | Why |
|---|---|
| 198 to 202: the sixth row | The description covers the scroll bar too. Without the bar the place can lie past the list's end, so no `?` stands there. |
| 83, 153 to 155, 195 to 197, 368 and 396 | The row has been unknown for less than 0.3 seconds, or, with the scroll bar unread, nothing shows for certain that a row is there. |

Both rules are those of `2026-12-25-market-analyzer-the-labels-beside-a-shop-s-rows-stay-while-a-description-lies-over-them-and-an-unknown-row`: its spec's sections "When a "?" stands there" and "Does it flicker?", and criteria 4, 5 and 20. It names the five pictures of the first line itself. A label may lie over a description, so that is not the reason.

**What could be done,** as an item of its own if the owner wants it: in pictures 198 to 202 the sixth row's icon and the start of its name are in plain sight. The reader could say that such a place surely holds a row, and `?` could stand there.

### The grey text

Contrast by WCAG's ratio, against the card's surface (canopy at 0.9) over each background. The least wanted is 4.5.

| Text | Colour | Black | Middle grey | White |
|---|---|---|---|---|
| Labels of figures, "40%", "N more" | lichen `#A8B3A5` | 7.85 | 6.73 | 5.62 |
| A grey line, such as "The pointer hides the name" | the tone unknown `#97A09A` | 6.35 | 5.44 | 4.55 |
| A figure's unit, and the seconds left of a notice | moss `#6E7C72` | 3.89 | 3.34 | 2.79 |

- **Only moss is below 4.5.** A card without any transparency would not mend it: 3.76.
- **The grey line** that the request saw is just above the limit on pure white. Its thin letters look fainter than their colour: in `overlay-unread.png` their strokes have 4.27 on average, and their cores 5.37.

## Goals

1. The legend shows a dot for a series drawn as plain dots.
2. The owner has a proposal for the grey text, with pictures.

## Non-goals

- Changing `look.json`, or any colour on the overlay.
- Changing when a `?` stands beside a row.
- A sign in the legend for a line without a mark.
- Moss on the web pages, where it is small text too (`.lp-count`, `.lp-nav-head`, `.lp-restart` and an input's placeholder).

## Design

The legend draws the same circle as the chart, in the series' colour, where a series of style "dots" has no mark. It is hidden from screen readers, as the name beside it says all.

**Proposed for the grey text, not built:** the overlay draws the two moss texts in lichen (two places in `overlay_layout.py`: `_stats` and `notice_shapes`). Their least contrast is then 5.62. `look.json` stays as it is, and so do the web pages. To make moss itself lighter would need `#98A094`, nearly the colour of the tone unknown, and would change scroll bars and the web pages too.

**If the grey line should be clearer as well:** the tone unknown in lichen's colour, 5.62 on white. That is a change of `look.json`, and changes the web pages too.

## Acceptance criteria

1. A series of style "dots" without a mark has one circle in the legend, as large as in the chart and in the series' tone.
2. A series with a mark keeps its mark and has no circle. A line without a mark has neither.
3. `docs/screenshots/item-history.png` shows the dot beside "Listed".
4. `look.json` and `leafpeek/plugins/market_analyzer/` are unchanged.

## Risks

None known: the change only adds a sign.
