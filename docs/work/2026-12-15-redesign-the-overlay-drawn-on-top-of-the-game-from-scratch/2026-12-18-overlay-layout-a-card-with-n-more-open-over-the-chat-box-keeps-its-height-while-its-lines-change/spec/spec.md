# Spec: a card with "N more" open over the chat box keeps its height while its lines change

Decisions from the orchestrating session, 2026-12-18: such a card holds its height for 3 seconds like the others, and is never cut
back to its column's end and drawn past it by turns.

## Capability changes

None: the overlay draws more steadily, as its record already says.

## Problem

`Layout.place` (`leafpeek/host/overlay_layout.py:1345-1353`) holds each card's height under `_held_key`: its name, whether it is
folded, and whether the player opened its "N more" (`:1620-1623`). That key does not change as the card's lines cross the number
it shows closed, so the height is meant to be held across that change (test
`test_an_open_n_more_keeps_its_height_while_its_lines_go_back_and_forth_across_its_cap`).

But the held height is cut back to the column's end only when the card is not drawn open (`if h > rect.height and not opened`):
- open (more lines than its cap), it reaches down to the band, past the end of a column over the chat box;
- with its lines back at its cap or fewer, it is drawn closed, and the same held height is cut back to the column's end.

So in a column over the chat box, where the end lies 150 u above the band, a card whose lines go back and forth across its cap
is drawn tall and cut short by turns, and the card below it moves each time.

## Goals

1. A card whose player opened "N more" keeps its held height past its column's end whether or not it is drawn open at that
   picture, down to the band, as an open card does. It shrinks 3 s after it last needed that height, as every held height does.
2. Nothing else changes. A held height never carries a card onto what lies below it, and a card the player has not opened is
   still cut back at the column's end.

## Non-goals

- A card's height when the player opens or closes "N more" (a new key, as today).
- Cards dimmed for want of any place (`_keep_dimmed_height`), and dragged cards.

## Design

In `place`, a card whose "N more" the player opened (`box.more_open`), drawn closed at this picture, has its held height cut
at the later of the column's end and the band (`end_at_band`), not at the column's end alone. Over the chat box that is the
band, where its open drawing reaches; right of it, the column's end, as before. Drawn open, it is not cut there, as before.
The rest of the cut, 8 u above anything the held height would meet, stays as it is. A card folded for want of room (`box` is
then folded, with `more_open` off) is cut as before.

Amended in implement round 1: the first design skipped the cut for `box.more_open` altogether. The sweep found that this made
new flips below the chat box and right of it (the round says how).

## Acceptance criteria

1. In a column over the chat box (band at 713, so the column ends at 563), a card with "N more" open whose lines go 24, 14, 24,
   14 with each picture is drawn at one height for 4 s. The card below it in the column keeps its y. A test fails on
   origin/main 8d23b6d1.
2. After the lines stay at 14 for 3 s, the card shrinks to its closed height.
3. A card without "N more" open, under the same changes, is cut back at the column's end as before.
4. The existing layout and overlay tests pass unchanged.
5. The sweep, before and after, gives no more moves or size changes of any card than before, except what this item changes;
   the numbers are in the round.

## Risks

- A card can lie over the chat box for up to 3 s longer after its lines drop. It already does while it is open.
