# Spec: a card takes the room above an area in the middle of its column, at fewer lines

Parent: the overlay redesign. Found in review round 2 of the new overlay layout (finding 4). The layout item is merged on
`main` and waits at qa for the owner; this item changes one of its placement rules.

## Capability changes

- **Changed: `apps/overlay`** (Draw on top of the game). Its player paragraph gains: a card shows fewer lines to stay above
  something in the middle of its column, rather than going below it or folding. Its Gaps line ("one or two are folded" at
  150%) stays true: at 1366 x 768 two cards are still folded, at the other two sizes one.
- No taxonomy change: `overlay/keep-out-area` already says what the cards keep clear of.

## Problem

The layout spec says a card's line cap is "the lines that fit there (from where the card starts to the column's end), but
never fewer than 4". The code does exactly that: `_fit` (`leafpeek/host/overlay_layout.py:1251-1262`) picks the cap
against the column's end, and when the card meets something it moves below it at that cap (`:1264-1269`). It never tries
fewer lines that would fit above the thing it met.

So a card with room for 7 lines above an inventory window in the middle of its column is sent below the window. When there
is no room below either, it is folded to its title bar. The reviewer's example (300 x 768 picture, band at 713, an area from
330 down to the band): 180 pixels are free from 142 to 322, enough for 7 lines, yet even a fresh layout folds the card.

The same code has a second, smaller fault of the same kind. When the card meets two things at once, it jumps below
whichever comes first in the list of obstacles (`_first`, `:1317`), not the one that ends highest, and can skip a free gap
between them. Checked on `main`: a card of 30 + 30 u a line, with areas at 200-210 and 550-560 in that 300 x 768 picture,
is placed at y 218 with 10 lines when the higher area is listed first, and folded when the lower one is. The notices
(`_free`, `:1299-1302`) and the dock (`:1060-1061`) move past what they meet the same way. A search of `leafpeek/` for this
pattern (`hit.bottom`, `hit.right`, `_first(`) finds these three places and no others; the other uses of `_first` only ask
whether something is met.

## Goals

- A card takes the first place going down its column where it fits at its fewest lines (4, or all its lines when it has
  fewer). Above something in the middle of the column counts, exactly as the space above the column's end does today.
- An area that opens over the middle of a column makes the card above it shorter in place, rather than moving or folding it.
- A card does not hop above and below an area with each picture.
- Nothing moves past a free place because of the order its obstacles are listed in.

## Non-goals

- The column's end, the chat box allowance, `MOST_LINES` (14) and `FEWEST_LINES` (4) stay as they are.
- An open "N more" keeps today's rule: it opens down to the first thing under the card, with no gap (layout review round 2's
  note). Not changed here.
- Dragged cards, the dimmed card with no place at all, and the fold-for-room rule itself are unchanged.
- No new hold for column changes; the 3-second column hold stays as it is.

## Design

### The decision

Yes: a card takes the room above a mid-column area at fewer lines. In order of preference, a card is placed:

1. at the first place going down its column where it fits at its fewest lines or more, showing as many lines (up to 14) as
   fit before the next thing below it or the column's end, whichever is higher;
