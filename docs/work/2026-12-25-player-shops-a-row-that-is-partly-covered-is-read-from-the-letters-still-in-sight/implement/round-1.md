# Implement round 1 (25 December 2026)

Branch `covered-rows`, in the worktree `.claude/worktrees/agent-a0e36a0d5e969a3f8`.

## Done

- **The rule:** `_covered_price` in `leafpeek/builtin/player_shop.py`. `PRICE` now matches a line from its whole "m" on.
- **Tests:** 8 new ones with their cases. Seven were written before the rule: four of them failed without it, and three say what must not be read, so they passed then too. The eighth came with the fault below. The rule was then broken in seven ways, and a test failed for each.
- **A sample from Chrome** (`tests/data/player-shops-from-chrome.json`): two rows that were null now read. Both were compared with the pictures by eye.

## Stored pictures

| | Chrome, 495 pictures | Mac, 1,880 pictures |
|---|---|---|
| Rows | 2,493 | 11,278 |
| Read before, and the same now | 1,701 | 10,119 |
| Read before, and otherwise now | 0 | 0 |
| **New** | **132** | **126** |
| Still unread | 660 | 1,033 |

- **Mac:** all 126 are the same as the row read whole in another picture of that shop.
- **Chrome:** 117 are the same as the same place read whole. 4 more were read whole elsewhere in that shop. The other 11, 9 different ones, were compared by eye and are right.

## Made-up prices

| | Prices | Covered lines tried | Read | Wrong |
|---|---|---|---|---|
| Exact, a cover at every column | 21,000 | 3,360,000 | 1,530,137 | 0 |
| As Chrome sends them, 12 columns for each price | 40,000 | 480,000 | 265,020 | 0 |

Half with each letter set, about a third sold. Covers: the hand in all its forms, real pieces of a description, a see-through box, a window's edge, plain colours, a black outline, and strips of the row's own colour 1 to 14 columns wide. The browser's lines came from both systems and all four starts.

## Time

For the six rows of a window, on the Mac, over 40 windows of each kind:

| | Before | After |
|---|---|---|
| Nothing covered, Mac | 3.3 to 3.4 ms | 3.3 ms |
| Nothing covered, Chrome | 4.8 to 5.0 ms | 4.8 to 4.9 ms |
| At least two rows unread, Mac | 4.6 to 4.8 ms | 5.1 to 5.2 ms |
| At least two rows unread, Chrome | 5.5 ms | 5.3 to 5.7 ms |

## Found on the way

- **The first version took something away.** With the price read, 14 of Chrome's rows whose name is covered were no longer said to be covered, but "perhaps". The Market Analyzer counts covered rows to know the "To sell" dialog. So a price with a covered end still counts as a covered line there (`_row_covered`), with a test. One row is now said to be covered that was "perhaps" before.
- **The spec's first draft** said nothing about this.

## Tests

- The near files (shops, Market Analyzer, remembered rows, counts, descriptions, the reader in a browser and others), 4 workers: 5,485 passed, 82 skipped. 5 timing tests were left out.
- `check-rules`: no forbidden names. `tcw validate`: no errors.

## Records changed

The capability `reading/player-shops`, `docs/design.md` (6.5 and the review history), `docs/compatibility.md`, `docs/for-developers.md`, the release note, and this item's title, request, spec and plan.

## Not verified

- The full suite, and Windows: they belong to the branch that this one joins.
- One test of the reader in a browser was skipped, as the web library is not built in this worktree.
- LeafPeek's own capture on Windows has no stored covered shops; only made-up covers and one real picture's rows stand for it.
- The running game.
