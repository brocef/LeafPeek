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

## Added 2026-12-21

The owner set out what the Market Analyzer must show, on its web page and on its overlay (2026-12-21, through the
session on the Windows computer; their exact words):

> The Market Analyzer web UI and the overlay should communicate the following to the player:
> - Current shop page contents
>   - Recorded value
>   - Current market value
>   - Good/Bad deal indicator with a "+"/"-" percent (e.g. "-12%" in green meaning 12% below market value)
> - When inventory is open *and* player is setting up their own shop, show market values of inventory items
> - For either shops or inventory, in order to show value for equpiment (armor and weapons) we should adjust for base stats, scrolls used, and scroll slots remaining
>   - We should show two values for non-clean and non-average items (clean means no scrolls applied, all enchantments remaining, average meaning base item has no + or - stats)
>     - First value is the estimated market value given the effective stats (with scrolls, etc.)
>     - Second value is the market value for the clean, average equivalent
>
> The difference between the web UI and the overlay is that in the overlay we can show this information on-screen near the items. In either case, however, we show all that information in some way or form.

What this adds to this item: the web page must show all of it in some form, not only search, figures, history and
listings:

- **The shop page the player has open:** each row with its recorded value, the current market value and the deal
  percent (new item 2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web).
- **The inventory while the player sets up their own shop:** each item's market value (item
  2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-..., widened the same day).
- **Equipment:** two values where it is not clean and average (new item
  2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-one-for-its-stats-one-for-a-clean-average).

The "Out of scope" line above ("What it computes") still holds: the values come from those items; this item shows them.
