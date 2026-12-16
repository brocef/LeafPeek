# Plan

1. **Line finder** (`leafpeek/builtin/descriptions.py`): a function that gives, for each equipment description in a picture,
   each stat line's label, value ink (white) and, where it has one, base and change, using the reader's own geometry (`LINE`,
   `STATS`, `PITCH`, `MARK`). Tests: a drawn description.
2. **Candidates** (`leafpeek/tools/description_font.py`): from a line's label, its description's lines (whether it has
   `Attack Speed`), its base and change, and, when the description's name reads (`_name` with the windows letters of
   `win-bold14-f`), its item's sub-category, as the spec's Labels says. Tests: each label kind; a sum that does not match
   gives no candidates; an Overall, Hat or Glove item narrows Type to Outfit, Hat or Gloves, and a weapon or an unread name
   does not (criterion 8).
3. **Learning bold12**: `--letters bold12` sources the lines from step 1 and feeds them to `learn`, generalised from 13 rows
   (`NAME_HEIGHT`) to the letters' own height (bold12's `HEIGHT`, 11). Writes `templates/windows/bold12.json` with
   `left_out_missing`. Tests: criterion 4 on drawn lines.
4. **Run on the Windows PC** over every Windows source; record the dry-run report in the implement round; write the overlay.
5. **Fixtures and tests**: the value lines' white ink and texts under `tests/fixtures/windows/bold12/` (criteria 3 and 7), and
   the requirements and change crops (criterion 6). Crossover hash test (criterion 5).
6. **Docs**: docs/recordings.md (the tool's bold12 letters) and design section 9 (the windows overlays so far).
7. Full Windows suite.
