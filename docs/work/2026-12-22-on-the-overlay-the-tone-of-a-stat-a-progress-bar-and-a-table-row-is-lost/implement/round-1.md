# Implement round 1

Branch `overlay-tones`, worktree `.claude/worktrees/overlay-tones`, commit eec823fd. There is no earlier rejection to answer. The item has no
spec or plan of its own: the work follows steps 1 and 2 of the plan of "Draw the part-level tone of pairs, sections, tables, charts and
inputs" (branch `part-tone`), and criteria 2, 3, 4, 8 and 9 of its spec.

## What was done

All code is in `leafpeek/host/overlay_layout.py`.

1. **One rule** (`in_part_tone`), the same as `inPartTone` in the web library's `tone.ts`.
2. **Stat:** the figure in the stat's tone with its mark, unless the value has a tone of its own.
3. **Progress:** the mark and the label, and the filled part of the bar, in the tone.
4. **Table row:** the mark once, before the first cell, and every cell with no tone of its own in the row's tone. A row with an `id`
   stays one button over the whole width, its mark inside.
5. **Room for the mark:**
   - Two stats side by side each get half of the line, so the line asks for the wider one twice. In a card already at its widest, the
     unit is cut, or left out when not even "…" fits.
   - A table that the marks would make wider than its card takes the room from its widest columns, whose texts are cut.

## How it was shown

- **Failing first.** 28 tests failed before the change. The test for no tone and `neutral` passed from the start, as it guards main's
  drawing; it failed once the bar's colour was broken on purpose.
- **The width test notices each rule.** It failed with the narrower columns, the even halves and the cut unit each taken out in turn.
- **Nothing else moved.** Main's own layout file and this one drew 3,000 made-up cards (text sizes 0.6 to 2.5, half with the Mac's own
  text measure), with no tone and with `neutral`: 6,000 comparisons, 0 different.
- **Widths.** 27,706 toned cards whose texts all kept their columns on main: 30 now have a text outside. In all 30 the table was already
  wider than its card on main, which is the other item's fault ("a table wider than its card").

## Tests

Run on the commit above:

- The 7 test files that name `overlay_layout` or `ui_parts`, `-n 2`: 851 passed, 1 skipped, 0 failed.
- Their timing tests in one process: 7 passed, 2 skipped (they need Windows), 0 failed.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 2 warnings (this item has no spec and no plan).

The full suite was not run. The Windows canvas was tested only on the made-up GDI, as this is a Mac.

## What the plan got wrong

- **Its trial code let a mark push text away.** With one toned stat of two, the unit ran into the other stat. In a table that just
  filled its card, the last column was pushed out. The two rules under "Room for the mark" are new.

## Records and documents

- Capability `apps/connect`: it said that the overlay draws every part's tone. It now names the parts whose tone is drawn.
- `docs/plugins.md`, "UI parts": how each part's tone looks, and that a tone on a whole `pairs`, `section`, `table`, `chart` or `input` is not
  drawn yet.
- A release note, for plugin authors. No other documentation entry fires.

## Seen, not changed

- In a table's row without an `id`, a button's text is cut: the column's width leaves out the button's padding. Reproduced
  on main and here: "Reset" is drawn "R…" (with the tests' made-up measure). It needs an item of its own.
