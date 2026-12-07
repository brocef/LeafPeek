Split from `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit` (the owner's decision,
2026-12-06), which closed this on the Mac. Its review round 3 found browser pictures still read some counts short.

- Examples: 22 as 2 with the hand at (7, 12) at every noise seed; 741 as 74 on a 36-pixel shop slot; 14 as 1 at (4, 16) with
  seed 2.
- The reviewer's sweep with seed 3 found 37 short reads in 1,310,990 places, on a full-range random background.
- HEAD reads these short too.

Cause: in `_beside_hand`'s browser branch (`leafpeek/builtin/slots.py`), the blur pushes some hand pixels more than
`NEAR_HAND` (12) away from the hand's colours, mostly next to the hand's black outline. Those pixels escape the hand mask,
so the share right falls just under `SHOWN_SHARE` (0.8). One diagnosed case had 21 of 27 right, 0.78.

A likely fix, not yet measured: a wider hand mask or a looser hand tolerance in browser pictures.

Measure with the scripts in the session's scratch folder (`/private/tmp/claude-501/s/974008623165/scratchpad/`; it may be
cleared):
- `r3/brexhaust.py SEED` for every place over one slot;
- `review-r3/wide.py` for the wider sweep;
- `review-r3/confirm.py` for the confirmed cases;
- `review-shortcount/brloss.py` for counts lost in browser-like copies of recorded frames (1,585 read, 0 lost now).

Measure over several seeds and backgrounds, and over 32- and 36-pixel slots. Lose no recorded count.
