# Player shop reader: leave the seller and title unread when anything covers them

From review round 2 of 2026-12-08-read-the-player-s-own-shop-too-and-mark-it-as-theirs-in-the-market-analyzer
(2026-12-08).

## What and why

`read_window` reads the seller from the white pixels of its area and the title from the dark ones, without checking that
nothing else is there. Covering the seller's area from different columns on the owner's own-shop recording gave a
shortened name 69 times and a different letter 9 times out of 237. A shortened or misread seller starts a separate
Market Analyzer visit, files listings under a wrong name, and could match the player's own name and mark another's shop
as theirs. Rows are already checked this way (only their ink and background allowed); the seller and title should be too:
unread (None) unless only their ink and background are there.

## Constraints

- Strict: unread rather than wrong.
- Captures show other players' names; tests must not write them into the repository.
