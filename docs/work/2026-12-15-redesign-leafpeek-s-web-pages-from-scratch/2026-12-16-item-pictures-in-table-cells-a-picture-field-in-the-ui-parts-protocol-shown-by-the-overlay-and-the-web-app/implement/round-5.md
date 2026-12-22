# Implement round 5: item icons on the overlay, steps 8 to 10 of 10

**This round covers steps 8, 9 and 10 of the plan,** with their documents. With rounds 2 to 4 the item is whole. It answers no rejection.

- Branch `item-icons`, worktree `.claude/worktrees/item-icons`.

## For the owner's review: two commits under `leafpeek/platform/`

- **e8a2c0d2, Mac:** 23 lines added and 2 changed in `platform/mac/overlay.py`, and its tests.
- **fa3d3d35, Windows:** 20 lines added and 5 changed in `platform/win/drawing.py`, and its tests.

Each paints pixels that it is given inside their own rectangle in the overlay's own window. Neither reads, asks, moves or sends anything.

## What was done

1. **The shape** `Picture` (`leafpeek/overlay.py`). It works out its own pixels for a size on the screen, so both systems show the same picture. Each new pixel
   is the average of what it covers: sharp when larger, nothing lost when smaller, no dark edge round half-clear pixels.
2. **The two canvases.**
3. **The layout:** a place of 20 interface pixels, growing with the text size, in every row of a column with items, before the marks and the name.
4. **Asking:** the overlay sends the IDs of rows it draws and lacks, each at most once a minute, and at once when icons are turned on again.
5. **The sample sheet** of the canvases has a made-up picture.

## Criteria

**19, 20 and 21 are met, with tests.** Windows' drawing was tested with its pure module and the stand-ins for Windows, not on Windows.

## Tests, run just now

- The Python tests of the overlay, its layout, both systems' drawing, item icons, UI parts, host, look, run, settings and guards, `-n 2`: **1749 passed, 24
  skipped.** Their timing tests in one process: **13 passed, 2 skipped.**
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors. The full suite was not run.
- The new tests were seen failing first; those of the layout and the overlay's asking failed together, since a name they import did not exist yet. Then 32 rules
  of the new code were broken one at a time. 30 were noticed by a failing test, and one by a crash of the Mac's drawing (a picture of no width). The one not
  noticed is the hint that AppKit shall not smooth: the pixels already lie on whole ones, so it changes nothing there. It stays as a safeguard.
- **Tables without items:** the layout of `origin/main` and this one gave the same shapes for 3,000 made-up tables.

## Looked at

The test plugin's card, drawn in memory by the Mac's canvas with real icons kept from the earlier work; nothing was downloaded. At 1x, 1.25x, 1.5x and 2x, with the
game's interface at double size, and at 150% text size.

- Names stand at the same place before and after the icons come, and rows keep their height. With icons off the card is the one of before.
- Icons are sharp from 1.5x. At 1x an icon of about 30 pixels has 20 to stand in, so small detail is lost, but each can still be told.
- Half-clear shadows look right on both grounds.
- A drawing takes 1.2 ms with 8 icons and 1.1 ms without, and 4.5 ms once, when they all arrive together.

## What the plan or spec got wrong

All are changed there.

- **Each missing ID is asked for again after a minute,** not once only, as the web page does since round 4.
- **A table of many columns** has no room for the places: it shows names alone.
- **An icon is never larger than the game draws it,** so a small one does not fill its place.
- **`leafpeek/plugin.py` did not have to change:** a plugin that yields a `Picture` already gets the error of an unknown shape.
- **The new tests of the layout** have a file of their own, `tests/test_item_icons_overlay.py`.

## Known limits

- **`leafpeek overlay`,** whose host is on another computer, shows names alone: the views hold no pictures.
- **A lock:** the first time an icon is drawn, its pixels are taken from `ItemIcons` under the lock that each view already takes. It is held only to look in
  memory, never during a download or while reading the folder.

## For the Windows session

1. Run `tests/test_overlay.py`, `test_overlay_layout.py`, `test_item_icons_overlay.py`, `test_item_icons_host.py`, `test_win_drawing.py`,
   `test_win_overlay_logic.py` and `test_canvas_widths.py`, then `tools/test.py`.
2. Run `python -m leafpeek.devtools.canvas_sample sheet.png` with `--scale 1`, `1.25`, `1.5` and `2`. Under "A picture", three balls of green checks: sharp, no
   dark or light fringe, and a see-through shadow, on both grounds.
3. With the owner and the game open: `leafpeek run --overlay` with `tests/plugins/item_table` in the plugins folder. Icons come into empty places, no row
   moves, no flicker, the clickable row "Mithril Ore" shows its icon and takes its click, a faded card's icons are faint, and "Item icons" off and on works.

## Records

- `host/item-icons` stays `Partial`, now only for `leafpeek overlay`. `apps/overlay` says that tables show icons.
- Documents: `docs/design.md`, `docs/displays.md`, `docs/plugins.md`, `docs/look.md`, the release note. The README needed nothing new.
