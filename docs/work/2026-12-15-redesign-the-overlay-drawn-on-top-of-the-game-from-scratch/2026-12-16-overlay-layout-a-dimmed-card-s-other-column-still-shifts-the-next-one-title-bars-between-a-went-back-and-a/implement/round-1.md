# Implement round 1

Branch `dimmed-card`, worktree `.claude/worktrees/dimmed-card`. The code is `leafpeek/host/overlay_layout.py` (`place`,
`_hold`; `_held_column` and `_keep_dimmed_height` new), the tests `tests/test_overlay_layout.py`, on a clock the test moves.

## Each fault

1. **A dimmed card's other column: reproduced, fixed.** A card with no place is dimmed in the column it is held in, and the
   cards after it go on from there. The test had it at x 8 and 116 by turns, and the next card at 316 and 116.
2. **A title bar between a place before a column's end and one past it: reproduced both ways, fixed.** It is judged by the
   end it was placed by, and held for 3 s from an earlier or a later column while its place is still past the end. The tests
   had it at (216, 571) and (8, 480), and at (8, 571) and (216, 142), by turns.
3. **A dimmed card's height: reproduced, fixed.** It is held while the card is dimmed, and cut back only by what it would
   newly meet. The test had it 300 and 250 tall by turns, with the title bar below at y 450 and 400.

Nine tests are new. Eight fail on the code as it was. The ninth, a title bar no longer past its column's end, guards against
holding too much: it passes there, and fails with that limit taken out. With each of ten parts of the change taken out alone,
at least one test fails.

## What the spec and plan got wrong

- The trial's height rule kept the height from while the card had room, against an earlier review decision that
  `test_the_dimmed_card_with_no_place_at_all_shows_fewer_when_its_n_more_is_open` holds. The dimmed height is now held apart
  (`_keep_dimmed_height`). The spec says so; the test is unchanged.
- The plan had no test for the cards after a dimmed card going on from its column. One was added.
- The stage text asks for the QA plan as a comment. It is in the spec instead, as the orchestrator asked.

## The sweep

Rebuilt (spec, "The sweep"); `sweep.py` in the scratchpad. Seeds 0 to 999, 200 pictures each, one process, before / after:

| | A | B | C | D |
|---|---|---|---|---|
| Moves to another x | 2393 / 2355 | 2275 / 2247 | 9865 / 8051 | 7283 / 5816 |
| Back within 3 s | 468 / 456 | 440 / 429 | 2757 / 1516 | 1898 / 982 |
| Flips (back within three pictures) | 77 / 74 | 38 / 37 | 995 / 206 | 621 / 125 |
| Moves up or down | 1430 / 1454 | 1817 / 1826 | 9661 / 9381 | 10073 / 6202 |
| Back up or down within three pictures | 89 / 88 | 166 / 167 | 2657 / 1174 | 5707 / 1483 |
| A dimmed card's height changes | 2 / 64 | 16 / 1 | 2874 / 922 | 12008 / 3549 |
| Overlap at full strength | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Past a column's end | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| A full-strength card meets a dimmed one | 145 / 0 | 254 / 254 | 8441 / 4970 | 9577 / 6303 |
| Dimmed | 1551 / 1551 | 648 / 648 | 64693 / 64529 | 82838 / 81867 |
| Over the band | 460 / 467 | 351 / 254 | 38752 / 41758 | 42048 / 41317 |
| Title bar starting past a chat-box column's end | 808 / 806 | 720 / 859 | 56628 / 60453 | 11272 / 12879 |

Of 4000 scenes, 580 are drawn differently. Each has a dimmed card, or a title bar past a chat-box column's end, at the first
picture that differs.

## What got worse, and why

Scenes with more flips after than before: A 0, B 0, C 6, D 4 (by 1 to 3 each; 76 scenes have fewer). More returns within 3 s:
A 1, B 0, C 18, D 9. The scenes traced are named.

- **Title bars over the chat box (B, C, D).** They are held there for 3 s: the trade of fault 2.
- **Over the band (A, C).** A dimmed card's held column can end over the band, where the column of the card before it did not
  (C 824: 0 to 710 pictures, with the same number dimmed). In B and D there are fewer.
- **Later cards dimmed (C 838, D 548).** A dimmed card takes room; in its held column it can take a later card's place. As many
  scenes have fewer dimmed cards in D (26 against 27), and 14 against 17 in C.
- **More moves up or down (C 887, D 487).** A card that used to change column now stays under a card whose height changes, and
  follows it. In C 887 five cards went from about 140 sideways moves each to 5 to 8.
- **A dimmed card's height (A 488).** It needs 150 and 62 by turns with an area between: at 62 it is cut back to above the area,
  as the rule says, so it still changes with each picture.
- **A few more sideways moves (D 278, D 554).** Each is on the picture where an area comes or goes.
- **New flips (C 153).** A title bar held for 3 s moves just before an area comes back, and has to move again.

## Not changed by this item

- With the three built-in plugins and a long one, at the three tested window sizes and both text sizes, with the inventory and
  shop open from the start or from 5 to 12 s: 2412 pictures drawn the same before and after.
- Seen in C 887, on the old code too, and not fixed: a card with "N more" open over the chat box, whose lines go back and forth
  across its cap, is drawn past the column's end and cut to it by turns, and moves the card below it. It needs its own item.

## Documents

`docs/design.md` 12.8 and the review history; a release note in `docs/release-notes/upcoming/`. No capability changes.

## Checks

- `pytest` on the layout's and the overlay's five test files: 241 passed, 3 skipped.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the full suite (the orchestrator runs it), live tests, Windows.

## After the code review (Codex, read-only)

**Fixed.** What is remembered of a dimmed card (its held height) and of a title bar past its column's end outlived a picture in
which the card was missing, or dragged by the player. A card dimmed at 300 tall that came back needing 250 was drawn 300 tall.
`place` now forgets both for every card it does not place itself in that picture.

**Tests.** Two new tests, six cases; all six fail without the fix:

- A dimmed card back after a picture away, missing or dragged, has the height it needs now.
- A title bar past its column's end, back after a picture away, missing or dragged, takes a place before another column's end at
  once. The difference shows both ways, for an earlier and for a later column, so both are tested.

**Left as they were.** `_columns`, `widths`, `heights` and `_for_room` also outlive a missing card. That is older than this
branch and gets its own item. `_hold` is unchanged: the review's other finding was rejected, as the spec says the ordinary rule
decides once a title bar's place is no longer past the end.

**Checks.** The same five test files: 247 passed, 3 skipped. The sweep was not repeated: no card goes missing in it.
