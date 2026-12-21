# Market Analyzer shows each shop row's recorded value and market value beside its deal percent, on its web page and its overlay

The owner set out what the Market Analyzer must show, on its web page and on its overlay (2026-12-21, through the session
on the Windows computer; their exact words):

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

This item is the first point: for the shop page the player has open, each row shows
- its **recorded value**,
- the item's **current market value**,
- the **deal indicator**: a "+" or "-" percent against the market value, coloured (for example "-12%" in green, 12% below
  market value).

The deal percent beside each row already exists in the overlay, from the item at qa
2026-12-08-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-how-far-its-price-is-from-the-market-s. This
item adds the two values beside it, and shows all three on the web page too. In the overlay they sit near each row; on
the web page they are shown in its own way, for the shop open now.

## Assumptions (for the request stage to confirm with the owner)

- **"Recorded value"** is taken to mean the price LeafPeek read and recorded for that row (its asking price). If the owner
  means something else, such as the last price recorded for that item before, the request says so.
- **"Current market value"** is the market price the deal percent is already measured against (the lookback setting).
- Equipment rows get two values where the piece is not clean and average: the separate item
  2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-one-for-its-stats-one-for-a-clean-average (filed the same day).

## Origin

The owner's statement of 2026-12-21, relayed by the Windows session.

## References

- The deal-percent overlay item (at qa), named above: what this extends.
- 2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-search-figures-history-chart-and-listings: the web page's redesign,
  amended the same day to show this.

## Added 2026-12-21: the owner confirmed "recorded value"

The owner, 2026-12-21, through the session on the Windows computer (exact words):

> Ah yes, recorded value simply means the value that LeafPeek saw and added to the database

So the first assumption above holds: the recorded value is the row's asking price as LeafPeek read it and recorded it.
