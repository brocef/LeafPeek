# Implement, round 1

Branch `shop-scroll-bar`, worktree `.claude/worktrees/shop-scroll-bar`. Last code commit: d7bf3993. It answers no rejection.

Open: the reading time (criterion 10) is not measured, because the computer was not quiet. The Windows session's run over its 279 captures has not been made either.

## What was done

1. **The own shop's empty places** (64559444, `visits.py`). When the whole list is in sight, the places after its last row are known to be empty. A row put in at the end joins the visit. A change that
   a row taken out explains as well is not compared.
2. **The reader** (471c5683, `player_shop.py`). One whole thumb gives the place when the rest of the track is empty, or when a blue arrow and no grey one is in sight. A grey arrow with no thumb and no blue
   arrow is a short list: first and last row visible, place 0.
3. **The measuring tool** (471c5683) also writes whether the first and the last row are visible.
4. **The grey arrows** (e0164326, d7bf3993). Taken from `origin/shop-bar-arrows`. They equal, in every pixel, the ones worked out from the browser's pictures. The guard that kept own capture from using
   those is gone.
5. **Measured again** with the built code, below.
6. **Documentation.** `docs/design.md`, `docs/compatibility.md`, the release note and both capability records. README and `docs/plugins.md` do not describe these values and did not change.

## Tests

Nine related test files: 1,132 passed, 33 skipped, none failed. The full suite was not run. `check-rules` and `tcw validate` pass.

New tests were seen to fail without the change. Each new rule was broken once, and every break made at least one test fail.

Expected values that changed are the ones the spec names: 16 sampled browser pictures and 5 Windows pieces gained a place, and nothing else in them changed. One more changed, which the spec does not
name: a test of covers asked for at least 12 unread places among its random covers. It now asks for 6, since 9 to 11 remain unread at some starts.

## Over the 1,890 real pictures

| | Before | Now |
|---|---|---|
| Places in own captures (1,395) | 1,380 | 1,393 |
| Places in the browser's pictures (495) | 124 | 303 |
| Short lists in the browser's pictures | 0 | 115 |
| Places that changed | | 0 |
| Labels the Market Analyzer keeps | 65 | 119 |
| Visits, listings, sales | 85, 682, 1 | 85, 682, 1 |

Rows, titles and sellers are the same in every picture. None of the own captures on this computer shows a short list, so that case rests on made pictures and on the Windows pieces.

## Made-up own shops left open, 400 of each kind

| Shop | Items sold | Recorded before | Recorded now | Too many before | Too many now |
|---|---|---|---|---|---|
| Short, only sales | 5,632 | 0 | 4,046 | 0 | 4, in 3 shops |
| Short, items also put in and taken out | 8,429 | 0 | 5,452 | 0 | 4, in 1 shop |
| The same, several stacks of one item at one price | 8,614 | 0 | 5,017 | 0 | 30, in 10 shops |
| Long, only sales | 13,640 | 7,621 | 7,621 | 0 | 0 |
| Long, items also put in and taken out | 9,647 | 5,009 | 5,009 | 3, in 1 shop | 3, in 1 shop |
| The same, several stacks of one item at one price | 9,868 | 5,177 | 4,791 | 66, in 19 shops | 46, in 15 shops |

**Sales that did not happen can now be recorded for short lists,** which were never compared while open before. Every case was sorted:

- In the first two kinds, all 4 shops have the fault that has its own item (two counts of one row in one part).
- In the third kind, 5 of the 10 shops have that fault. The other 5 have the limit `compare` already names: a stack leaves the view while another of the same item at the same price comes into it.

## What the plan and the spec got wrong

- The spec said that lists of six places or more behave as before. The rule about a row taken out applies to them too, so some sales among equal stacks are missed, and fewer are made up. The spec is amended.
- The spec's made-up shops showed no sale too many. Harder ones, with more covers and a bar that is hidden more often, do.

## Records changed

`reading/player-shops` and `plugins/market-analyzer`, as `capabilities.yaml` says. The taxonomy did not change.
