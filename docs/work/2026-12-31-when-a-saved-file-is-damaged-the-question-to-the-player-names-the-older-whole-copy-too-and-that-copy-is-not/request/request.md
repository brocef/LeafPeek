# When a saved file is damaged, the question to the player names the older whole copy too, and that copy is not lost by going on

LeafPeek in the browser keeps two copies of a player's files. A damaged one is replaced by the other without a word only when that one is at most one save older. If it is older, the player is asked, and the question speaks only of going on "without the lost files".

**The case:** the second copy cannot be written for some minutes, for example. Then a file in the first copy is damaged. The second copy still holds that file whole, some minutes old. If the player goes on without the lost files, the next save overwrites the second copy, and the file is gone for good. It can be the Market Analyzer's records of a year.

**What should change:** the page says that an older whole copy exists and from when it is, and offers it. Going on without it destroys it only after a clear word.

It takes two faults at once, so it is rare. But it is the one way that the review found by which all records could be lost.

## Origin

The review of leafpeek.work/2026-12-30-leafpeek-in-the-browser-saves-only-the-changed-parts-of-a-large-file-so-that-a-full-market-analyzer-database, 31 December 2026. Found by reading, and not tried yet.

## References

- `web/library/src/reader/pair.ts`, where the copy is chosen (`mayStandIn`), and `pair.test.ts`, which holds today's behavior
- `web/library/src/reader/keeping.ts` (`goOn`) and `official-web-app/app/(player)/ShareCard.tsx`, the question
