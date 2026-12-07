---
verdict: rejected
judges: 3
---

# Review, round 3

A separate read-only agent (tcw:reviewer) reviewed this change. The author then checked its findings against the code. Its
scripts and outputs are in `/private/tmp/claude-501/s/974008623165/scratchpad/review-r3/`.

## Checks, run by the reviewer

- `pytest`: 780 passed, 4 skipped.
- `check-rules`: exit 0.
- `tcw validate`: 0 errors.

## Acceptance criteria

1. **Met.** The test passes now and fails at HEAD.
2. **Met.**
3. **Met.** 23,487 recorded counts, 0 lost.
4. **Met.**
5. **Not met in browser pictures.**
   - On the Mac, every place over a slot is clean: 595,350 places, 0 wrong.
   - In browser pictures, the round's own sweep (`r3/brexhaust.py`) gives 1 short read with noise seed 2: 14 read as 1 at
     slot + (4, 16). Seeds 0 and 1, the only ones measured in implement round 3, are clean.
   - The reviewer's wider sweep (`wide.py`, 1,310,990 places) gives 37 short reads with seed 3. It covers 32- and
     36-pixel slots, 3-digit counts, and a background using the full colour range. Examples: 22 as 2, 74 as 7, 741 as 74.
6. **Met.** 1,585 read, 0 lost.

## Findings

**Belonging to this change, accepted.** The author confirmed this with the reviewer's `confirm.py`:
- 22 with the hand at (7, 12) reads as 2 at all four noise seeds;
- 741 on a 36-pixel slot reads as 74 at all four;
- HEAD reads both short as well.

The cause is in browser pictures. The browser's blur pushes some hand pixels more than `NEAR_HAND` (12) away from the hand's
colours, most often next to the hand's black outline. Those pixels escape the hand mask and count as wrong. The share that
is right then falls just under 0.8. In one diagnosed case, 21 of 27 pixels are right, which is 0.78.

**Needing a separate change, noted.** Against HEAD, `_tinted` loses 7 of 2,321 synthetic counts, all beside one real item
picture (64870f3ae5e55b1e). That is 0.3%, under the request's 1% limit. None are lost in the recordings.

**Records:** the reviewer found the `reading/inventory` and `reading/shops` gaps accurate for the Mac.

## Decision

The reviewer ended with NOT DONE. Rejected. This is the third review to reject the same claim, "never read short". The
project's unattended-work procedure makes that a hard blocker, so work on the item stops here for the owner to decide.

One option, from the reviewer:
- Accept the Mac part, which is fully closed.
- Split the browser remainder into its own item. A likely fix is a wider hand mask or a looser hand tolerance in browser
  pictures; it has not been measured.
