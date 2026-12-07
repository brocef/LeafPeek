# Implement, round 5

Step 4 of the plan, from the owner's captures of 2026-12-07 (single pictures saved with the new overlay Capture
button: `capture-20261207-102234` to `-103151`, 16 pictures, full, minimized and compact minimaps).

- **Full title letters:** `leafpeek minimap-font` (trial run first, then for real) with 9 more titled captures
  (Free Market <1>, <2>, <4>, <10>; The Tree Tunnel At the Forest Up North; Tree Dungeon, Forest Up North IX;
  Excavation Site I; Excavation Site <Camp>; Remains <Tomb> I). 12 new letters (`, 0 1 2 4 N U X b h v x`): 51 in
  all, enough for 293 of the 359 titles. A letter gap of 4 columns is now seen too (it was a word gap only);
  the table decides which, as before.
- **Minimized bar, `<` and `>`:** added to the names font (`builtin/templates/names.json`), measured on the three
  bar captures with brackets: `<` 5 columns of ink, 1 empty column before and 1 after; `>` the mirror, 1 before.
  The column after `>` is never seen (titles end with it) and is set to 0, as `)` has. Checked by drawing
  "Free Market <1>" with the font: every column then matches the capture. The names font is shared with the gain
  messages and the status bar; their tests all pass.
- **A space before the bar's colon:** the captures show "Hidden Street :" and "Victoria Road :" with a gap of 4-5
  columns before the colon (one space), where the recordings showed "Dungeon:" with 2. The reader read
  "Victoria Road " and found no such street (`not_in_table`, nothing wrong given). Spaces at the end of the
  street are now dropped before the table is asked: a space has no ink, so it hides nothing. Test:
  `test_a_street_with_a_space_before_the_colon_is_read` (three streets), with `bar(..., spaced=True)`.
- **Recorded tests:** the 16 captures are in `RECORDED` (compact ones expect `no_name_shown`); a recording whose
  expected titles are all None no longer has to read a map.
- Records: design.md (the bar's space; letter counts; captures), `reading/more-panels` Gaps.

Every capture with a name reads its right map, full and minimized. Checks: `.venv/bin/pytest` 1007 passed,
4 skipped; check-rules clean; tcw validate 0 errors.
