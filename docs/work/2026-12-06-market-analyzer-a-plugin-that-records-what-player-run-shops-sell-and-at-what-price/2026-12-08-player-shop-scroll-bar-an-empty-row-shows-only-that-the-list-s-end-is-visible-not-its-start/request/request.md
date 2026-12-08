# Player shop scroll bar: an empty row shows only that the list's end is visible, not its start

From review round 1 of 2026-12-08-read-the-player-s-own-shop-too-and-mark-it-as-theirs-in-the-market-analyzer
(2026-12-08).

## What and why

After its review, 2026-12-08-say-whether-a-player-shop-s-whole-list-was-seen-from-its-scroll-bar added the rule "a list
that stops at an empty row is seen whole" (both ends True). In m0-p2-dell-2-2026-12-03 frame 304 the owner's own shop is
scrolled to its end and shows four rows, so the start of the list was not visible: a wrong True. An empty row proves only
that the end is visible; the start must come from the scroll bar as before.

## Constraints

- Strict: a wrong True is worse than None.
- Only the Debugger reads these values today.
