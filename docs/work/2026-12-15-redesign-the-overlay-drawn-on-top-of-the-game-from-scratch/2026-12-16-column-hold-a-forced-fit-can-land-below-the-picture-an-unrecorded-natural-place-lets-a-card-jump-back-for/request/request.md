Found in the mid-column line cap item's code review, round 1 (2026-12-16; report kept in that item's review/round-1.md). All three exist on main before that change.

1. A forced fit (the column hold) can return a place below the picture when `_start` walks past the band; the card is then drawn dimmed over a card or an area.
2. When `_hold`'s forced fit fails, the natural place is drawn but not recorded, so a later forced success jumps the card back for one picture.
3. (Suspected) The hold keeps a column index whose x moves with the cards before it, so a held card can change x without counting as a move.

Asked: reproduce each with a test on a moving clock, then fix.
