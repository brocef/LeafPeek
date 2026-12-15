---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the adversarial code reviewer, on origin/b-onefinder (a68830e). Codex was past its usage limit.

**ACCEPT**, nothing blocking. A shared answer never adds a placement a window's own search would miss: a sweep of all 9 forms on
grey, black and white, across vertical and horizontal borders, a corner and a diagonal, in 3 reader orders and with overlapping
windows (23,976 cases), found no shared mask beyond the window's own. A hand cut by the picture's edge is refused; windows
outside the picture, copies and unrelated arrays are searched as before; a new Frame is made per pass and reset in `finally`, and
threads start with an empty context; outside `analyse` nothing changes. The builder's replay: 0 of 123,138 readings and 0 hand
masks differ over 6,841 Mac frames.

## Notes, fixed after the review (082e241)

- A1: on black, a shared mask can be a strict subset of the window's own search (visible-black pixels the hand does not cover);
  the true form's mask is unchanged, so a count is never read short. Now tested on black and stated in design 6.4.
- A2: tests added for the three mutations that survived (the first window keeping its own result; `place` without its bounds
  check; `place` without its channel check); each now fails the tests.
- A3: design 6.4 and spec criterion 6 wording corrected.

The 50 ms shop-recording test is not fixed by this item (its frame has one hand search); that item stays open.

## Autonomous decisions

- Accepted on the adversarial reviewer's review (Mac session); Codex was unavailable, and a second reviewer was skipped to keep
  to two workers at once, as the owner asked.
