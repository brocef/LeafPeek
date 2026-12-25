# Spec: the Market Analyzer's two lines fit its card

## Capability changes

None. The capability `plugins/market-analyzer` says that the panel counts the good and bad deals on screen, which stays true. Only the words of
two lines change.

## Problem

Both lines of the Market Analyzer's card are cut with "…" at the overlay's usual width.

- **The room.** A card is at most 360 pixels wide with 10 on each side (`Sizes`, `leafpeek/host/overlay_layout.py`), so a line has 340.
- **The font.** A plugin's plain row is drawn in the fixed-width font (`leafpeek/host/ui_parts.py`, "Today's row") at 11.5 pixels. All letters are
  equally wide, so a seller's name of wide letters takes no more room than another of 12.
- **On the Mac** (measured with AppKit, as the overlay does): 7.109 pixels a letter, so 47 letters fit. This is so at every text size, since the
  card grows with the text.
- **On Windows** GDI measures the text in whole screen pixels (`leafpeek/platform/win/overlay.py`, `measure`). Worked out from Consolas' design
  width and not measured: 7 pixels a letter at the usual size, so 48 letters, and more at the other sizes tried.

| Line today, longest case | Letters | Pixels |
|---|---|---|
| `Market Analyzer: 123456 shop visits, 654321 listings kept` | 57 | 405.2 |
| `Market Analyzer, until it stops: 123456 shop visits, 654321 listings kept` | 73 | 518.9 |
| `WWWWWWWWWWWW's shop: 10 good deals, 10 bad deals on screen` | 58 | 412.3 |

## Goals

Both lines fit in the longest case, on both systems, and a test keeps it so.

## Non-goals

- The overlay's own drawing, the card's width, and rows that wrap.
- The card's other lines. A problem with the database is told in a long red line, which is still cut on the game; the web page has more room for it.
- New pictures for the README.

## Design

| New line, longest case | Letters | Pixels |
|---|---|---|
| `123456 shop visits, 654321 listings kept` | 40 | 284.4 |
| `Until it stops: 123456 visits, 654321 listings` | 46 | 327.0 |
| `WWWWWWWWWWWW's shop: 10 good and 10 bad deals` | 45 | 319.9 |

- **The name "Market Analyzer" goes.** The card's title says it. The web pages do not draw these rows: the plugin sends them parts of its own
  (`web_panel`, `overview`). A page that did would have the plugin's title above them.
- **"on screen" goes** and `docs/bundled-plugins.md` says that only the rows on screen are counted.
- **The limit in `under_mouse.py`** (`LETTERS`) was 48, one more than the Mac has room for. It becomes 47, so two lines about a hovered item that were
  cut by one letter leave out the item's name.

Turned down:

- `…'s shop: 10 good deals, 10 bad deals`: 48 letters, 341.2 pixels, one letter too many on the Mac.
- `…'s shop: 10 good, 10 bad deals`: fits with 42, but reads less well than the one with "and", which fits too.
- `WWWWWWWWWWWW: 10 good deals, 10 bad deals`: fits, but no longer says that the name is a shop's.
- `Until it stops: 123456 shop visits, 654321 listings`: 51 letters, 362.6 pixels.

## Acceptance criteria

1. In the longest case each of the three lines above is on the card whole, measured by the system's own canvas, at 1, 1.5 and 2 pixels per unit.
2. With one deal the line says `1 good and 1 bad deal`.
3. A line of `LETTERS` letters is on the card whole.
4. `docs/bundled-plugins.md` says that only the rows on screen are counted.
5. The labels beside a shop's rows, what is recorded and the web page are unchanged.

## Risks

- **Windows' font was not measured here.** The test of criterion 1 measures it when it runs there.
- `docs/screenshots/overlay.png` shows the old lines until it is made again.
