# Spec: a card that was hidden or dragged comes back without its old column and sizes

Decisions from the orchestrating session, 2026-12-18 (the request's open question):
- a card missing for up to 3 s counts as the same one and keeps its column, width, height and fold, the time the layout already
  holds things;
- after that, all of its memory is dropped;
- a card the player drags drops it at once;
- the time is the one the layout is given, not a clock of its own.

## Capability changes

None: the overlay draws more steadily, as its record already says.

## Problem

`Layout` (`leafpeek/host/overlay_layout.py:1164-1170`) keeps, for each card by name:
- its held width (`widths`);
- its held heights (`heights`, under `_held_key`, `_least_key` and the dimmed key);
- its column, with since when (`_columns`);
- whether it is folded for want of room (`_for_room`).

None is dropped when the card is missing from a picture or is dragged. Only what the dimmed-card item added, `_dimmed` and
`_past_end`, is dropped then (`:1183-1189`). A card that comes back minutes later is therefore drawn at its old height for 3 s,
held in an old column, or folded for room it no longer lacks.

## Goals

1. A card missing from the pictures, or drawn where the player dragged it, for less than 3 s keeps everything above, as today.
2. From 3 s after it was last placed by the layout, a missing card's memory is dropped. It comes back as a new card.
3. A card the player drags drops its memory at that picture. While it is dragged, only its own held width and height for its
   dragged place are kept. When it comes back into the layout, it drops them again and comes back as a new card.
4. `_dimmed` and `_past_end` are dropped at once, as today.

## Non-goals

- How long `Steady` holds areas, and the 3 s holds themselves.
- A plugin that restarts with its cards renamed (another name is another card).

## Design

- `Layout` keeps `_last_seen`, by name: the time of the card's last picture, placed or dragged, and whether it was dragged
  there. At each `place`, a card whose last picture was 3 s ago or more is forgotten: its width, every height held under its
  name, its column, its fold for room, and its entry. So is a card dragged now that was placed by the layout at its last
  picture, or the other way round, even when it was missing between the two.
- Times are the pictures'. A card on the picture now whose last picture was 3 s ago, because pictures stopped, is forgotten
  too, as a card missing for that time would be.

Amended in implement round 2, after the independent review: the first design kept the time of the last placing only, and the
cards dragged at the last picture only. A dragged card that went missing was then never forgotten, and a drag that ended
while the card was missing went unnoticed.
- `Held.forget_card(name)` drops every key that is the name or a tuple starting with it.

## Acceptance criteria

1. A card placed at 400 tall, missing for 2.9 s, then back needing 250, is drawn 400 tall, and in its old column. Missing for
   3 s, it comes back at 250, in its natural column.
2. A card folded for want of room, missing for 3 s, comes back open where it has room.
3. A card dragged and then given back to the layout comes back at its height now, not one held before or during the drag.
   While dragged, it is drawn at its height then, not one held from before the drag.
4. A card missing for one picture changes nothing, as before.
5. Each new test fails on origin/main 8d23b6d1. The existing layout and overlay tests pass unchanged.
6. The sweep, before and after, gives no more moves or size changes than before, except where cards come back after 3 s or
   from a drag; the numbers are in the round.

Not a criterion: a card held in a later column while an earlier one has room. Its hold ends 3 s after it first wanted to move
back, and it is not missing for less than that, so it already comes back to its natural column; no test can fail today.

## Risks

- A card missing for just over 3 s (a plugin restarting slowly) can come back at another place. That is the agreed limit.
