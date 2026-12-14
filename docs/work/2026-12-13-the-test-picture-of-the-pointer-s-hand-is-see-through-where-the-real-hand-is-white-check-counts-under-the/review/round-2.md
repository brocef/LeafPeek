---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) read round 2 (c1a9ce3); the Mac session read the
round and its measurements.

## Verdict

**Codex: ACCEPT**, no defect on any point:
1. Its round-1 case now reads 14, keeping only `("closed", 23, 1)`; sweeps found no kept placement that refuses a readable count.
2. Sweeps over all seven forms, six counts, clipped windows and several backgrounds found no short read from keeping the wrong
   placement.
3. The learner's search runs at most once per inventory frame, caches None too, and is offset correctly (checked with a nonzero
   corner).
4. The overlap, browser pale-area and empty-browser-inventory tests fail on round 1 and pass now.

## Round-1 findings, as resolved in round 2

Overlapping browser placements keep only the best (Codex P2); a browser find also needs a quarter of its outline near black
(reviewer 1); docstring corrected (2); the learner's mask is lazy (3) and sliced from `corner` (4); criterion 8 reworded (5), with
HAND_SHARE kept. The new numbers are in implement/round-2.md: browser losses 8 of 7,291, every browser find on the hand.

## Not yet met

Criterion 7 (an owner-data test on the Mac task `pointer-hand-mac`'s frames) and criterion 11 (the Windows task
`pointer-hand-windows`) wait for the owner's recordings. They are checked at qa.

## Autonomous decisions

- Accepted on Codex's ACCEPT and the reviewer's round-1 ACCEPT, with its findings resolved.
- `tests/test_shop_recording.py`'s 50 ms frame test failed under load in both full runs (68 ms, then a 52 ms median) and passes
  alone; the frame's analysis went from 9.9 to 17.7 ms. Filed as its own item rather than loosening the limit here.
