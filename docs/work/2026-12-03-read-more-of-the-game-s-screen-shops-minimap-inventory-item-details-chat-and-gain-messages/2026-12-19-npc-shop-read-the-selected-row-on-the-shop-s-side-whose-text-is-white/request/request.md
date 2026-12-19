# NPC shop: read the selected row on the shop's side, whose text is white

When the player clicks an item in the left list of an NPC shop, its row turns orange and its text white. LeafPeek then no longer reads that
row, although nothing covers it: the reader knows the orange background, but only dark text. The row should be read as before the click.

## What is known

- In the owner's recordings this is one row ("Lemon", 150 Mesos) in 19 pictures: `auto-session-20261204-105026`, frames 639 to 645 and 668 to
  679. They are the only unread shop rows in plain view, of 1,806 unread rows.
- The plan of 2026-12-03 for reading NPC shops asked for a selected row to be read, with a test on made pictures.

## To find out

- Whether a selected row in the player's own list (right side) has white text too. No recording shows one unread.
- Which colours a browser's pictures give white text on orange. None was recorded, so that part may need a collection task.

## Origin

Found on 2026-12-19 by the work on `2026-12-18-debugger-a-shop-row-says-whether-it-is-unreadable-or-covered-as-the-inventory-s-slots-will`.

## References

- `leafpeek/builtin/shop.py`: `SELECTED`, the colours of a selected row's background.
- Design section 14.5: whole frames stay in the data folder; only cropped shop rows may be committed.
