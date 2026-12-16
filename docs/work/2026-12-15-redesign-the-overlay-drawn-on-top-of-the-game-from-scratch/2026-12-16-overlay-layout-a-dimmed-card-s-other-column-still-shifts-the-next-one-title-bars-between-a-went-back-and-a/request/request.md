Found in the review of the three layout defect fixes (2026-12-16; report kept in that item's review/round-1.md).

1. A card with no place drawn dimmed in one column, whose place (when it has one) is in another column, still shifts the next column's x; that card's hold record never changes, so the move is never held.
2. A title bar moving between a "went back" place and a last-resort place (no chat-box allowance) is not held in either direction.
3. (Also on main before.) The dimmed path cuts a held height back to the real height, not to just above what it meets, so a dimmed card's height follows each picture and a later title bar can flip.

Asked: reproduce each with a test on a moving clock, fix, and sweep with fuzz5 before and after. Low priority: none of these was a regression, and the sweeps already improved on main.
