# Implement, round 1

Branch and worktree: `minimap-wreath`, from `party-quest-cuts` (c091627a).

- **Cause, as the Windows session found it:** the frame's last column, 43, is near black in 23 rows, below the 25 asked for. The edge was
  taken at column 42, and three white pixels of the wreath in column 44 stood before the title.
- **Mend:** `ICON_EDGE` is 20. Nothing else in the reader changes.
- **Tests:** 12 failed before the mend (the cut, exact and through a browser in 8 ways, and three made titles beside the wreath).
  Now `test_minimap.py`, `test_minimap_browser.py`, `test_minimap_font.py` and `test_windows_fonts.py` give 452 passed, and the two
  timing tests pass. The full suite was not run.
- **The cover tests passed from the start.** With the rule on where a line begins switched off, the boxes in the panel's own colour
  fail, beside both icons. The other colours stay refused by the rule that only the panel may stand before a line. The covers over the
  wreath's title in a browser's picture did not fail then, since no other map's name ends The Dimlit Path's.
- **Stored pictures on the Mac:** 8,504 read with 25 and with 20: no difference in any title or reason.
- **Other icons:** of the 4,068 with an open title, 4,066 show the frame, always with 33 dark rows in its last column and none right of
  it. In the 20 Windows cuts in the repository it is 33 too. No other icon comes near the fault.

**Found on the way, not mended here:** the two other pictures show Hidden Street, Marr's Forest, a map with no icon at all. Its title
stands at the panel's left, so it does not read, before or after. With its beginning given by hand it reads right. That needs an item of
its own.

**What the plan or spec got wrong:** nothing found.

**Records changed:** `reading/more-panels` (the gap is gone), design section 9, a release note.

**Left for before the merge:** the pictures on the Windows PC, and the full suite.
