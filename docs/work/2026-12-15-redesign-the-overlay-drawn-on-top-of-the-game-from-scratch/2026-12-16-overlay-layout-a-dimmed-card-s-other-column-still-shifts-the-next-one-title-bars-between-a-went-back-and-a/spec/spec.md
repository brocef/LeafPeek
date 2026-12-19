# Spec: a dimmed card's other column, title bars past a column's end, and a dimmed card's height

Item: three faults from the code review of the layout defects item (request.md). The code is
`leafpeek/host/overlay_layout.py` (line numbers are those at 6baa1f8d); the tests are in `tests/test_overlay_layout.py`.

DRAFT: the sections after "Problem" follow once the fixes have been measured on a copy.

## Problem

Each fault was reproduced on 6baa1f8d with a clock the test moves, 0.1 s a picture.

1. **A dimmed card's other column.** A card with no free place is drawn dimmed in the column the card before it is in
   (`place`, the `choice is None` branch), whatever column it last had. `_hold` returns before it looks at its record when
   there is no place. So a card whose place comes and goes in the second column is drawn in the first and the second by
   turns, and the cards after it move with it: in the trial, x 8 and 116 with every picture for 2 s.
2. **A title bar between a place before a column's end and a last-resort place past one.** `_hold` moves a card to a later
   column at once, and judges whether it still fits in its held column by the end of the place it would move to. A title bar
   held past a chat-box column's end does not fit by the ordinary end, so it leaves at once; the other way, it moves on at
   once. In the trial: (216, 571) and (8, 480) with every picture for 2 s.
3. **A dimmed card's height.** In the same branch, a held height that meets anything is cut to the height now. A card with
   no free place usually meets something already, so its height is never held. In the trial: 300 and 250 by turns, with the
   title bar under it at y 488 and 400 by turns, for as long as its lines change. A card folded for want of room is a title
   bar of fixed height, so this concerns only a card the player unfolded where it has no room.
