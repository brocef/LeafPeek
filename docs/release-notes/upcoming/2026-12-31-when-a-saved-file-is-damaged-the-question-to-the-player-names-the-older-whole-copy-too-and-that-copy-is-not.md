## Changed

- **When a saved file is damaged, LeafPeek says whether an older copy can help.** In Chrome and Edge your browser keeps two copies of your settings, records and sessions. If a file in the newest copy cannot be read and the other copy is older, you now read from when it is, and you can go back to it. Before, LeafPeek only offered to go on without the lost files, and that overwrote the older copy too.
  Each button says beside it what you lose by it, and nothing changes until you choose. If the browser cannot open the second copy at that moment, LeafPeek tells you so, and you can try again.

## Fixed

- **The second copy no longer stays old because of one file.** If a file in one copy could not be read while the other copy lacked the last changes, the other copy could stay old for as long as the page was open. Now LeafPeek writes such a file anew into both.
- **A file that could not be read is tried once more** before LeafPeek calls it damaged. Before, one failed try was enough for the question about lost files, or for going back to the save before.
