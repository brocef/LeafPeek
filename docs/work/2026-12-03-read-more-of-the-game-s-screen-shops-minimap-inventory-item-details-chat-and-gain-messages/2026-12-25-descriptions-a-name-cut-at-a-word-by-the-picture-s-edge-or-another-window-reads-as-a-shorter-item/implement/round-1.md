# Implement round 1

The first round. Branch `description-name-ends`, worktree `.claude/worktrees/glow-base`, from main at 3b51b9b1.

- **Steps 1 to 4 of the plan** were done as written. `_name` asks `_goes_on` of whatever white name it would give; the code `end_hidden` is in `REASONS`, `leafpeek/reasons.yaml`, the Debugger's words and `docs/plugins.md`.
- **Test data:** drawn descriptions had no box after the name, which the game always shows. They have one now, and the cut-outs in `tests/test_windows_bold12.py` have the box's colour round the name.
- **What the spec had wrong at first:** the box's usual width alone ended the check. A fresh reviewer showed that scenery that is dark in some rows only makes a border that then counted as a next word: long names were lost that main reads. The border's usual place decides now. The reviewer's 432 readings all read as on main, and such borders are tests in both letter sets and in both systems' browser pictures; 34 of those 40 tests fail with the first version.
- **Also from the review:** `value_boxes` gives `_name` the box's width as the reader does, and the spec names the short name beside its item's glow as a risk.
- **Compared:** 2,470 readings of 927 stored pictures, 308 of them also as Chrome sends them: none differs from main. Names that go on, cut by a window and by the picture's end: 1,747 names, each unread both times, and all read whole.
- **Time:** about 0.03 ms more for each name, before the last mend; not measured again on a quiet computer.

## Tests, run on Windows

- The whole suite at e0fe20c7, which is this branch at 775ecb93 joined with the minimap branch: 19,228 passed, 647 skipped; timing 150 passed, 5 skipped.
- Records changed: the item-descriptions capability, design section on descriptions, `docs/plugins.md`, a release note.
