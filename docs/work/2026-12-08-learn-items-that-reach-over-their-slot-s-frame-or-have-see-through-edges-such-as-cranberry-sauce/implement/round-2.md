# Implement, round 2

For review round 1's three findings:

1. `test_a_pointer_over_the_frame_is_still_a_cover` now puts the hand inside the slot, with only the black outline on
   the frame. It passes with the change and fails with the pointer check taken out (checked by hand).
2. `reading/learned-items`'s description says such items are learned too.
3. The full suite's result is below.

The separate finding (a pointer whose hand is wholly outside the slot) is left as it is: it can only record a picture
with no name, which no exact match can then name wrongly.

Checks: full suite 1062 passed, 4 skipped (run on round 1's code; round 2 changes only the pointer test and the
capability's description); `tests/test_learning.py` 15 passed after round 2; check-rules exit 0; tcw validate 0 errors.
