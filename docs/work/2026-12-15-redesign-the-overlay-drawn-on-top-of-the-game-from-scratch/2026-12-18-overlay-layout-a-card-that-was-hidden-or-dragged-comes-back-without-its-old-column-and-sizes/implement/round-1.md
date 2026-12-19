# Implement round 1

Branch `card-memory`, worktree `.claude/worktrees/card-memory`, from origin/main 8d23b6d1, shared with
2026-12-18-overlay-layout-a-card-with-n-more-open-over-the-chat-box-keeps-its-height-while-its-lines-change. The code is
`leafpeek/host/overlay_layout.py`: `Held.forget_card`, and in `Layout` `_last_placed`, `_dragged` and `_forget_card`. The tests
are in `tests/test_overlay_layout.py`. Times are the layout's given times; it keeps no clock.

## The fault

Reproduced, fixed. A card's width, heights, column and fold for want of room were kept for as long as LeafPeek ran. A card
back after a plugin was off came back at its old height (the test: 400 instead of 250, after 3 s away), folded where it now
has room, and, after a drag, held in its old column for 3 s.

Now a card last placed by the layout 3 s ago or more comes back as a new card, and so does one whose drag begins or ends, at
that picture. Missing for less, it keeps everything: the test at 0.1 s and 2.9 s.

Seven tests are new. Five fail on 8d23b6d1. The other two guard what stays: missing for 0.1 s and 2.9 s keeps the height, and
for 2.9 s the width. With each of nine parts of the change taken out alone, at least one test fails (the width and the column
each by a test added for them in this round).

## What the spec and plan got wrong

- The spec's third criterion (a card held in a later column, missing for 3 s) cannot fail today: its column hold already ends
  3 s after it first wanted to move back. It was taken out before the tests were written. A column kept after a drag can
  fail, and has a test.
- The plan named no test for the width. One was added.
- QA step 3 first said a dragged card is given back by dragging it back. A dragged place is kept for each size of the picture
  (`leafpeek/host/screen.py`), so it comes back when the window's size changes. The QA plan was posted again.

## The sweep

`sweep.py` (the four kinds as in the dimmed item's round, rebuilt) and `sweep2.py`, which splits kind D's counts at the
pictures within 3 s after a comeback. Both are in the session's scratchpad. Seeds 0 to 999, 200 pictures each, 8d23b6d1 /
this branch, both items' changes together. Kind D has cards missing for 0.1 to 6 s, and dragged now and then.

| | A | B | C | D |
|---|---|---|---|---|
| Height changes | 1234 / 1234 | 39912 / 19171 | 42830 / 34650 | 48264 / 30391 |
| Moves to another x | 3991 / 3991 | 11994 / 11994 | 29932 / 29932 | 28022 / 27793 |
| Moves up or down | 2814 / 2814 | 7952 / 7881 | 22394 / 22371 | 16077 / 15881 |
| x back within three pictures | 4 / 4 | 28 / 28 | 200 / 200 | 659 / 665 |
| y back within three pictures | 14 / 14 | 160 / 101 | 390 / 366 | 835 / 646 |
| Dimmed | 0 / 0 | 48 / 48 | 465 / 477 | 501 / 503 |
| Overlap at full strength | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

Kind D, outside the 3 s after a comeback: height changes 29369 / 17575, moves to another x 14765 / 14636, moves up or down
9129 / 8900, x back within three pictures 353 / 358, y back 430 / 259.

## What got worse, and why

Only kind D is worse outside the comebacks; A and B are worse nowhere, and C in one scene, C432, which belongs to the other
item and is explained in its round. In D, counted outside the 3 s after a comeback, 18 scenes have more height changes,
9 more moves to another x, 14 more moves up or down, 5 more x flips and 3 more y flips. Counted outside 4 s it is 8, 3, 6, 1
and 0. The scenes traced:

- **D2, at 15.1 s.** This is exactly 3 s after c1 came back at 12.1 s. A hold that began at the comeback runs out, one picture
  past the 3 s window.
- **D56, D161, D779.** Cards move from layouts that have differed since an earlier comeback. A card coming back placed afresh
  stands somewhere else, and later moves happen from there.
- **D173.** c3 has "N more" opened, right of the chat box, with lines going 8 and 17. It is drawn 233 and 230 tall by turns.
  When closed, its held height is cut at the band (233). When open, it is cut 8 u above the band, but not below its own open
  height (230). 8d23b6d1 cuts both ways the same, and it does the same with that held height (390 here against 230 there),
  so this predates the branch; the different history only reaches it. A 3 u flip, so it is left. The report names it.

The comebacks themselves are counted in "within 3 s of a comeback": D's height changes there fall, 18895 / 12816, and its
moves to another x 13257 / 13157; moves up or down rise a little, 6948 / 6981, since a card placed afresh can stand where
others were.

## Documentation

- `docs/design.md` 12.8: the item's dated line.
- `docs/release-notes/upcoming/2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-comes-back-without-its-old-column-and-sizes.md`.
- No interface, file, or compatibility changes.
