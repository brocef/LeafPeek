# Check the category word of item gain messages

## What and why

The gain-message reader (leafpeek/builtin/gain_messages.py, ITEM pattern) accepts any word as an item message's category. If a letter is misread, a shortened item name can be looked up, and recorded as seen, under a category that does not exist. Accept only Equip, Use, Setup, Etc and Cash.

## Origin

Found by the code review of leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source (2026-12-06); behaviour from before that change.
