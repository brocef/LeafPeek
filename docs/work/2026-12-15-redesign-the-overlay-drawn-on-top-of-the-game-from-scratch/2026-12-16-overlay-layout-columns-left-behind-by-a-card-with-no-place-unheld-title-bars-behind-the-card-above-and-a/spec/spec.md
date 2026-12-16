# Spec: columns left behind, unheld title bars behind the card above, and title bars past a chat-box column's end

Item: the three notes from the column-hold item's code review round 1 (request.md). The code is
`leafpeek/host/overlay_layout.py`; the tests are in `tests/test_overlay_layout.py`, on a clock the test moves.

## Capability changes

None. The overlay capability (`apps/overlay`) already says what the player sees; these are defects against it. Design 12.8
gets the rules that change ("Keep-out areas", and a bullet in the line cap entry of the decision log).

## What was found on `main` at 80f07d4e

Each was checked with a test on a moving clock, before any change. All three are real.

1. **Columns left behind by a card with no place: real.** A card with no free place, even for its title bar, is drawn
   dimmed in its column, but its column's `widest` is not set and the columns its search made are kept. A later card's
   column then has an x that depends on that search: in the test, a 100-wide card in its third column was drawn at 524 and
   424 by turns, with no change of column index for the hold to count.
2. **No hold for a title bar behind the card above: real.** `_hold` moves a card at once when its held column lies before
   the card above's ("cards keep their order"). Where the card's natural place also went back behind the card above, the
   order is not kept either way, and its title bar went between two earlier columns with each picture as the room in one
   came and went (fuzz4 C seed 1045: 8, 381, 8).
3. **Title bars past a chat-box column's end: real.** `end_of` keeps a column's end no higher than its top plus a title
   bar, and `_start` counts the cards placed in the column, so the end moves down with each card. Any number of title bars
   could stack under a card that fills a column over the chat box (seed 1045: four, from 571 down to 691, in a column that
   ends at 563).

## The changes

- **(1)** The dimmed card with no place counts in its column's `widest`, and the empty columns after it are dropped, as
  after a placed card. Where the card's place, when it has one, is in the column it is drawn dimmed in, the next column is
  then 8 u right of it whether or not it had a place. Where that place would be in another column, the next column's x can
  still change with it (review round 1, finding 1); that is a separate item.
- **(2)** The "before the card above, so move at once" rule applies only when the natural place did not go back. A card
  whose natural place went back is held by the usual rule: it goes back further only after 3 s, it never stays where it no
  longer fits. (Review round 1 found that the rule never decided anything once this holds: a natural place that did not go
  back is never in an earlier column than the held one. Implement round 2 removed it, so a later column moves at once and
  an earlier one is held.)
- **(3)** A column's end is computed from its top counting only what was placed before the cards (the areas, the band, the
  dock, the notices, dragged cards). A title bar fits where its top lies before that end, so one title bar may reach past
  the end by less than its height, and no second one starts below it. A title bar with no place before any column's end
  is then placed past a chat-box column's end, down to the band, as its last resort, before being drawn dimmed.

Why not the whole title bar before the end: that folds the long plugin's card at 1366 x 768 and 150% text size, where the
Debugger's title bar (folded for want of room) sits at 531.5 and reaches 4.5 px past the end at 563. Required to end there,
it goes to the next column and takes the room the long card opens in. One title bar 4.5 px over the chat box (which is not
read) costs the player less than a folded card.

Why the last resort: without it, the title bars that used to stack past the end, where no column had room, were drawn
dimmed in their first slot instead, which usually lies over the band: the sweep's generator C went from 4713 pictures over
the band to 7001. The chat box is not read; the band is. With it, the title bar goes past the end only where it has no
other place, and fewer pictures than on `main` have anything over the band.

## What changes on the owner's screen

- Under a column over the chat box that is full, no title bars pile up past its end while another column has room; they go
  there instead. Only where no column has room do they go past the end, over the chat box, and then rather than dimmed
  over the status bar.
- A folded title bar that went back behind the card above stays in its column for 3 s rather than jumping for a picture.
- After a card with no place at all, the next columns stay at the same x, where the card's place, when it has one, is in
  the column it is drawn dimmed in. A card whose place would be in another column can still move the next column.
- The built-in plugins at every size and text size are placed as before.

## Acceptance criteria

1. A card's x in its column stays the same while an earlier card alternately has no place at all and a place in the column
   it is drawn dimmed in (defect 1). Where that place would be in another column, the later card's x can still change; that
   case is left to a separate item (review round 1, finding 1).
2. A title bar that went back behind the card above stays in its column while the room in an earlier column comes and goes,
   and goes there only once that room has stayed for 3 s (defect 2).
3. A title bar never starts past a chat-box column's end below the card above; one whose top lies before the end still
   fits; a column whose top an area pushes below its end still has room for a title bar; with no room before any column's
   end, a title bar goes past a chat-box column's end rather than dimmed (defect 3).
4. Each new test fails with its change taken out. The sweep (fuzz4, three generators, seeds 0 to 999) shows no overlap and
   nothing past the column's end; title bars starting past a chat column's end only as the last resort (far fewer); and
   moves, pictures over the band, A-B-A moves within 3 s and flips no higher than on `main`.
5. The full suite, `check-rules` and `tcw validate` pass.

## Risks

- More holding behind the card above: a title bar can stay 3 s in a column behind the card above while an earlier one has
  room. It was already behind the card above, so no order is lost.
- A title bar can now land in a column further right, or further back, where before it sat under the card above past the
  end. The sweep counts moves and A-B-A moves before and after.
