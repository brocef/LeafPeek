# Plan

One step on the Windows PC (branch `win-semibold`): `drawing.at_size` in `leafpeek/platform/win/drawing.py`, applied in
`GdiText._font` (`overlay.py`), with tests in `tests/test_win_drawing.py` and `tests/test_win_overlay_logic.py`. Checked with the
sample sheet at scale 1, and the full suite on both systems.
