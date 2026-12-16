Found in the mid-column line cap item's code review, round 1 (2026-12-16; report kept in that item's review/round-1.md). All three exist on main before that change.

1. A forced fit (the column hold) can return a place below the picture when `_start` walks past the band; the card is then drawn dimmed over a card or an area.
2. When `_hold`'s forced fit fails, the natural place is drawn but not recorded, so a later forced success jumps the card back for one picture.
3. (Suspected) The hold keeps a column index whose x moves with the cards before it, so a held card can change x without counting as a move.

Asked: reproduce each with a test on a moving clock, then fix.

Update, 2026-12-16 (line cap item, review round 2):
- 1 and 2 are fixed by the mid-column line cap change once it merges: the forced fit is removed, and the hold records the natural column when it gives up. Check both are gone, then close them here.
- New: a card folded for room is placed with no column hold, so its title bar can flip between columns on every picture (the line cap review's sweep, seed 26; also on main before that change). Add a hold for folded cards.
