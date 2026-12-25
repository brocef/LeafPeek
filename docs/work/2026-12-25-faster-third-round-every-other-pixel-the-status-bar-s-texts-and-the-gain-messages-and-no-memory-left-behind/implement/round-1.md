# Implement, round 1

Branch `faster-3`, in the worktree `.claude/worktrees/agent-a54de59cc78de9121`. Not merged.

## What was done

| Step | Commit | Measured |
|---|---|---|
| Every other pixel | 514b6776 | 2560 x 1440: the median picture went from 12.99 to 8.73 ms. No difference at other sizes |
| The job and the name | bc4a5d37 | 0.8 to 1.3 ms less in each picture |
| The second pixel | 18f90340 | 0.25 ms less in each picture (6 searches) |
| The gain messages | f4f77f1a | in their own item |
| The white line, in a browser's pictures | 67fca340 | about 0.7 ms less with a shop open, or 1.1 to 1.7 ms of the search alone |
| The pools (a change to `leafpeek/platform/mac/`) | 605b8caf | memory, below |
| The hand's counts | 1367d145 | memory, below; and the slowest pictures, 23.89 to 12.55 ms at 2560 x 1440 |

## The same answers

- **Readers:** 10,731 stored pictures in 144 sets, 3,099 of them read as a browser's. 225,351 values with their reasons, areas, unread parts, events and accepted values: none differs.
- **Plugins:** 1,429 pictures through the three plugins inside one Python, on a made clock. 4,287 drawings and 1,429 whole views for the displays: none differs. 150 of the pictures were a browser's.

## The time of a picture

Processor time in ms, the middle of 6 rounds (least to most). Old and new were run by turns. Other programs ran on the Mac at the time, which the spread shows.

| Pictures | Median before | Median after | Slowest 5 % before | Slowest 5 % after |
|---|---|---|---|---|
| Grinding, 1366 x 768 | 4.44 (4.01-5.00) | 2.55 (2.48-2.77) | 7.53 | 5.31 |
| Grinding, many gains | 5.27 (4.64-6.18) | 3.05 (2.98-3.44) | 8.70 | 5.75 |
| A player's shop | 11.93 (10.27-13.21) | 8.84 (8.56-9.61) | 21.49 | 12.53 |
| A long session, 2560 x 1440 | 12.26 (11.07-13.37) | 6.42 (6.05-7.23) | 27.53 | 11.70 |
| A shop, made into a browser's | 9.33 (9.05-10.19) | 7.27 (6.93-7.48) | 9.94 | 8.04 |
| Players' shops, real browser | 24.50 (23.21-27.24) | 21.27 (20.80-22.32) | 35.82 | 28.68 |

## Memory

- **The hand's counts** (every system): over the long session of 955 pictures the program ended at 878 MB before and 146 MB after. Over the player's shop: 288 and 119 MB.
- **The Mac's pools**, by the hour at the usual rates: the overlay with six buttons 294 to 30 MB, the engine 29 to 0 MB, the search for a closed game's window 240 to 0 MB. Measured call by call, not over an hour.
- **What still grows:** of the overlay's 30 MB, about 6 come from its `wait` (a review's measurement; 4 to 6 when measured again). Where the rest comes from isn't known.

## Tests

- The full suite, once, at 1029fd67: 15,381 passed and 241 skipped; the timing tests: 141 passed and 4 skipped.
- The reader in a real browser was skipped there, as the web library was not built. Built, and run again with two files beside it: 17 passed, 2 skipped (one is only for Windows, one needs the small page).
- Each change was broken once, and a test failed, with three exceptions. Two of them the reviews found (review round 1 of both items): red left out of the white line's check, and another strength in the gain messages' bracket shortcut. The third is the exact search testing its remaining points from the third on. That one is no fault: the final comparison of the whole picture still gives the same answer.
- `check-rules` and `tcw validate`: no findings.

## What the plan and the spec got wrong

- **The largest cost in memory was not known.** The hand's counts were found only when memory was followed over a long session. The step was added to the plan, and the spec, while building.
- **The test for the white line did not cover red alone,** as the plan said it did: leaving red out passed. Values of each channel alone were added (2f27a052), and it still passed, since red changes no colour's answer (review round 1).
- **The second pixel** gains too little to see in the time of a whole picture. It shows only when each search is timed both ways: 1.31 to 1.04 ms, with no overlap.

## Not checked

- The overlay on a real screen, and taking the picture from the running game.
- Windows.

## Records

`docs/design.md` (5.3, 6.2, 6.4) and the release note. No taxonomy term or capability changed.
