## What and why
Part 2 of the web redesign: the Market Analyzer sends its page as `input`, `stat`, `chart`, `table` and `section` parts, and its `web/index.html` is deleted.

## Product changes
Its page looks as in the parent's `spec/mockups/market.html`; deal tags carry ▼ or ▲ as well as colour.

## Out of scope
What it computes; its overlay drawings (the overlay item's part 6).

## Constraints
Its data is too large to send whole with each drawing (design 12.5): the search's results are sent as parts after an `input` message, as today's `on_click` search does.

## References
- Parent: `spec/spec.md` acceptance criterion 5; `leafpeek/plugins/market_analyzer/web/index.html`, `main.py`.
