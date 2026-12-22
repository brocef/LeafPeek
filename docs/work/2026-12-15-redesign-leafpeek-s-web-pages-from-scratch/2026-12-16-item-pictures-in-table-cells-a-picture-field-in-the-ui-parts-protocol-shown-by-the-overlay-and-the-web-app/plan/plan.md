# Plan: item icons beside names in tables

Build on `main` after `part-tone` is merged (spec, "Other work it meets"). The tests pass after each step. Steps 1 to 5 are the web
page and can be merged alone; 6 to 8 are the overlay; 7 is the one for the owner's review.

## Before step 1: the owner's yes

Step 1 commits Nexon's artwork for good. Do not commit `item-icons.zip` before the owner has said yes to shipping it.

## 1. The packed file and its command

- **New** `leafpeek/tools/item_icons.py`: copies the repository's folder with Git (shallow, partial, only `data/current/images/items`)
  into a temporary folder, or reads `--from`; checks each picture; clears the colour of fully see-through pixels; writes lossless WebP
  with `cv2`; packs with `zipfile` (stored, fixed dates, sorted by name), beside its place first and then moved in.
- **Change** `leafpeek/tools/tables.py`: the action `icons`; the module's text and `ABOUT` say that the CC BY credit is not for icons.
- **New** `leafpeek/tables/icons.py`: `find(item: int | str) -> int | None` (the spec's table "Which picture"; a name through
  `items.all_named`, since `items.named` gives nothing for a name in two categories), `webp(item_id) -> bytes | None`, `pixels(item_id)` (decoded, kept with a bounded cache). It opens the
  file on first use.
- **New** `leafpeek/tables/item-icons.zip`, from one run of the command.
- **Change** `pyproject.toml`: `tables/*.zip` in the package's data (not a dependency).
- **New** `tests/test_item_icons.py`, with small generated pictures for the command and the real file for coverage.

Done when criteria 1 and 2 pass, and a wheel built from the tree holds the zip.

## 2. The host's check, the view and the kit

- **Change** `leafpeek/host/ui_parts.py`: `item` in `VALUE_FIELDS`; the checks in `check_value`, which is told whether it checks a
  table's cell; `check_panel` replaces each `item` by `icons.find`'s ID or leaves it out, in new objects, so what the plugin sent is not
  changed; `read_value` gives `item` only for a whole number from 1.
- **Change** `leafpeek/ui_parts.py`: `Cell(item=…)`. A `Cell` is made before it is known where it goes, so the kit's `Cell` allows it and
  `Stat` and `Pairs` refuse it.
- **Change** `tests/ui_parts/valid.json`, `refused.json`, `display.json`: new cases only. `display.json` gets only the case in which `item` is
  left out: the web library's reader must pass every case there, and it learns `item` in step 4. Until then the case in which it is
  given is in `tests/test_ui_parts_display.py`.
- **Change** `tests/test_ui_parts_host.py`, `tests/test_ui_parts_display.py`, `tests/test_ui_parts_kit.py`.

Done when criteria 3, 4 and the Python half of 5 pass.

## 3. The page's address for icons

- **Change** `leafpeek/host/web_page.py`: `/item-icons/<digits>.webp`, matched on the path as sent; `Cache-Control: max-age=86400`.
- **Change** `tests/test_web_page.py`.

Done when criteria 7 and 10 (its page half) pass.

## 4. The web library

- **Change** `web/library/src/read/types.ts`, `read/values.ts`: `item`, only when there.
- **New** `web/library/src/parts/ItemIcon.tsx`: the 36-pixel place and, with an ID, the `img` (`alt=""`, `loading="lazy"`).
- **Change** `parts/Table.tsx` (which columns have an item), `parts/Value.tsx` (the place before the mark, the row's mark too), `styles.css` (sharp pixels,
  middle alignment only in cells with the place).
- **Change** `pages/Settings.tsx`: the credit at the foot of LeafPeek's own settings.
- **Change** `tests/ui_parts/display.json`: the case of a given `item`, moved here from `tests/test_ui_parts_display.py`.
- **Change** `web/library/test/read.test.ts` (it reads the shared cases), `test/parts/table.test.tsx`, `test/pages/` for the credit.
- Run `npm test`, then `npm run build:app`, and commit `leafpeek/host/web/app/`.

