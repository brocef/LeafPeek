# Plan: letter spacing that the pictures did not measure is marked predicted in the windows overlays

1. `_written` marks the entries of D1, and its docstring says so. `_run` prints the marked letters (D4).
2. Tests in `tests/test_description_font.py`: what is marked with two names and with twelve (criterion 1), and that a marked
   font reads like an unmarked one (criterion 2).
3. Write `windows/bold14.json` and `windows/bold12.json` with `leafpeek description-font --font-set windows` (and
   `--letters bold12`), and check that the diff is only the marks (criterion 3).
4. Read every frame of the Windows recordings with the readers description-font learns from, with main's overlays and with
   the new ones, and compare (criterion 4). A scratch script; nothing is written to the data folder.
5. Documents: the comment in `glyphs.py`, design section 9's font-set paragraph, and the capability.
6. Checks: the letter and description tests, `check-rules`, `tcw validate`. Then merge main and run the full suite on Windows.
