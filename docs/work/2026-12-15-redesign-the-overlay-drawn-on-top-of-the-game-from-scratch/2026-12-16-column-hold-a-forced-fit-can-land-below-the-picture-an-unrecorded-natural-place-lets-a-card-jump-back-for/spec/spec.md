# Spec: the column hold, four defects

Item: the three defects from the mid-column line cap item's code review round 1, and the folded title bar found in its
round 2 (request.md). The code is `leafpeek/host/overlay_layout.py`; the tests are in `tests/test_overlay_layout.py`, on a
clock the test moves.

## Capability changes

None. The overlay capability (`apps/overlay`) already says what the player sees; these are defects against it. Design 12.8
gets the two rules that change ("Keep-out areas", and the line cap entry in the decision log).

## What was found on `main` at be81afca

Each was checked with a test on a moving clock, before any change.

1. **A place below the picture: still there.** The line cap change removed the forced fit, but `_fit` itself can return such
   a place. `_start` walks down past anything that reaches below the column's top, the band included, and `end_of` always
   leaves a title bar's room below the start. So a title bar (a card folded by the player or for want of room, or a card
   with no lines) fits at y 776 in a 768 picture, and `inside` lifts it back over the band, dimmed. In the line cap review's
   sweep this is every dimmed card in sweep B (1121 pictures in 400 seeds).
2. **The unrecorded natural place: fixed by the line cap change.** `_hold` now records the natural column when the held one
   no longer fits. A test is added that fails without that record.
3. **A held column index whose x moves: real.** Columns are made as a search needs them, from the column before as it is
   then. A card that finds no room makes every column to the picture's edge, some from columns still empty, so 8 u right of
   an area or of its own width. Those columns stay for the cards after it, at that x. Whether they were made depends on that
   card's search, which can change with each picture, so a later card in the same column index is drawn at two x by turns,
   with no change of index for the hold to count.
4. **A title bar folded for want of room has no column hold.** Its place comes straight from a search, so where the room in
   two columns changes with each picture it goes back and forth between them. A second cause feeds it: a held height that
   would meet what lies below is cut back to the card's height now, so a neighbour's drawn height follows its lines with each
   picture, and with it the room below.

## The changes

- **No place below the picture (1).** `_fit` gives no place when its search has passed the picture's bottom. The band
  reaches to the picture's bottom, so no free place starts that low.
- **Columns made again (3).** When a card is placed in a column, the columns after it that hold no card yet are dropped.
  The next card that needs one makes it again, 8 u right of the cards now in the column before it. A column's x then depends
  only on the cards placed before it and the areas, not on which searches came first.
- **A column hold for folded title bars (4).** Whether a card is folded for want of room is decided from the open search
  alone (as before: a free place open or not). The column hold is then applied to the place of the card as it is drawn: open,
  folded by the player, or its title bar folded for want of room. The rules are the open card's: it goes back to an earlier
  column only once it has wanted to for 3 s and 3 s after its last move; it moves on at once; it never stays where it no
  longer fits. The open places a card folded for room is not drawn at no longer count as moves.
- **Cut back to 8 u above what lies below (4).** A held height that would meet something below the card is cut back to 8 u
  above that thing, never below the card's height now, as at the column's end. The drawn height stays steady while the lines
  change, until the held height shrinks 3 s later.

## What changes on the owner's screen

- A title bar never lands over the band or an area dimmed while there is room in another column.
- A folded title bar, and an open card in a column after one that is folded, stay in place rather than jumping between
  columns with each picture.
- When an area opens just below a card, the card is drawn down to 8 u above it for up to 3 s (a little empty space at its
  bottom), then shrinks to its lines. Before, it shrank at once.
- A folded title bar waits 3 s before going back to an earlier column. On the picture where a card folds for want of room,
  or opens again, it takes its natural place (review round 1): the column it held in its other form is not kept, so its
  title bar never holds the room a later card would open in. At 1366 x 768 and text size 1.5 the long plugin's card opens at
  3.5 s, as before, and stays open when the inventory and player shop open during play.
- A card above whose held height is cut back to 8 u above what lies below keeps up to 16 px more of its column for 3 s, so a
  later card can wait up to 3 s longer to open: at 1366 x 768 and text size 1.5, starting with the inventory and player shop
  closed, the long plugin's card opens at 6.5 s rather than 3.5 s.

## Acceptance criteria

1. A card folded by the player, in a column whose top walks past the band, is placed in the next column at full strength on
   every picture for 2 s, never over the band (defect 1).
2. A card moved at once because its held column no longer fits stays where it went when the held column has room again a
   picture later (defect 2; it passes on `main`, and fails without the record).
3. A card's x in its column does not change while an earlier card folded for want of room alternately finds and does not
   find room open (defect 3).
4. A title bar folded for want of room, whose room in an earlier column comes and goes with each picture, stays in its
   column, and goes back only 3 s after the room has stayed (defect 4).
5. A held height meeting an area below is cut back to 8 u above it (two existing tests updated).
6. Each new test fails without its change. The sweep (scratchpad `hold3/fuzz4.py`, three generators, seeds 0 to 999) shows
   no overlap and nothing past the column's end; fewer pictures over the band, A-B-A moves within 3 s and flips each picture
   than on `main`.
7. The full suite, `check-rules` and `tcw validate` pass.

## Risks

- More holding: a folded title bar can stay in a later column for 3 s while an earlier one has room. This is the same trade
  the open cards' hold makes. Holding it from the column it had open, on the picture where it folded, kept a later card
  folded for 6 s each time the windows opened (review round 1); a change of form now takes the natural place.
- The cut-back leaves up to 3 s of empty space at a card's bottom above an area. The column's end already does this.
- Not changed: a card still moves back at once when its held column is before the column of the card above it, or no longer
  fits; the sweep's few remaining A-B-A moves within 3 s are those, mostly in the first half second, before areas settle.
