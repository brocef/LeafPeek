# Market Analyzer overlay: the market value of the inventory item under the mouse while setting up the own shop

Requested by the project owner on 2026-12-08, in chat, after using the overlay. Part of the epic
2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay.

## What and why

The Market Analyzer's user story "tell the user the market value of items in their inventory when setting up their own
shop". With the inventory open while the player sets up their own shop, show the market value of the item under the
mouse. Setting: market value overlay visible.

## Needs data

No capture shows the player's own shop while it is being set up (before the store is opened), nor the pointer on an
inventory item then. The owner makes those captures; until then this part waits.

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

What this adds to this item:

- **Every inventory item, not only the one under the mouse.** While the inventory is open and the player sets up their
  own shop, the market value of each inventory item is shown, not only the hovered one.
- **On the web page as well as on the overlay.** The overlay shows each value near its item; the web page shows the same
  values in its own way.
- **Equipment gets two values** where it is not clean and average: see the new item
  2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-one-for-its-stats-one-for-a-clean-average (filed the same day). This item uses it
  for inventory equipment once that lands.
- The title says "the item under the mouse"; the request stage should widen it to every inventory item.

## Added 2026-12-24: slots that something covers

How a covered slot may be shown from memory, and when it no longer holds, is settled in `spec/inventory-and-npc-shop.md` of the item `2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-…`. **The first of two items that is built takes those rules into a helper for all plugins:** this one, or `2026-12-13-party-quester-…`.
