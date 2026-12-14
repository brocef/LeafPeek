# Plan

1. On a branch, copy the six sample pictures (`samples/bold14/4.png` to `9.png` in the data folder) into
   `tests/fixtures/windows/bold14/` as `orihalcon-arbion.png`, `meba.png`, `cape-int-scroll-chaos.png`, `leather.png`,
   `fragment-of-magic.png` and `firewood.png`, and add them to `names.json`.
2. Dry run with no source: it must print 25 letters, none new against the samples' dry run, none lost, and take every
   committed line (criterion 1). If the committed lines alone give fewer letters than the samples did, stop and say which.
3. Run it without `--dry-run`, and check the diff of `templates/windows/bold14.json`: only the five new entries added and
   the left-out list shrunk (criterion 2).
4. Run `tests/test_windows_bold.py`, `tests/test_description_font.py`, `tests/test_descriptions.py` and
   `tests/test_font_sets.py`, then the whole suite (criteria 3 and 4).
5. Update design section 9's count of letters learned, and the capability's description if it names them.
6. Send the branch to the Mac session for its reviewers, and for a Mac whole-suite run.
