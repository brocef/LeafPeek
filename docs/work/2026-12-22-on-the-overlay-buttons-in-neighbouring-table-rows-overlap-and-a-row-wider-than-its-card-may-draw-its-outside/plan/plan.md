# Plan

1. `tests/test_overlay_layout.py`: tests for the three rules, and 600 made-up rows with every measure the file has. They fail first.
2. `leafpeek/host/overlay_layout.py`: the height in `_table`; `_fitted` for a line's pieces; `_pair` without its condition on the tone.
   A button's least width moves into `_piece_width`, so that every line counts it, not only tables.
3. `docs/plugins.md` (rows) and a release note.
4. The near tests, `check-rules` and `tcw validate`.
