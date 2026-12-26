# Implement round 2: after the spec's two reviews

Branch `hovers-below-unread`, worktree `.claude/worktrees/hovers-below-unread`, with 32b28780 merged in. No review round has judged round 1. This round answers the two spec reviews, which came after it was built.

## The first review

1. **The own inventory is no "row that does not read".** That is said only of a row that the reader shows uncovered (its text in view, or `covered` False) in the last two pictures without a description. Else nothing is said, and a report has `row_never_seen`.
2. **The report's privacy.** Only plugins in LeafPeek's own folder are asked. Only seven fields and the age are taken, each only as a known code, a yes or no, or row numbers. The sentences and the item's name are no longer in it. Tests put a seller's name in every field.
3. **The kept picture is in installed copies:** it lies where `builtin/templates/*` covers it, not in a folder of its own; now with a test.
4. **72 letters:** the sentences built in round 1 were already within it, and the test's limit is as it was.
5. **"The list changed"** comes from the third picture on.
6. **The mouse on the picture stays refused,** said for the owner in the comment beside this round, with a new QA plan.
7. **Browser pictures:** `text_in_view` is given there, but the hand is found only beside the counts. So a hover below an unread row stays refused, and the advice does not show.
8. **The report is taken with the picture,** before the writing thread starts. This was so already.
9. **Documents:** as listed, and `docs/items.md` says how to add such a picture.

## The second review: safety

- **Every row from the unread one down to the hovered one must be in plain view,** read or not, and the hovered one must read, in both pictures. The hand is left out of that where it is found.
- **It costs ordinary hovers nothing.** The hand never covers the row above (0 of 3,168 places on the real list), and wherever the hovered row read, it was in view (1,153 of 1,153). The description covers the row above only where the screen's edge moved it up; then the hover is refused.
- **The gap where row 1 reads is closed too:** a row that reads with something other than the hand or the description over its end stops the hover, with a reason of its own.
- **On real lists** (27 crops): every row that read and was not in view had a window, a description or a dragged item over it. In browser-like copies the only others were hovered rows with the hand on them, which the rule does not ask there.

## Results

Simulation, 6,000 random shops, windows beginning at every height and side:

| | Start 32b28780 | This branch | Rule 6 off |
| --- | --- | --- | --- |
| Checks made | 11,088 | 11,340 | 12,355 |
| Checks made for a wrong piece | 167 | 143 | 256 |
| of these, a window's piece | 155 | 131 | 242 |
| Pictures of a hover below an unread row, with its check | 3,278 | 4,052 | 6,308 |
| The same with nothing unread above | 23,835 | 23,822 | 23,835 |
| Pictures of a hover again, without check and without reason | 8,012 | 1,608 | 4,210 |

- No wrong check of this branch is missing on the start.
- Of the 1,608: 1,371 are of a row that nothing proves uncovered (point 1), 123 are too early to say, 93 have their own check, 21 are of no row as far as is known.
- The harder set: 124 wrong of 8,566, the start 123 of 8,183; the new one is that of round 1.

Tests, near ones only: 4,417 passed, 37 skipped, 4 failed, all in `test_count_hovers.py`, where a shop without `text_in_view` was taken for one with nothing in view. Mended (`main.py`); then that file and the four files of the hovers: 1,438 passed, and 16 files of the others: 1,256 passed, 3 skipped.
Each clause of the rule was taken out once, and tests failed each time. `leafpeek check-rules` exits 0, `tcw validate` has no errors.

## What the plan, the spec and round 1 got wrong

- Round 1 asked only for the nearest row above. A window can begin lower than the unread row, as the inventory's slots lie 44 pixels below its top.
- Round 1's `text_in_view` took the hand over the last letters of a price for a window.
- The simulation left out that a hand which is not found is a cover. It has it now.

## Not verified

- `tools/count_hovers.py` was not run on pictures: the repository has no folder of whole browser pictures, and the owner's data folder was not to be read. The own-inventory case rests on made pictures.
- The whole report picture, the full suite, Windows, and the running game.
- One test of `test_reader_in_browser.py` was skipped, since the web library is not built here; the others of that file ran.
- A window that leaves every row well above readable can still make a wrong check, as on the start (the 131).
