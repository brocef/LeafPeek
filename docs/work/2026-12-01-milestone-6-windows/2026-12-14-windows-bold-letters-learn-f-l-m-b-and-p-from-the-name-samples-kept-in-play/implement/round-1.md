# Implement round 1

## What was done (727f9cb)

1. Each of the six new name lines was checked by eye: Orihalcon Arbion, Meba, Cape INT Scroll: Chaos, Leather, Fragment
   of Magic and Firewood. Each shows only its item's name, white on black, in two colours. They were copied from
   `samples/bold14/4.png` to `9.png` into `tests/fixtures/windows/bold14/`, with their names in `names.json`.
2. A dry run from the committed lines alone, with no data-folder source, gives 25 letters, the same as the dry run over the
   samples. All 12 committed lines are taken.
3. The run without `--dry-run` changed `leafpeek/builtin/templates/windows/bold14.json` only by adding the five entries F,
   L, M, b and p and removing the same five from the left-out list. No existing letter's shape or spacing changed.
4. Design section 9 records the second run: 25 letters, enough for 148 table names by their letters, where the first 20
   were enough for 51. Both counts were made the same way.

## Test results (run just now on 727f9cb, Windows)

- The font tests (`test_windows_bold`, `test_description_font`, `test_descriptions`, `test_font_sets`,
  `test_windows_fonts`, `test_bold_edge`): 141 passed, 14 skipped.
- Whole suite: 2615 passed, 249 skipped, 0 failed.

## What the plan or spec got wrong

Nothing. The capability's description names no letters, so it needs no change, and its `changed:` entry stands for the
wider reading.

## Autonomous decisions

None. The owner asked for the letters to be written, and the steps are the ones `docs/recordings.md` gives.
