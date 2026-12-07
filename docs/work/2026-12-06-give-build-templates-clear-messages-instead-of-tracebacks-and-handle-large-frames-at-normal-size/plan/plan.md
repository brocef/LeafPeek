# Plan

1. Tests in `tests/test_build_templates.py`: the refusals read through `refused()` (one line, exit 1); new tests for frame
   names, a missing picture, an empty level, the full build, a tall frame at normal size, and a doubled frame.
2. `leafpeek/tools/build_templates.py`: `Refused`, `_frame`, `_picture`, `run` catching, `_build` (the full build, writing
   at the end), the order of looking for the bar in `add_levels`.
3. `tests/test_status_bar_recordings.py`: the 3 frames exactly.
4. `docs/recordings.md`, `docs/design.md`.
5. `pytest`, `check-rules`, `tcw validate`.
