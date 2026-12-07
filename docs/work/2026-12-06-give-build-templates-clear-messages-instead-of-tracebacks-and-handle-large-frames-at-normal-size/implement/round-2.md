# Implement, round 2

## Rejections answered (review round 1)

1. **A full build with an empty level wrote "N" and "o" as digits.** `_build` now refuses a label that lacks any value it draws
   on (`NEEDED`: hp, hp_max, mp, mp_max, exp, exp_percent, level), or has it empty: "...: its label has no level; nothing was
   written". Test: `test_the_full_build_refuses_a_label_without_a_value_it_needs[level|hp]`, with the true level-41 values
   and one of them empty, checking every template file's bytes.
2. **A traceback when a label lacks `hp` or another value.** Same check; the `hp` case of the same test.
3. **The full-build test did not show that the label pictures are written at the end.** New
   `test_the_full_build_writes_no_label_picture_when_a_later_frame_is_refused`: a good first frame and a second without `hp`;
   it compares every template file's modification time, because the pictures would be written with the same bytes. Checked by
   putting the early write back for a moment: the test fails ("1 failed"); with the real code it passes.

## Tests, run just now

`pytest -q`: 771 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors.

## Autonomous decisions

The reviewer placed findings 1 and 2 in a separate change; they were fixed here instead (written in review round 1 with the
reason). No advisor was consulted: the fix follows the item's own rule, a clear refusal and nothing written.
