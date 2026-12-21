# Market Analyzer shows two values for scrolled or uneven equipment: one for its stats, one for a clean, average one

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

This item is the third point. For equipment (armor and weapons), in shops and in the inventory, the value is adjusted for
the piece's base stats, the scrolls used and the upgrade slots left. Where a piece is not clean or not average, two values
are shown:
1. the estimated market value for its effective stats (with its scrolls and so on);
2. the market value of the clean, average equivalent.

The owner's words for the two terms:
- **clean:** no scrolls applied, every upgrade slot left;
- **average:** the base item has no + or - stats (its stats are the item's usual ones).

A clean, average piece shows one value.

## Blockers

Blocked by 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read:
the two values need prices of equipment kept apart by stats and slots, which that item records. Without it, clean and
scrolled listings are mixed in one price.

## Origin

The owner's statement of 2026-12-21, relayed by the Windows session.

## References

- 2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a (at
  qa): its cost of scrolling a clean piece is one way to estimate the first value; this item says what is shown.
- 2026-12-14-market-analyzer-records-a-hovered-listing-s-stats-with-the-scan-so-clean-and-scrolled-listings-can-be-told:
  the clean price from listings known to be clean.
- The inventory item (2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-…) and the shop-row item
  filed the same day show these two values.
