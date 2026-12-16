# Implement round 1

Done by the Windows session on branch `win-bold14-f` (7f83536, off 1044de2), as the plan says.

- Real run over samples/bold14, the win-fonts-descriptions results, the reports and the report-item recordings: 52 letters (26
  new, none lost), "tt" as a pair, space 4; 80 of 96 lines taken. Not taken: two lines with touching letters, sample 42, and 9
  pictures with no row under the mouse, the box at the frame's edge, or no description. E, H, I and U are learned identical to
  the Mac's, so the overlay does not repeat them.
- 67 taken lines committed as two-colour name-line crops; a run from them alone learns exactly the same letters.
- Names read in 166 of 267 Windows description frames (15 before) and in 15 of 19 equipment descriptions (2 before).
- Tests: the gender form; a drawn "Blue Calaf (F)" with row text "Blue Calaf" teaches no second f (it fails without the fix);
  `test_windows_bold.py` reads every committed name whose letters are all learned. Two older tests drew "Dark Avenger" (female
  only) without "(F)" and now use Dark Gigantic.

Windows suite: 1 failed (the old width test, replaced by the width item), 3695 passed, 297 skipped.
