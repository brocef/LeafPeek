# Market Analyzer: the verdict on a hovered item waits for two pictures, not for two drawings of one

The verdict on a scrolled item under the mouse is drawn only when the last drawing paired the same description with the same row (`Analyzer._verdict` and `_hover`,
`leafpeek/plugins/market_analyzer/main.py`). The wait is there because a description follows the mouse one picture late, so one picture can pair it with the wrong row.

The plugin draws about ten times a second, and only four pictures a second are taken. So one picture is usually drawn more than once, and confirms itself. A verdict can then stand at the
wrong row for one picture. It stores nothing.

## Wanted

- The verdict appears only when two different pictures pair the same description with the same row.
- Once shown, it stays while the same picture is drawn again, and after a click, without flickering.

## Origin

Found on 2026-12-19 by the work on `2026-12-19-market-analyzer-a-click-or-typing-in-the-panel-must-not-count-one-picture-of-the-player-s-own-shop-as-two` (implement round 1), which
corrected the same fault for the visits to the player's own shop.
