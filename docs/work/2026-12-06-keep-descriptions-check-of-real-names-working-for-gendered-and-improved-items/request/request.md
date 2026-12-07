# Keep descriptions' check of real names working for gendered and improved items

## What and why

When a description's name can be read two ways (a point and a comma look alike), descriptions.py keeps the readings that are real item names (items.known). It checks the whole text, including any " (F)", " (M)" or " (+N)" ending, which no item name has, so for such items every reading is dropped and the description is unreadable. Strip the endings before the check. Found by reading the code; not yet seen in a recording.

## Origin

Found by the spec review of leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source (2026-12-06); behaviour from before that change.