Done when criterion 6 and the web half of 5 pass, and `tests/test_built_app.py` passes.

## 5. The test plugin

- **New** `tests/plugins/item_table/main.py`, `plugin.yaml`: the rows of the owner's picture, "Leaf" and "Not read" among them, one row
  that can be clicked.

Done when the host's test view of it holds the expected IDs, and the page in the Claude browser matches the owner's picture.

**The web page can be merged here.**

## 6. The shape and the layout, not yet drawn

- **Change** `leafpeek/overlay.py`: `Picture(x, y, width, height, pixels: bytes, across, down, opacity)`, in `Shape`.
- **Change** `leafpeek/plugin.py`: a plugin that yields a `Picture` gets the error an unknown shape gets.
- **Change** `leafpeek/host/overlay_layout.py`: a piece with an icon in `value_pieces`, before the cell's and the row's mark; the place in every cell of a column that has one,
  counted in `_piece_width` and `_column_widths`; the row's height; `dimmed`. A clickable row's button text gets no extra space.
- **Change** `tests/test_overlay_layout.py`, `tests/test_overlay.py`.

Windows' canvas passes over a shape it does not know (`_drawn`), but the Mac's `_draw` would raise. So this step sends `Picture` shapes
and keeps their place only when a constant, `DRAWS_PICTURES`, is true. It is false here, and the tests set it.

Done when criterion 8 passes and today's tests are unchanged.

## 7. The canvases (for the owner's review)

Two commits, touching only `leafpeek/platform/` and tests:

- **Mac:** `leafpeek/platform/mac/overlay.py`: `_picture` and its call in `_draw`; the made image is kept for the same pixels.
  `tests/test_mac_overlay.py`, through `sample_picture`.
- **Windows:** `leafpeek/platform/win/drawing.py`: `_picture` (made to size with `cv2.resize`, already a dependency; premultiplied),
  its call in `_drawn`, its rectangle in `bounds`. `tests/test_win_drawing.py`.

Done when criterion 9 passes and `leafpeek check-rules leafpeek/` exits 0. Name both commits at the top of the report.

## 8. Turn it on

- **Change** `leafpeek/host/overlay_layout.py`: remove `DRAWS_PICTURES`; `leafpeek/devtools/canvas_sample.py`: a `Picture` on the sheet
  (a generated one).

Done when the test plugin's card, drawn in memory on the Mac, matches the owner's picture.

## Documentation Sync

- `docs/plugins.md` [Public-Plugin-API]: `item` in the table of values, the table "Which picture", and a line on older versions.
- `docs/displays.md` [Public-Display-API]: `item` in the view, its reading, and `/item-icons/<ID>.webp`.
- `docs/design.md` [Design-Decision]: section 11 (icons shipped, why, the owner's decision of 2026-12-22), 12.5 and 12.8.
- `docs/game-data.md` [Game-Tables]: the packed file, the command, the credit, and "pictures" out of what is left out.
- `README.md` [Public-API], [Public-CLI-API]: the credit; `leafpeek tables icons`.
- `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules]: `tables icons` among the commands that rewrite LeafPeek's files.
- `docs/look.md`: the icon's two sizes and that they are not in `look.json`, since only tables use them.
- `docs/release-notes/upcoming/2026-12-16-item-pictures-….md` [User-Visible]: "New" and "For plugin authors".
- The three capabilities, and the new term `item-icon`.
- Not fired: `docs/items.md` (learned pictures do not change), `docs/recordings.md`, `docs/compatibility.md` (what LeafPeek reads and
  where it runs do not change), `examples/`.

## Verification

- The page in the Claude browser and the overlay's sample picture, looked at beside the owner's picture (steps 5 and 8).
- The Windows look on a real screen: the Windows session, before QA.
- The size of the packed file, and the largest icon's width and height, written in the implementation round.

## Which step meets which criterion

| Criterion | Step |
|---|---|
| 1, 2 | 1 |
| 3, 4 | 2 |
| 5 | 2, 4 |
| 6 | 4 |
| 7 | 3 |
| 8 | 6, 8 |
| 9, 12 | 7 |
| 10 | 3, 6 |
| 11 | 1, 4, Documentation Sync |
