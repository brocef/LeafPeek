---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at 8ee98653, with main merged in: 7312 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

### The check on the Windows computer

Run by the session on the Windows computer over 534 of LeafPeek's own captures, of which 491 show a player's shop, first with main at e1267d66 and then with the branch at 68608a33. The code of the reader and of `visits.py` has not changed since.

Reader wrong: 0

| | Before | After |
|---|---|---|
| Place read | 150 | 414 |
| of these, a thumb at 0, 93 and 186 | | 206, 74 and 59 |
| of these, a list too short to scroll | | 75 |
| Not known | 341 | 77 |

- **Changed or lost:** none. Rows, titles, sellers, the own shop and the covered marks are the same in all 534 pictures.
- **Checked by pixels, without the branch's code:** the thumb, cut from bars that main had read, was looked for at every place of the track, and both arrows were compared with their blue and grey pieces. All 491 readings agree.
- **Checked by eye:** the bars of all 264 new readings. Every thumb is where the reading says, and no short list shows one.
- **Short lists:** 33 show both grey arrows whole, 34 only the upper and 8 only the lower. No picture with a whole grey arrow was missed.
- **Half arrows do not count:** in 7 pictures with the grey upper arrow cut, the lower one decides. In 2 with the blue one cut, the thumb and the lower arrow give 186.
- **The 77 not known** have no whole thumb in sight, and a blue upper arrow.

### The reading time (criterion 10)

Measured on the Mac with no tests or agents running, only LeafPeek and the usual programs: main at e1267d66 and the branch at 8ee98653 in turns, three times each, 30 pictures read ten times. Median for one picture, the status bar included:

| | Main | Branch |
|---|---|---|
| Own capture | 19.47, 19.44 and 19.17 ms | 19.17, 19.50 and 19.71 ms |
| From a browser | 37.11, 36.99 and 36.43 ms | 36.84, 37.01 and 37.24 ms |

The difference is no larger than that between two runs of the same code.

## Findings

None to fix. **Accepted:**

- A short own shop was never compared while open before. It now can be given a sale that did not happen: 4 items too many of 5,632 sold in made-up shops. Most come from the fault of
  2026-12-19-market-analyzer-a-part-of-the-own-shop-that-holds-two-counts-of-one-row-makes-a-later-sale-too-high, which is worked on next.
- Among equal stacks of one item some sales are missed, since a row taken out looks the same.

## Autonomous decisions

- **A thumb counts only beside a blue arrow,** since other windows draw the same thumb.
- **One grey arrow is enough for a short list,** and its `scroll_position` is 0, so that no plugin needs a special case.
- **`visits.py` changed in the same item,** because short lists without that change end visits and lose sales.
