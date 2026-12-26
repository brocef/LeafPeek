Windows refuses to open a file for the moment in which another program replaces it or has it open for itself alone: an editor that saves, a
virus scanner, a backup, a syncing folder. LeafPeek writes its settings files with three tries for that reason, but reads them with one. Found
on 2026-12-25, while a test that failed now and then on Windows was mended (branch `settings-test-windows`), and tried with files that Windows held closed:

1. A change from the page or the overlay (`settings.File.set`, `_refresh`): one refused reading counts as a damaged file. The healthy file is
   renamed to `<name>.broken-<time>.yaml` and written anew from memory, without a word. An edit the player had just made stands only in the copy.
   Where the renaming is refused too, the next change sets the healthy file aside all the same.
2. At the start (`File.open`) the defaults hold for about two seconds, so a plugin that the player turned off can start.
3. `read_values`, which finds the data folder before the host is up, gives nothing: the whole run uses the default data folder.
4. `overlay.json` at the start: the overlay's places and settings are not saved for that run. The player is told.
5. `overlay-page.json`: a page joins anew, or the joining fails. Nothing is lost.
6. `seen.json` at the start (`SeenItems`): nothing is learned in that run, and `leafpeek items` ends with a traceback.

Wanted: one reading that tries again, for 1, 2, 3 and 6. 4 and 5 stay as they are and are known. A file that is really damaged or missing is
treated as today, without a delay. The Mac keeps its behaviour.
