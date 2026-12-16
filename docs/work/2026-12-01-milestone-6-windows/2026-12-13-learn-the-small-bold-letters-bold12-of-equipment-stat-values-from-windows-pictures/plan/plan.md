# Plan

1. **Line finder** (`leafpeek/builtin/descriptions.py`): a function that gives, for each equipment description in a picture,
   its name reading (with the gender mark), whether its box touches the frame's edge, and each stat line's label, value ink
   (white) and, where it has one, base and change, using the reader's own geometry (`LINE`, `STATS`, `PITCH`, `MARK`).
   Tests: a drawn description; a box at the edge is marked.
2. **Candidates** (`leafpeek/tools/description_font.py`), as the spec's Labels says:
   - the item's IDs and kinds from the name and gender (item table); Type from the kinds through the inverse of
     `equipment.TYPE_KINDS`, none for a Type-less kind, the list for an unread name;
   - Attack Speed from `SPEEDS`;
   - a changed stat: "+" and base + change;
   - an unchanged stat: "+" and the standard stat of `equipment.of(name, gender, kind)` when exactly one build is left;
   - no label for Remaining Enhancements, Knockback Chance or a label the table does not name.
   Tests: criteria 8 and 9; a sum that does not match gives no candidate.
3. **Learning by size**: `learn`, `_settle`, `_written`, the default space, `_run` and `committed()` take the letters' size
   (spec "Learning beyond bold14"); bold14 behaves as before (`tests/test_description_font.py` and `tests/test_windows_bold.py`
   unchanged and green). `--letters bold12` feeds step 1's lines, skipping boxes at the edge, and the dry-run says why each
   line was skipped or not taken. Writes `leafpeek/builtin/templates/windows/bold12.json` with `left_out_missing`.
   Tests: criterion 4, including the run from no letters.
4. **Run on the Windows PC** over every Windows source; record the dry-run report in the implement round; write the overlay.
   If it learns too little for criterion 7's floor, write a collection task for more equipment hovers and stop there.
5. **Fixtures and tests**: value lines' white ink and texts under `tests/fixtures/windows/bold12/` (criterion 3), at least one
   whole exact-colour description (criterion 7), the requirements and change crops (criterion 6), the allowed-colour test
   (criterion 10), the pinned `LEARNED` set and no-fallback test (criterion 11), the crossover hash (criterion 5).
6. **Docs**: docs/recordings.md (the tool's bold12 letters), design section 9 (the windows overlays so far),
   `docs/compatibility.md` ("Equipment stats in descriptions" and "Market Analyzer's verdict on a scrolled item", Windows), and
   the Gaps of `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`.
7. `leafpeek check-rules leafpeek/`, `tcw validate`, and the full Windows suite.
