# Market Analyzer: a click or typing in the panel must not count one picture of the player's own shop as two

In the player's own shop a row or a change counts only when two pictures in a row show it alike, so that one misread does nothing. But the Market Analyzer takes in the shop at every
drawing, not at every new picture:

- `Plugin.receive` (`leafpeek/plugin.py`) draws again after each `click`, `input` and `page` message, with the same state as before.
- `Analyzer.step` passes that state to `Visits.see` (`leafpeek/plugins/market_analyzer/visits.py`), which compares it with the last one. It does not look at the picture's time.

So after one misread picture, a click on the panel or a typed letter lets that picture confirm itself. A false change can then cut the visit into parts, or a misread row be kept.

This was found by reading the code. No recorded visit is known to show it.

## Wanted

- The same picture is taken in once, however often the plugin draws. `state.picture_time` tells a new picture from an old one.
- A test that clicks between two drawings of one misread picture.

## To find out

- Whether the host can also send the same picture's state twice without a click, such as when a browser share sends its last picture again.
- What to do when `picture_time` is `None` (no picture arrives, or an older LeafPeek).
- Whether another plugin counts drawings in the same way.

## Origin

Found on 2026-12-19 by the work on `2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the`.
