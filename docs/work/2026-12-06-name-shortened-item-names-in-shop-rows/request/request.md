# Name shortened item names in shop rows

## What and why

A shop row shows long names shortened ("Return Scroll - Nearest To..."). shop.py names rows with items.named, which needs the whole name, so a shortened row gets no item or ID. items.identify already names a shortened name when exactly one name of its category begins with it; shop rows could use it with the own tab's category, or any category for the stock.

## Origin

Found by the spec review of leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source (2026-12-06); behaviour from before that change.
