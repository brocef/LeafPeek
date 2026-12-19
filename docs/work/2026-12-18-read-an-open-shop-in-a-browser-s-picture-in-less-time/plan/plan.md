# Plan: read an open shop in a browser's picture in less time

1. `tests/test_colours.py` (new, or added to if it exists): the cases of criterion 1, compared with a copy of today's function.
2. `leafpeek/engine/colours.py`: `snapped` takes the 8-bit way from 256 pixels (D1–D3).
3. Compare readings before and after on every browser picture (criterion 2), and time the inventory's calls (criterion 3).
   A scratch script; nothing is written in the data folder.
4. Measure again (criterion 4).
5. Documents:
   - design, where near colours are described;
   - section 19;
   - a release note.
6. The full suite, `check-rules`, `tcw validate`.
