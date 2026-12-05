# Implement round 1: draw on top of the game window

The first implement round; there is no earlier rejection to answer. Commits b2c5a57, 6bc0980 (values above their places), fc4906a, af1c549 and d74c094.

## What was done, by plan step

1. **Areas:** `engine.state.areas()`.
2. **Shapes and the loop:** `leafpeek/overlay.py`.
3. **The Mac window:** `leafpeek/platform/mac/overlay.py`.
4. **`leafpeek overlay`:** `leafpeek/tools/overlay.py`.
5. **Documents and records:** README, design 12.8, and the capabilities.

**Beyond the plan, asked for by the project owner:** values printed above their places; recordings saved by themselves on a level-up, a death or an unknown level digit (`leafpeek/frames/clips.py`); `--record`.

## Acceptance criteria

1. and 2. **Checked by hand** over a stand-in window on 2026-12-03, not by a test: they need a window on the screen.
3. **For qa:** it ran over the game on 2026-12-03 and worked. Following a moved window, clicks and keys, and full screen are still to be checked by the project owner.
4. **Met:** `test_the_totals_of_a_recording`.
5. **Met:** `test_a_mistake_in_the_drawing_is_shown_and_does_not_end_the_overlay`.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q tests/test_overlay.py tests/test_clips.py tests/test_cutting.py`: 19 passed. The whole suite, earlier the same day: 355 passed, 4 skipped.

## What the plan or spec got wrong

The plan did not foresee the recordings of level-ups, deaths and unknown digits.

## Known limits

- At a level with the digit 3 or 5 to 9 the EXP stops updating, and the overlay says that nothing can be compared.
- A fault seen once, two threads loading the same macOS function, was corrected with a lock but could not be reproduced.

## Records changed

`apps/overlay` and `tools/overlay` added, Partial. The project declares no documentation entries.
