The owner, 26 December 2026, in a shop with 11 rows and in one with 4: "I hover it, it reads the stats, but when I mouse off it asks me to hover again." And: "It should be pretty simple to detect empty slots in the shop. Let's have the debugger overlay identify empty slots and also show what shop page LeafPeek thinks we're on." And: "The item details tooltip should not mark a shop row as "covered, nothing read" if the row is clearly empty like it is now."

Cause: the description lay over the empty places below the list. They were taken for rows that do not read, so the list looked longer during the hover and shorter after it, and the checks of its page ended.

Asked for:

1. In both shops one hover is enough: the check stays when the mouse leaves.
2. An empty slot whose picture's place is in sight is no row, whatever covers its text. No slot with an item is ever called empty.
3. The Debugger marks empty slots, says which page LeafPeek takes the shop to be on, and does not call an empty slot covered.
4. A row that went still ends its check, also one that was never read.
