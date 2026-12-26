# Implement round 1: hovers below a row that does not read, and a reason for every refused hover

The first round; it answers no rejection. Branch `hovers-below-unread`, worktree `.claude/worktrees/hovers-below-unread`, from 177d8cf4. The spec
was not reviewed by anybody else before this was built: no findings had come.

## What was done, by plan step

1. **The simulation** was copied and extended: rows that never read, windows over the list with a shop piece's name, the mouse in any column, the
   reasons, and for each check whether the piece truly stood in that slot when the check was made.
2. **The cape's count** (`leafpeek/builtin/slots.py`, `templates/count-art-moon-and-sun-cape.png`). What stands right of a "1" on the cape's white cloud
   is kept as a picture. Only where all 88 pixels are exactly those, and only in the game's own pictures, the count is not taken for a cut one.
3. **`text_in_view`** (`leafpeek/builtin/player_shop.py`): for each row, whether both text lines are wholly in plain view.
4. **Rule 6** (`hovers.py`, `Hover.clear_above`), with the four conditions in the spec. `leafpeek/helpers/shop_slots.py`: a last row with its text in view is a row.
5. **The reasons** (`Places._why`, `under_mouse.WORDS`, `Analyzer._tell`): five new ones.
6. **The report**: `Analyzer.report`, `Plugins.reports`, `TaskCollector.hear`, `plugins` in `readings.json`.
7. **Records and documents**: three capabilities, `docs/design.md`, `recordings.md`, `plugins.md`, `bundled-plugins.md`, `compatibility.md`, and the release note.
   README, examples, displays, privacy, items, game data and AGENTS.md were looked at; none has a trigger.

## Results

**Tests,** near ones only, on this branch: 3,630 passed, 4 skipped, 1 failed. The failed one, `test_shop_row_covered.py::test_recorded_rows[304-rows-3]`, fails on
177d8cf4 too, and passes with `main` at b1431e54: 15 of the files were run on the two combined in a scratch copy, 2,840 passed, 33 skipped; they combine without a conflict.
`leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no errors.

**Simulation,** 6,000 random shops (3,000 of them first used after the rule was made):

| | Start 177d8cf4 | This branch | Rule 6 off |
| --- | --- | --- | --- |
| Checks made | 11,088 | 11,466 | 12,355 |
| Checks made for a wrong piece | 167 | 166 | 256 |
| of these, a window's piece | 155 | 155 | 242 |
| Pictures of a hover below an unread row, with its check | 3,278 | 4,354 | 6,308 |
| Pictures of a hover again, without check and without reason | 8,012 | 169 | 4,210 |

- No wrong check of this branch is missing on the start.
- Of the 169: 96 are of an item whose own check is there, 52 are the first picture of a hover, and in 21 every row in question is known as another item.
- A harder set (3,000 shops, nearly all pieces alike, many changes): 124 wrong of 8,566, on the start 123 of 8,183. The new one cannot be seen in the pictures: a row
  below the unread one was taken out between two pictures of a hover, and the row that moved up looks the same.

## What the plan and the spec got wrong

- **Condition 1 of rule 6 alone was not safe.** It let through 13 more windows' pieces in 3,000 shops. Conditions 2 to 4 were added, and the spec says so. The advice is now the right end of the row, not the name.
- **`text_in_view` is needed for read rows too,** since a window can lie over the end of a row that reads.
- **Criterion 5 asked too much:** a plain box that hides a digit wholly makes any item's count short, before this change too. The kept picture adds no such case, which is what is tested now.
- **`ShopSlots` was not in the plan.** A never-reading row added at the end of a short list was taken for an empty place, so its hover had no reason.
- **Criterion 2** now speaks of checks when they are made. A right check that stands beside another row after the shop changed had counted as wrong before.

## Not verified

- The whole report picture, which is on the Windows computer. Here the real list was used with a made description.
- The kept picture of the cape comes from that one list. Another background or a sold row leaves the count unread, as before.
- Browser pictures keep the cape's count unread. One test of `test_reader_in_browser.py` was skipped, since the web library is not built in this folder; the others of that file ran.
- The full suite, Windows and the running game.
