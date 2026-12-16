# Implement round 2

Fixes review round 1. The code is in `leafpeek/host/overlay_layout.py` (`place`); the test in `tests/test_overlay_layout.py`,
on a clock the test moves, with no sleeps.

## Finding 1: a change of form is a move

In `place`, the card's "folded for want of room" state is noted before `_fold_for_room` runs. When it changes on this picture
(the card folds for want of room, or opens again) and the card has a natural place and a column hold record, the record is
set to that place's column, now, so `_hold` keeps the card where its new form fits. A fold itself is never delayed, and its
title bar no longer lands in a later card's room.

New test: `test_the_long_card_stays_open_when_the_inventory_and_shop_open_during_play` (from the reviewer's probe). With the
inventory and player shop opening at 10 s, the long card is open on every picture from 7 s to 20 s, and from 10 s each card
moves once at 10.5 s: the Debugger to (8, 531.5), the long card to (556, 398). It fails on 06f112e8 (the long card folded at
10.5 s), and `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` at 1366 x 768 and text size 1.5 fails there
too.

## Finding 2: the times, measured again

Drawn every 0.1 s at 1366 x 768, text size 1.5:

| Case | `main` | round 1 | round 2 |
|---|---|---|---|
| Windows open from the start: long card opens | 3.5 s | 6.5 s | 3.5 s |
| Windows open at 10 s: long card folded | never | 10.5 s to 16.5 s | never |
| Windows closed at the start: long card opens | 3.5 s | 6.5 s | 6.5 s |

With the windows open from the start the long card now goes once to (556, 398) at 0.5 s, where on `main` it went to (8, 576)
first. The built-in plugins test is back to its form on `main`: drawn at 0 s, 1 s and 4 s, the long card is open at 4 s. Its
docstring says why.

The last row is not the column hold: it is the cut-back to 8 u above what lies below. While the heights settle, the
Debugger's held height keeps 16 px more of its column for 3 s, so the long card fits open only from 3.5 s and opens at 6.5 s;
with the cut-back taken out it opens at 3.5 s. This is the trade the spec names ("a little empty space at its bottom for 3
s"), now also stated as its effect on the card below. The overlay capability's Gaps text is about the windows open, where the
time is 3.5 s again, so it is not changed.

Changed wording: the spec ("What changes on the owner's screen", risks), the plan's step 3, a correction note in
implement/round-1.md, design 12.8 ("Keep-out areas") and the decision log's trade line.

## Sweep

`fuzz4.py` (scratchpad `hold3/`), seeds 1000 to 1299, round 1 against round 2:

| Generator | Moves | A-B-A | A-B-A after 1 s | Flips | Overlap | Past end |
|---|---|---|---|---|---|---|
| A | 800 / 795 | 6 / 9 | 5 / 5 | 0 / 0 | 0 / 0 | 0 / 0 |
| B | 1341 / 1326 | 17 / 18 | 11 / 10 | 1 / 1 | 0 / 0 | 0 / 0 |
| C | 3512 / 3475 | 69 / 72 | 27 / 26 | 6 / 6 | 0 / 0 | 0 / 0 |

Pictures over the band and dimmed pictures are the same in both (A 195, B 0, C 1648).

## Checks

`leafpeek check-rules leafpeek/` exits 0; `tcw validate` gives 0 errors; the full suite in the worktree: 4102 passed, 112 skipped (11 min).
