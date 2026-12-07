# Spec

## Design

In `_build`, as `add_levels` already does: count the badge's tiles against the label's level's digits; keep each level digit
from its first frame and refuse a later frame whose same digit differs; refuse a label whose `exp_format` is given and is not
`number_and_percent` (a label without one is taken as that layout, as all labels made so far are); refuse an empty frame list.
Each is a `Refused`, so one line on standard error, exit 1, nothing written.

## Acceptance criteria

1. Four tests, failing before the change: a level of the wrong length ("tiles"), a digit differing between frames (the
   second frame's "4"), another `exp_format`, no frames.
2. All tests pass.

## Records

None: `tools/label-and-build` already claims building templates from labelled frames.
