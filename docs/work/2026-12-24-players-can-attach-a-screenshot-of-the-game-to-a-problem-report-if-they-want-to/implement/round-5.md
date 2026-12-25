# Implement round 5

This answers the Windows review of bdd5778d, which found nothing that stops the merge.

## What was done

1. **The gap's colour may be at most 20 off in a channel,** where it was 40 (`GAP_CHANNEL` in `leafpeek/host/plain_view.py`). A made-up name in a light cream, as bright as the gap, passed for the gap. On Windows, in 1,164 of the
   real pictures, 20 cost none of 7,235 slots and none of 2,360 rows; of 100 names in cream, 5 showed instead of 25. No such name was found in a real picture.
2. **Tests for rules that had none:** each line of the gap round a row and round a slot, also beside the chosen slot, a single wrong pixel in the chosen slot's frame, and how high a stretch of the scroll track has to be. The limits
   stand in them as numbers. Each was seen failing without its rule.
3. **`docs/design.md`, 12.5,** says more exactly which lines are looked at round a row, what is covered though nothing lies over it, and that a space or a dot at the gap lets more of a small text through.

## Left as it is

The slots beside the one that the mouse points at are covered, since its yellow frame lies over their gap. A third colour for the gap was tried on Windows on every fifth real picture and brought no slot back.
