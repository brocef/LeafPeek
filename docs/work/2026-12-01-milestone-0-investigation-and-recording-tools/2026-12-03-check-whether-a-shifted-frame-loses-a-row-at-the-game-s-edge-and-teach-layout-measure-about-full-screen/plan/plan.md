# Plan: shifted frames, and what `layout_measure.py` predicts in full screen

1. **Tests first**, seen failing, in `tests/test_investigate.py` (criterion 4): the prediction for a resolution in full screen with black bars,
   checked against a made-up picture; and a recording with two layouts at one frame size, where both are printed.
2. **`tools/investigate/layout_measure.py`** (criteria 2 and 3).
   - `predicted` also takes a resolution, and gives the scale and place when it is stretched to the frame.
   - `fitting` names every resolution and UI Size whose prediction is near a measurement.
   - `layouts` measures every fourth frame and gives those whose layout differs from the one before. `main` prints them.
   - `measure`, `Layout`, `read_frame` and `groups` stay as they are. Done when the tests of step 1 pass.
3. **`docs/findings-m0.md`**: question 3 (criterion 1), and one sentence in question 4 with the command that makes its table again.

## Documentation Sync

No named entry fires: no design decision, command, reader limit or anything a player sees changes. `docs/design.md` sections 6.2 and 10 say
nothing about the shift, so nothing there is contradicted.

## Verification

- Criteria 2 and 3: run the tool on `m0-p2-sizes-2026-12-03` and `m0-p2-settings-2026-12-03`.
- Criterion 5: compare `filter_measure.py`'s output with the output saved before the change.
- Criterion 6: `git diff --stat origin/main...HEAD -- leafpeek` is empty. The orchestrator runs the full test suite.
