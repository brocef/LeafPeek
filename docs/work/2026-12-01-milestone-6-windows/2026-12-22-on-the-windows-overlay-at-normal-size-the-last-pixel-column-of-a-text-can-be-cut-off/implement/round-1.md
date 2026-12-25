# Implement, round 1

Branch and worktree `last-column`.

**How far ink reaches** (every letter from "!" to U+024F and the look's marks, Segoe UI regular, semibold and bold, Consolas regular and bold): at 9 to 14 pixels up to 2 columns before the text's place and 3 past its width, at 40 pixels 4 and 6, at 80 pixels 9 and 12. The room is 3 or 4 columns, 8 and 15.

**The sample sheet, old code against new** (`python -m leafpeek.devtools.canvas_sample`, real GDI, in memory): the measured widths are the same, and so is every place.

| Scale | Pixels that differ | Widest change in a row |
|---|---|---|
| 1x | 48 of 784,000 | 1 column |
| 1.25x | 4 | 1 column |
| 1.5x | 0 | |
| 2x | 0 | |

No pixel became more see-through: the change only adds ink. Drawing the sheet takes as long as before (0.3 seconds for the four).
