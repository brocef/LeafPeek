# LeafPeek says what it is reading now, and exactly which part cannot be read and why

The owner on 23 December 2026: they would like better feedback on the web page and on the overlay about what is happening at the moment and what is failing.

**Their example:** in a player's shop, LeafPeek often cannot read the details of the item under the mouse, "for some unknown reason". LeafPeek may well know that the box with the item's details is open, and which text in it does not read. Then it should say exactly which part it fails to read.

**Wanted**

1. **For every player,** on the web page and on the overlay: what LeafPeek is trying to read now, what it has read, and which part fails, in plain words. Where the player can do something about it (move the mouse, wait, share the window at its full size), it says what.
2. **For somebody who looks for a fault:** the Debugger's overlay says still more, such as the place of the text that fails, how far the reading came, and the rule that refused it.
3. **The example itself:** find out which parts of an item's details fail most often in a player's shop, from the owner's stored pictures, and count them.

**Take care**

- Nothing that was read wrongly may be shown as read. A reason must be true: "unknown" is better than a guess.
- Other players' names stay out of logs, reports and the repository.
- Working out a reason must not make the reading slower, above all in the browser.

## Origin

An idea of the owner in chat, after an evening of using the official site in player shops.

## References

- `leafpeek/extend.py`, `Reading` — what a reader can say of a failed reading today
- `leafpeek/plugins/market_analyzer/hovers.py` — knows some reasons already why a hover belongs to no row, and keeps them to itself
- 2026-12-14-progression-tracker-says-why-it-counts-no-exp-when-the-level-is-not-read-instea — the same idea for one plugin
- 2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps — a report could carry the reasons
- 2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch — where such words would stand on the overlay
- 2026-12-22-descriptions-name-an-item-when-the-pointer-hides-part-of-its-first-letter, 2026-12-21-windows-descriptions-learn-the-bold-letters-z-y-q-j-and-q-which-no-two-committe — two causes that are known

No blockers.
