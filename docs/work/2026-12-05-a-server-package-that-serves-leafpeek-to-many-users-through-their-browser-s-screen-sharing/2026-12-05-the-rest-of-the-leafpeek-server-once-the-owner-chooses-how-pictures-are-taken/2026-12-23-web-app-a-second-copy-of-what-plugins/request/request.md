# Web app: a second copy of what plugins keep, which outlives a damaged browser database

What the reader keeps in the browser is one IndexedDB database. When the browser is killed in the middle of a write, the database's file can be damaged. At its next start Chromium finds that ("Corruption: checksum mismatch") and deletes the whole database. A player then loses all settings, shop visits and sessions, and not only the last seconds.

**What should change:** a kill, a crash or a power cut in the middle of a save costs the last seconds at most. The data lie twice, in storages that the browser keeps in separate files and that are never written at the same moment. At the start the reader takes the newest whole one.

**It comes before the saving goes online** on the official site.

## What is known

- Measured on 2026-12-23 on the owner's Mac, with Playwright's Chromium: 14 of 307 kills during saves of 6 MB without a pause lost everything, whether or not processes of the killed browser were left. LeafPeek's own saves are smaller and have pauses, so it is rarer there; how rare was not measured.
- All databases of one site lie in the same file set, so a second database beside the first does not help.
- **An idea to try first:** Storage Buckets (`navigator.storageBuckets.open(name)`), each with an `indexedDB` of its own. `openStore` and `findStore` (`web/library/src/reader/store.ts`) already take the `IDBFactory`. To be shown: that a damaged bucket leaves the other one whole, that clearing the site's data takes both, and what Edge and other browsers do. Another way is the browser's private file system (OPFS).
- Data that the player deletes must not come back out of the second copy, and "delete my data" has to take both.

## Origin

Found by `tests/test_store_in_browser.py` in the full run before `2026-12-22-plugins-data-saved-in-the-browser-one` was merged.

## References

- `2026-12-22-plugins-data-saved-in-the-browser-one`: the saving; its criteria 1 and 2 hold in full only with this item.
- `2026-12-20-server-part-8-kept-between-visits`: deleting the data in this browser must know the second copy.
