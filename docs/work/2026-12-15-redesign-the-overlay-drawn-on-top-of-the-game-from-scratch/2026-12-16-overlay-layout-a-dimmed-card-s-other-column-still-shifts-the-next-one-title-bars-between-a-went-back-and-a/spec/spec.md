# Spec: a dimmed card's other column, title bars past a column's end, and a dimmed card's height

Item: three faults from the code review of the layout defects item (request.md). The code is
`leafpeek/host/overlay_layout.py` (line numbers are those at 6baa1f8d); the tests are in `tests/test_overlay_layout.py`.

## Capability changes

None. The overlay capability (`apps/overlay`) already says what the player sees; these are faults against it.

## Problem

Each fault was reproduced on 6baa1f8d with a clock the test moves, 0.1 s a picture.

1. **A dimmed card's other column.** A card with no free place is drawn dimmed in the column the card before it is in
   (`place`, line 1296), whatever column it last had. `_hold` returns before it uses its record when there is no place
   (line 1403). So a card whose place comes and goes in the second column is drawn in the first and the second by turns,
   and the cards after it move with it: in the trial, x 8 and 116 with every picture for 2 s.
2. **A title bar between a place before a column's end and a last-resort place past one.** `_hold` moves a card to a later
   column at once (line 1417), and judges whether it still fits in its held column by the end of the place it would move
   to. A title bar held past a chat-box column's end does not fit by the ordinary end, so it leaves at once; the other way,
   it moves on at once. In the trial: (216, 571) and (8, 480) with every picture for 2 s.
3. **A dimmed card's height.** In the same branch (line 1304), a held height that meets anything is cut to the height now.
   A card with no free place usually meets something already, so its height is never held. In the trial: 300 and 250 by
   turns, with the title bar under it at y 488 and 400 by turns, for as long as its lines change. A card folded for want of
   room is a title bar of fixed height, so this concerns only a card the player unfolded where it has no room.

## Goals

- A card that loses its place is dimmed where it was, and takes its place again without moving back and forth.
- A title bar does not go back and forth between a place before a column's end and one past it.
- A dimmed card's height is held like any other, and does not move the cards below it with each picture.

## Non-goals

- Where a dimmed card is drawn down its column: still its next slot there, kept inside the picture.
- Cards moved by an area that comes or goes, or by the width of a card before them. Those have their own rules.
- Whether a card goes back 3 s after it first wanted to, although it had no place at all for a part of that time. `_hold`
  keeps that wait running, as before.
- Any change to the times, the order of the cards, or which card folds.

## Design

All three use the holding rules the layout has (design 12.8): a card keeps its column for 3 s, and a size shrinks after 3 s.

- **(1) Dimmed in its held column.** A card with no free place is drawn dimmed in the column its record holds, made again
  if need be. It is drawn in the column of the card before it, as now, when it has no record or is too wide for that column
  inside the picture; that column is then recorded. The cards after it go on from its column, as after a placed card. When
  its place comes back, `_hold` decides as for any card.
- **(2) Held by the end it was placed by.** The layout remembers which title bars sit past their column's end. While one
  still fits there, past that end, it keeps its column for 3 s before it goes to any other column, earlier or later. It
  leaves at once when it no longer fits, or when its place there is no longer past the end; the ordinary rule then decides.
  A title bar still goes to a last-resort place at once when it has no other, so a card is never dimmed for longer.
- **(3) Cut only by what it would newly meet.** A dimmed card keeps its held height unless that height meets something its
  height now does not. It is then cut back to 8 u above the thing below, or to the picture's bottom, and never below its
  height now. Only heights it needed while dimmed count: an earlier review of the layout item decided that a card that loses
  its place keeps no height from while it had room, and a test holds that. (Added while implementing: the trial broke it.)

### What changes on the owner's screen

Only in a crowded picture, where a card has no place or a title bar lies over the chat box:

- Cards stop jumping between columns while a place comes and goes.
- A title bar over the chat box can stay there up to 3 s after a better place opens. This is the hold's existing trade.
- A dimmed card can lie in another column than before, so it can lie over the status bar's band where it lay over an area,
  or the other way round.
- A dimmed card the player unfolded can show a little empty space at its bottom for 3 s.

## The sweep

No `fuzz5.py` is left, and the records do not give its pictures' contents. It is rebuilt in the scratchpad from what they
say: 200 pictures of 0.1 s a seed, areas through `Steady`, generator A (few cards), B (cards whose lines change by turns)
and C (4 to 7 taller cards). Its counts cannot be compared with the old records', only before with after. It differs in:

- generator D, new: narrow and wide cards, larger areas and more cards the player unfolded, so that these faults are common;
- both versions of the layout see the same pictures, and each seed is compared, so that a case that got worse is listed;
- extra counts: y going back within three pictures, a dimmed card's height changes, and full-strength cards meeting dimmed
  ones.

Found on a trial copy, seeds 0 to 999: every scene whose drawings differ has a dimmed card, or a title bar past a chat-box
column's end, at the first picture that differs.

## Acceptance criteria

1. While an earlier card alternately has no place at all and a place in another column, it and the card after it keep
   their x after the first move, for 2 s of pictures 0.1 s apart (fault 1).
2. While a title bar alternately has a place before an earlier column's end and only one past a later column's end, it stays
   at the latter, and goes back 3 s after the former stays (fault 2). The same with the place before the end in a later
   column. A title bar whose place is no longer past the end is not held by this rule.
3. A card the player unfolded, dimmed, whose height goes back and forth between 300 and 250, keeps 300 until 3 s after it
   last needed it, and the title bar below it keeps its y (fault 3). A held height that would newly meet an area is cut to
   8 u above it. One pushed up from the picture's bottom keeps its height too.
4. Each new test fails on 6baa1f8d, and with its own change taken out.
5. The sweep, four generators, seeds 0 to 999, before and after: no overlap at full strength and nothing past a column's
   end; returns within 3 s and flips no higher in any generator; scenes that got worse are explained in the round. Every
   scene whose drawings differ has a fault's condition at the first difference.
6. The existing tests of the layout and the overlay pass unchanged; `check-rules` and `tcw validate` pass.

## Risks

- A dimmed card takes room, so drawn in another column it can take the place of a card after it, or free one.
- A card held for 3 s can meet the next change of the picture in its old place and move once more than before.
- The counts of title bars over the chat box rise, since that is where they are now held.

## QA plan

There is no new feature; qa confirms steadier drawing. It needs no account and no game: the tests and the sweep draw made-up
pictures.

1. *A card loses its place and gets it back.* It fades where it is and comes back there; the cards beside it do not jump.
2. *A crowded screen, with a title bar over the chat box.* The title bar stays put, and goes to a better place about 3 s
   after one opens.
3. *A card unfolded from its chip where there is no room, whose lines change.* Its bottom edge and the title bar below it
   stay still, and it gets shorter after 3 s.
4. *Did not change:* with the built-in plugins at every tested window size and at 100% and 150% text size, the cards lie
   where they did.

Not tested: the live game, and Windows on this branch (the layout is the same code there).
