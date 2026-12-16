Found in the column-hold item's code review, round 1 (2026-12-16; report kept in that item's review/round-1.md). Outside that item's scope.

1. A card with no place at all still leaves behind the empty columns its search made, and does not set `widest` on its column, so a column index can still change x on that path.
2. The title bar of a card that went back behind the card above gets no hold, so it can jump for one picture.
3. A title bar can sit past a chat-box column's end.

Asked: reproduce each with a test on a moving clock, then fix; sweep before and after with the fuzz scripts the layout reviews used.
