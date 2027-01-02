---
verdict: accepted
judges: 1
---

# Review round 1 (2 January 2027)

Reviewed by the session on the Mac, which did not write the code, and by Codex, read-only, at e43c6dac0. The two later changes touch the live test and a counter; the Mac's session read them.

1. **At most one rise in 10 seconds:** met. `above_a_window_that_lets_clicks_through_and_insists_ours_rise_once`, and the live test.
2. **A new window at each look:** met, 6 rises in 60 seconds (`one_that_goes_and_comes_again_is_a_new_one_and_never_twice_within_the_rest`).
3. **Wrongly placed windows put right at once:** met (`what_does_not_lie_right_is_put_right_at_once_also_beside_such_a_window`).
4. **All else as before:** met (`a_window_that_takes_clicks_is_met_as_before_whatever_else_lies_there`, and the older tests unchanged).

**Findings of Codex:** the live test could miss repeated rises: accepted and mended. A new window with the number of the old one misses its rise: left, since it needs a window to go and another to get its number between two looks, and costs one rise.

**Not proven,** as the spec says: that the contest is all of what the owner saw. The owner accepts that.
