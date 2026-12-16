# Spec: a card takes the room above an area in the middle of its column, at fewer lines

Parent: the overlay redesign. Found in review round 2 of the new overlay layout (finding 4). The layout item is merged on
`main` and waits at qa for the owner; this item changes one of its placement rules.

Revised after this item's spec review round 1 (comments/, 2026-12-16): every finding accepted.
Revised again after code review round 1 (review/round-1.md): the column's end follows the same rule as the room above an
area, and the column hold never keeps a card past its column's end; criteria 14 to 16 added.
Revised again after code review round 2 (review/round-2.md): a closed card's held height is cut back to the room's end, not
to its height now, and a card with "N more" open is not cut back at the column's end; criterion 14 changed, criterion 17
added.

## Capability changes

- **Changed: `apps/overlay`** (Draw on top of the game). Its player paragraph gains: a card shows fewer lines to stay above
  something in the middle of its column, rather than going below it or folding. Its Gaps line ("one or two are folded" at
  150%) stays true. At 1366 x 768, two cards are folded for the first 3.5 s after the windows open, then one, as on `main`.
  At the other two sizes one card is folded.
- No taxonomy change: `overlay/keep-out-area` already says what the cards keep clear of.

## Problem

The layout spec says a card's line cap is "the lines that fit there (from where the card starts to the column's end), but
never fewer than 4". The code does exactly that: `_fit` (`leafpeek/host/overlay_layout.py:1251-1262`) picks the cap
against the column's end, and when the card meets something it moves below it at that cap (`:1264-1269`). It never tries
fewer lines that would fit above the thing it met.

So a card with room for 7 lines above an inventory window in the middle of its column is sent below the window. When there
is no room below either, it is folded to its title bar. The reviewer's example (300 x 768 picture, band at 713, an area from
330 down to the band): 180 pixels are free from 142 to 322, enough for 7 lines, yet even a fresh layout folds the card.

The same code has a second, smaller fault. When the card meets two things at once, it jumps below whichever comes first in
the list of obstacles (`_first`, `:1317`), not the one that ends highest, and can skip a free gap between them. Checked on
`main`: a card of 30 + 30 u a line, with areas at 200-210 and 550-560 in that 300 x 768 picture, is placed at y 218 with 10
lines when the higher area is listed first, and folded when the lower one is.

The notices (`_free`, `:1299-1302`) and the dock (`:1060-1061`) move past what they meet in the same way, but for them the
order cannot skip a place that keeps the 8 u gap, so they are left alone (see "Moving past two things at once").

## Goals

- A card takes the first place going down its column where it fits at its fewest lines (4, or all its lines when it has
  fewer). The room above something in the middle of the column counts as a place.
- An area that opens over the middle of a column makes the card above it shorter in place, rather than moving or folding it.
- A card does not hop above and below an area with each picture.
- A card does not move past a free place because of the order its obstacles are listed in.
- The column hold does not add moves: a card whose column changes when the windows first settle still moves once.

## Non-goals

- The column's end, the chat box allowance, `MOST_LINES` (14) and `FEWEST_LINES` (4) stay as they are. How the column's
  end judges a card's lines changes (code review round 1): see "The column's end follows the same rule".
- An open "N more" keeps today's rule: it opens down to the first thing under the card, with no gap (layout review round 2's
  note). Not changed here; what this means above an area is under "N more" above an area.
- Dragged cards, the dimmed card with no place at all, and the fold-for-room rule itself are unchanged.
- No new hold for column changes. The 3-second column hold stays for going back; it no longer keeps a card past its
  column's end (code review round 1).
- The notices and the dock: unchanged.

## Design

### The decision

Yes: a card takes the room above a mid-column area at fewer lines. In order of preference, a card is placed:

1. at the first place going down its column where it fits at its fewest lines or more, showing as many lines (up to 14) as
   fit before the next thing below it or the column's end, whichever comes first going down;
