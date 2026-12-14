---
verdict: accepted
judges: 2
---

# Review round 1

Three reviews, all read-only, none by the agent that wrote the code:

- Codex for the Mac session reviewed 47be781 and found three defects, fixed in 2e31c4d. It reviewed again at b4dfee0 and
  found one more point (P2), fixed in 9985524. On its last re-review it found no defect in the other items, including the
  first three. It also checked that `Font.parse`'s bool change leaves all six loaded fonts of both sets with identical
  glyph shapes, bytes and spacing, so the crossover path is safe.
- The Mac session's adversarial reviewer said NOT DONE on 2e31c4d, with six findings and several minor points. All are
  fixed in b4dfee0 and 9985524, each with a test that fails without its fix. Implement round 2 answers them point by point.
- The Mac session accepted the item after 9985524.

## Checks

- Whole Windows suite on 9985524: 2437 passed, 249 skipped, 0 failed.
- Whole Mac suite on b4dfee0: 2654 passed, 46 skipped, 0 failed. 9985524 only adds tool checks and their tests.
- check-rules exits 0, `tcw validate` reports 0 errors, and no file has CRLF line endings.

## Criteria

1. **Met** (run by hand on the Windows PC). The dry run over the 17 pictures learns 20 letters, with space 4 as the
   default. It names each picture's item or why it was not taken; since round 2 that includes a box at the frame's edge,
   which is now why tasks 7 and 10 are not taken. It writes nothing.
2. **Met.** `templates/windows/bold14.json` lists the shared letters it did not learn as left out. A run that would lose
   letters writes nothing without `--allow-fewer`.
3. **Met.** The 6 crops in `tests/fixtures/windows/bold14/` hold two colours each (checked by eye and by test). With the
   windows set they read their names; with the crossover set they give None.
4. **Met.** The drawn-line tests in `tests/test_description_font.py` cover every case named, and the edge case now also
   uses real geometry: `tests/test_bold_edge.py` uses the Mac's crops 529, 721 and 624 (a box pushed against the right and
   the bottom edges, with the pointer over one margin).
5. **Met.** The crossover bold14.json's SHA-256 test passes, and every existing descriptions test passes on both PCs.
6. **Met.** The `tests/test_samples.py` cases hold. Since round 2:
   - a line counts only when the frame before showed it too (the 129 then 130 lag keeps nothing);
   - unreadable samples are skipped and named;
   - sample files are written whole and then renamed into place;
   - browser pictures are skipped.
7. **Left to qa.** This needs the game, and is judged from the owner's everyday use.

Capabilities: `tools/description-font` is new, and `reading/item-descriptions` and `tools/development-reports` are
changed, as `capabilities.yaml` says.

## Findings rejected

None. Two were filed as separate items instead, as the reviewer asked:

- one grouping helper for both letter tools;
- guessed spacing marked "predicted".

## Autonomous decisions

- Single pictures (reports and task captures) count without the two-frame rule, because a person checked each by eye.
  Codex confirmed that a lone crop 130 would be taken as the wrong item, which is why the exemption covers only such
  pictures. The Mac session accepted it.
- A box against the frame's edge is refused even when scenery, rather than the box, reaches the edge. This is the
  conservative choice: it may cost a sample, but it never gives a wrong name. Accepted by the Mac session.
- EDGE is 8, not the 4 the reviewer suggested: task win-fonts-descriptions-10's box ends 5 rows above the bottom.
