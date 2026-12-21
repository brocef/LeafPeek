---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at 7dbda370 against origin/main (b0eaf56d), together with the branch's other two report items. They share the branch, the crops and the "-" letter.

The reviewer was Codex, read-only, separate from the implementer. Its `sandbox: read-only` line was checked and HEAD was unchanged. Codex ended DONE with no findings, and I verified its answers.

The full run at 7dbda370 (`tools/test.py`): **8392 passed, 154 skipped**; timing 20 passed, 2 skipped; exit 0.

## Confirmed
- **The border rule** (`_first_line`, `BORDER_FROM`):
  - No glyph in either bold14 font, and no pair at its spacing, fills a whole column: the most is 11 of 13 rows. So the first full column from 228 on is never inside a name.
  - A full column past the name only cuts away ink that is not the name.
  - The borders at 228 and 280 behave as before.
- **The new "5" and "-":** glyph recognition looks for a complete explanation of all ink. It never picks the longest glyph or accepts a partial match. The new "5" and "-", and the existing "S", each read uniquely. There is no standalone Windows "6" yet.
- **The changed test:** `test_an_unread_description_keeps_its_labelled_value_lines_once` now covers the name's end. That keeps the name unread, and keeps its assertions about labelled values and duplicates, without depending on "-" staying unlearned.
- **New pictures:** the two name lines (`cromi-5.png`, `black-red-lined-shoes.png`) hold only the item's name. I checked by eye that no player's name is in any of the committed crops.
- **One owner-data reading changed:** the Chrome picture `player-shops-20261219-123316/016.png` now reads "Emerald Earrings" (+5). The implementer checked by eye that the picture shows "(+5".

## Findings
None.

## Needs a separate change
- **Cromi's bold12 stats:** "Wand", "Average", and a "+106" whose 1 splits. These are outside these three items.
- **(+8), (+9) and (+10)** are still unread. They stay in `tasks/win-plus-n-names.yaml`.