2. else in a later column, then an earlier one (today's search);
3. else folded to its title bar (today's rule).

"Below the area at more lines" is never preferred over "above it at fewer". The reasons:

- **Fewer moves when areas come and go.** Players open and close windows such as the inventory often. When an area opens
  over the middle of the column, the card's top stays where it was and only its bottom rises; when the area goes, it grows
  back. Preferring "below" would move the card's top, and every card after it, each time the area came and went.
- **No wasted room.** Cards keep their order down a column, so room above an area that this card leaves empty can be used by
  no later card.
- **Reading order is kept.** Cards still run in the view's order down each column and then across; the card above the area
  comes before the cards below it.

The cost is a real trade, put to the owner at qa: in a fresh layout with an empty column to the right, a 14-line card may
show 4 lines above an area where `main` shows all 14 in the next column, and the other lines cannot be opened while the
area is there (see "N more" above an area). If the owner rejects it, the smaller fallback is to use the room above only
when the card would otherwise fold; that keeps today's places everywhere else but loses the shortening in place.

### The rule

At each place tried going down a column (`_fit`):

- **Nothing in the way**: the room ends at the column's end, judged as the room above (code review round 1; see "The
  column's end follows the same rule").
- **It meets something that starts below its top** (a keep-out area, a dragged card, the notices or an earlier card): the room
  above runs from its top to 8 u (the gap between cards) above the highest thing it meets, or to the column's end if that
  comes first going down. It is placed there when its fewest lines fit, with as many lines as fit.
- **Otherwise** it moves below the thing it meets that ends highest, plus the 8 u gap, and tries again.

**The column hold.** The room above what a card meets always ends at the column's end, for the column hold too, both for
whether the card fits and for how many lines it shows. (Code review round 1 went further: the hold never places a card past
its column's end on any path, and `force` is gone; see "The column hold never keeps a card past its column's end".) Without
this, a card whose column
changes when the windows first settle (at 0.5 s) is held for 3 s at 4 lines below the inventory, partly past the column's
end, and then moves on: two moves where `main` has one. Checked at 1280 x 720 and 100% in the 150% test's setup: with the
rule as first written, the Debugger went to (376, 398) at 0.5 s, its bottom at 528, 13 u past the column's end at 515, and
moved again to x 836 at 3.0 s, with the long plugin's card moving at both times too. With the column's end counted, each
moves once at 0.5 s, as on `main`. The column hold is for a card that a growing neighbour pushed into the next column, not
for holding a card in a column it never fitted.

**The gap above what a card meets.** The 8 u gap is kept above a thing the card's rectangle meets (its rectangle at the lines
that fit before the column's end, by held height). A card whose rectangle ends short of the thing meets nothing, is placed
as today, and may end nearer it: in criterion 10 the card ends at 548, 2 u above the area at 550. In the same way, a card's
top may sit nearer than 8 u below a second thing it moved past. Both happen on `main` today, and keep-out areas are already
grown by 4 u on every side, so nothing read is covered. So the spec promises 8 u above a thing the card meets, not above
every area.

### Held sizes

- **The lines shown above an area are counted by their heights now, not held heights.** A card's held height (it shrinks only
  after 3 seconds) comes from before the area came. Judged by it, every cap would look as tall as the card was before, the card
  would leave, fold for want of room, and come back 3 seconds later: two moves instead of one change of height. The Cards rule
  already cuts a held height back where it would meet what lies below ("A held height never carries a card onto what lies
  below it").
- **Whether the card fits above at all is judged by its fewest-lines height, held** like its other sizes: it grows at once
  and shrinks only after it has been smaller for 3 seconds. So a card whose first lines grow taller than the room goes below
  at once (it cannot cover the area), and goes back above only after they have been short enough for 3 seconds. Without this,
  a card whose first lines changed height with each picture, right at the edge of the room, would hop above and below the
  area with each picture.
- This held fewest-lines height is dropped whenever the card's open heights are (`_forget_open`, `:1144`): while it is folded,
  by the player or for want of room. A card the player unfolds is judged by its lines now (layout review round 3's rule).

Other causes of hopping are already held: an area counts only after 0.5 seconds and is kept clear for 3 seconds after it
goes; the cards above it grow at once and shrink after 3 seconds.

### The column's end follows the same rule (code review round 1)

This section first said the column's end keeps its own rule (held height; fold for 3 s when the room shrinks). Code review
round 1 found that untrue whenever a card's held height reached the band, which is the column's end in every column right
of the chat box: the band is something the card meets, so the room above it applied. The decision, made then: one rule.

- **Where nothing is in the way**, the card's room ends at the column's end. Whether it fits there is judged by its held
  fewest-lines height, and how many lines it shows by their heights now, exactly as above an area. When the room at the
  column's end shrinks, the card gets shorter in place, down to its fewest lines, and folds only when fewer than those fit.
- **A held height never carries a closed card past its column's end**, as it never carries it onto what lies below. At the
  column's end it is cut back to the room's end (code review round 2), not to the card's height now, so the card keeps a
  steady height there while its lines' heights change from picture to picture; cut back to its height now, it would follow
  them on every picture for 3 s. Where it meets what lies below, it is still cut back to its height now, as on `main`.
- **A card with "N more" open is not cut back at the column's end** (code review round 2). It shows its lines down to the
  band, past the column's end, on purpose; only what lies below it (the band included) limits its held height. Cut back at
  the column's end, its height followed its height now on every picture for as long as "N more" stayed open.
- Checked with card "a" growing from 60 to 250 at 1 s above the 14-line card "b" in a 300 x 768 view: "b" stays at y 400
  and shows 6 lines at once, drawn 163 tall (to the column's end at 563) until its held height shrinks at 4.0 s and 150
  after, where it folded at 1.0 s and opened at 6 lines at 4.2 s before. The test that
  pinned the fold (`test_a_card_folded_for_room_unfolds_once_it_fits_at_fewer_lines`) now pins this
  (`test_a_card_whose_room_shrinks_at_the_column_s_end_gets_shorter_in_place`).

### The column hold never keeps a card past its column's end (code review round 1)

The hold used to place a card in its held column at 4 lines even past the column's end (`force`). The room above now
creates places `main` did not have, and the review found a card kept in its first column past its end, into the chat box
allowance, then moved at 3 s: two moves. The decision: the hold never places a card past its column's end, on any path. A
card that no longer fits in its column moves on at once, and that counts as its last change of column; it goes back to an
earlier one, as before, only after it has fitted there for 3 s and 3 s after its last change. Since the search tries the
card's own column before later ones, a card whose natural place is in a later column never fits in its own, so the hold now
only ever keeps a card from going back too soon.

### "N more" above an area

Above an area, "N more" shows nothing more. The closed card already ends 8 u above the area, and an open "N more" opens down
to the area's top with no gap; open and closed heights are the same at the same cap ("Fewer" is as tall as "N more"). So
opening gains at most 8 u, less than a line: a 30-line card above an area at 330 shows 7 lines and is 170 tall both closed
and open. What the player sees: the button changes from "N more" to "Fewer", and nothing else. The hidden lines can be seen
only once the area goes, or by dragging the card.

### Moving past two things at once

When a card moves past what it meets, it moves past the one that ends highest (the one it can leave soonest). Any place
before that still meets that thing, so no free place is skipped.

The notices and the dock keep the order they have. For a box of fixed size, the order cannot skip a place that keeps the
gap: the box already reached the further thing B where it met both, and it is no shorter further down, so every place
below the nearer thing still meets B until it is past B's bottom. The only places the order can pass over lie within 8 u
below B. A search of 300,000 random cases on `main` found none that kept
the gap. Only the card can be skipped past a real gap, because it gets shorter lower in the column.

### What changes on the owner's screen

Run against the layout tests with a prototype of this rule (the review's copy with the column hold fix; not committed), the
layout and host tests pass. The 150% test's cards change at two sizes: the long plugin's card, folded today, is open at 1280
x 720 (10 lines, in the third column) and at 1024 x 768 (9 lines, below the inventory). The Debugger stays folded at 150% at
every size. At 1280 x 720 and 100%, the cards move exactly as on `main`: once each, at 0.5 s.

## Acceptance criteria

Each has a test in `tests/test_overlay_layout.py`, on a clock the test moves (no sleeps). Criteria 1 to 10 and 12 were run
against the prototype and give these numbers. On `main` each of them fails except criteria 3 and 12, which guard the rule's
other side. "Fresh layout" means one call to `Layout().place`. Cards of 14 lines are `_fourteen()`: 30 + 20 u a line, 110
tall at 4 lines.

1. **The reviewer's example.** A 300 x 768 picture, band at 713, an area from 330 to 713. A fresh layout places the 14-line
   card at (8, 142), 7 lines, 170 tall, not folded and not dimmed.
2. **Above at fewer lines rather than below at more.** A 300 x 1000 picture, band at 950 (the column ends at 800), an area
   from 330 to 340. The card is placed at y 142 with 7 lines, not at y 348 with 14.
3. **Below when the room above is too small.** In criterion 1's picture with an area from 240 to 260 instead (90 u above it,
   less than 110), the card is placed at y 268 with 13 lines. A card of 2 lines (70 tall) is placed above it, at y 142.
4. **An area opening over the column shortens the card in place.** A 14-line card in the 300 x 768 picture; an area from 330
   to 713 is there from 1 s to 5 s. At every picture the card's top is at 142, it is never folded or dimmed, and it never
   meets the area. Its changes are exactly: 14 lines at 0 s, 7 lines at 1.0 s (drawn 170 tall, not its held 310), 14 lines at
   5.0 s.
5. **It does not hop with its first lines.** In the 300 x 768 picture, an area from 270 to 290 (120 u of room above it, from
   142 to 262). A 14-line card whose 4-line height is 110 at 0 s, then 130 and 110 by turns every 0.1 s until 1.9 s (130 at
   the odd tenths), then 110. It is above the area (y 142, 4 lines) at 0 s, below it (y 298) from 0.1 s, and above it again
   at 5.0 s (3 s after its 4-line height last dropped, at 2.0 s), not sooner.
6. **Cards keep their order.** In criterion 2's picture, two 14-line cards "a" and "b": "a" at y 142 with 7 lines, "b" below
   the area at y 348 with 14 lines.
7. **Items count, not only areas.** A card dragged to (8, 330), 100 tall: a fresh layout places a 14-line card at y 142 with 7
   lines.
8. **"N more" open above an area shows nothing more.** A 30-line card (30 + 20 u a line, "Fewer" as tall as "N more") with
   "N more" open in criterion 1's picture is placed at y 142, drawn open, with 7 lines and 170 tall: the same lines and
   height as when it is closed. Its bottom is at or above 330.
9. **A card the player unfolds is judged by its lines now.** In criterion 5's picture, the card's 4-line height is 130 at
   0 s (it is below the area), the player folds it at 0.5 s, its 4-line height drops to 110 at 1 s, and the player unfolds
   it at 1.2 s: it is placed above the area, at y 142 with 4 lines, at 1.2 s.
10. **No free place skipped for the order the obstacles are listed in.** A card of 30 + 30 u a line, with areas at 200-210
    and 550-560 in the 300 x 768 picture, is placed at y 218 with 10 lines whichever area is listed first.
11. **The 150% test.** `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` still passes at every size and text
    size, and at 150% the long plugin's card is open at 1280 x 720 and 1024 x 768. Its docstring gives the time it checks
    (1 s): at that time two cards are folded at 1366 x 768 and one at the other two sizes. At 1366 x 768 the long plugin's
    card opens at about 3.5 s, as on `main`.
12. **The column hold adds no move.** In the 150% test's setup at 1280 x 720 and 100% text size, with the inventory open,
    traced every 0.1 s from 0 to 4 s: each card changes place at most once (the Debugger to x 836 and the long plugin's card
    to x 376, both at 0.5 s, as on `main`), and the Debugger is never drawn with its bottom past its column's end (515 in
    the column at x 376).
13. **Everything else holds.** `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, `tcw validate`
    reports no errors.
14. **The column's end shortens a card in place** (code review round 1). Card "a" grows from 60 to 250 at 1 s above the
    14-line card "b" in the 300 x 768 picture: "b" changes exactly at 0 s (14 lines) and 1.0 s (6 lines), and is drawn at
    (8, 400), never folded: 163 tall (cut back to the column's end at 563) from 1.0 s to 4.0 s, 150 tall after (code review
    round 2). With its lines 20 or 26 tall on alternate pictures, it is drawn 163 tall at every picture from 1.0 s to 4.0 s,
    never past 563.
15. **The column hold never keeps a card past its column's end** (code review round 1). In a 600 x 768 picture, "a" 198
    tall and the 14-line "b"; from 0.5 s an area at (0, 360, 180 x 135) and a shop from x 300, 382 down to the band. "b" is
    never drawn with its bottom past 563, never folded, dimmed or on an area, and moves once, at 0.5 s, to (216, 142).
16. **The 8 u gap above what a card meets** (code review round 1). An area from 316 to the band in the 300 x 768 picture:
    the 14-line card is placed at (8, 142) with 6 lines, 150 tall (7 lines would end at 312, past 308).
17. **An open "N more" keeps its held height past the column's end** (code review round 2). A 28-line card with "N more" open,
    alone in the 300 x 768 picture's column, reaches past 563 toward the band; with one line wrapping on every other picture,
    its height changes at most once in 4 s.

## Risks

- **A short card above an area.** A 14-line card may show only 4 lines above an inventory window when 14 would have fitted
  below it or in an empty next column, and "N more" cannot show the rest while the area is there. This is the decision; the
  owner judges it at qa, with the fallback above if the answer is no.
- **The held fewest-lines height can keep a card below an area for 3 seconds** after its first lines become short again. This
  is the steadying asked for, and matches the other held sizes.
- **The holds add up.** A card whose first lines grow 20 u for a single picture at 1.0 s leaves the room above and returns at
  7.2 s: 3 s for the held fewest-lines height, then 3 s for the column hold. The existing back-after-three-seconds test
  accepts the same kind of adding up (back at 7.0 s).
- **Held fewest-lines heights are never removed for a plugin that is turned off**, the same as every other held size today.
  A plugin turned back on is judged by its old value for up to 3 s.
- **Two measures in one decision** (held height for "fits at all", height now for "how many lines"). The tests for criteria 4
  and 5 pin each one, so a later change that swaps them fails.
- **Dragging a LeafPeek card slowly up the column.** The card above it shortens line by line with each picture, then jumps
  below once fewer than 4 lines fit; dragged cards are not steadied. Seen only in play (QA plan).