2. else in a later column, then an earlier one (today's search);
3. else folded to its title bar (today's rule).

"Below the area at more lines" is never preferred over "above it at fewer". The reasons:

- **It is the rule the column already has.** At the column's end, a card shows 4 to 14 lines where it is rather than starting
  a new column where it would show 14. An area in the middle of the column is treated the same way.
- **Fewer moves.** When an area opens over the middle of the column, the card's top stays where it was and only its bottom
  rises; when the area goes, it grows back. Preferring "below" would move the card's top, and every card after it, each time
  the area came and went.
- **No wasted room.** Cards keep their order down a column, so room above an area that this card leaves empty can be used by
  no later card.
- **Reading order is kept.** Cards still run in the view's order down each column and then across; the card above the area
  comes before the cards below it.
- **"N more" shows the rest.** A card shortened above an area counts its hidden lines, and opening "N more" shows the lines
  that fit below its place, as now.

### The rule

At each place tried going down a column (`_fit`):

- **Nothing in the way**: as today. The cap is the most lines that fit before the column's end, never fewer than its fewest.
- **It meets something that starts below its top** (a keep-out area, a dragged card, the notices or an earlier card): the room
  above runs from its top to 8 u (the gap between cards) above the highest thing it meets, or to the column's end if that is
  higher. It is placed there when its fewest lines fit, with as many lines as fit.
- **Otherwise** it moves below the thing it meets that ends highest, plus the 8 u gap, and tries again.

With `force` (the column hold placing a card in its held column), the column's end does not count, as today, but the room
above what it meets does: it is still never placed on a keep-out area.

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

### Moving past two things at once

Wherever a card, the notices or the dock moves past what it meets, it moves past the one it can leave soonest: going down,
the one that ends highest; going right (the dock), the one whose right edge is leftmost. Any place before that still meets
that thing, so no free place is skipped.

### What changes on the owner's screen

Run against the layout tests with a prototype of this rule (not committed), every test passes. The 150% test's cards change
at two sizes: the long plugin's card, folded today, is open at 1280 x 720 (10 lines, in the third column) and at 1024 x 768
(9 lines, below the inventory). The Debugger stays folded at 150% at every size. At 1280 x 720 and 100%, before the areas
have settled for a second, the Debugger is held in its column at 4 lines below the inventory for up to 3 seconds instead of
moving straight on: the column hold's forced place now succeeds where a held height used to defeat it.

## Acceptance criteria

Each has a test in `tests/test_overlay_layout.py`, on a clock the test moves (no sleeps). Criteria 1 to 9, and
criterion 10's card, were run against the prototype and give these numbers. On `main` each of them fails except criterion 3,
which guards the rule's other side; the notices' and the dock's parts of criterion 10 were not prototyped. "Fresh layout" means one call to
`Layout().place`. Cards of 14 lines are `_fourteen()`: 30 + 20 u a line, 110 tall at 4 lines.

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
8. **"N more" open above an area.** A 30-line card (30 + 20 u a line, "Fewer" as tall as "N more") with "N more" open in
   criterion 1's picture is placed at y 142, drawn open, and its bottom is at or above 330.
9. **A card the player unfolds is judged by its lines now.** In criterion 5's picture, the card's 4-line height is 130 at
   0 s (it is below the area), the player folds it at 0.5 s, its 4-line height drops to 110 at 1 s, and the player unfolds
   it at 1.2 s: it is placed above the area, at y 142 with 4 lines, at 1.2 s.
10. **No free place skipped for the order obstacles are listed in.** A card of 30 + 30 u a line, with areas at 200-210 and
    550-560 in the 300 x 768 picture, is placed at y 218 with 10 lines whichever area is listed first. The notices, with two
    things below the dock listed lower one first, take the gap between them when they fit there; the dock, with two things on
    its row listed right one first, takes the gap between them when it fits there.
11. **The 150% test.** `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` still passes at every size and text
    size, and at 150% the long plugin's card is open at 1280 x 720 and 1024 x 768. Its docstring says so.
12. **Everything else holds.** `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, `tcw validate`
    reports no errors.

## Risks

- **A short card above an area.** A 14-line card may show only 4 lines above an inventory window when 14 would have fitted
  below it. This is the decision, and the same trade the column's end already makes; the owner judges it at qa.
- **The forced column hold now succeeds more often** (What changes on the owner's screen): a card can sit at 4 lines in its
  held column for up to 3 seconds before moving on. That is what the hold was written to do.
- **The held fewest-lines height can keep a card below an area for 3 seconds** after its first lines become short again. This
  is the steadying asked for, and matches the other held sizes.
- **Two measures in one decision** (held height for "fits at all", height now for "how many lines"). The tests for criteria 4
  and 5 pin each one, so a later change that swaps them fails.
