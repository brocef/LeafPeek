# Implement round 1

Branch `minimap-height`, worktree `.claude/worktrees/minimap-height`, commits 6fe0c425 to e824218c. No earlier rejection to answer.

The minimap's reader gives `minimap_bottom`, the view carries it, and the overlay's cards start 12 interface pixels below the open minimap.

## What was done

1. **Six pieces for the tests**, in `tests/fixtures/minimap-frame/`, 72 columns wide.
2. **The reader** (`leafpeek/builtin/minimap.py`): `_bottom` follows the right border to the corner. A compared pixel that does not fit gives no value.
3. **The view** (`leafpeek/host/host.py`): `minimap_bottom`, worked out like `minimap_right`.
4. **The held rectangle** (`MinimapPicture` in `leafpeek/host/overlay_layout.py`): down at once, up after 60 seconds, dropped after 3 seconds or at once at
   another picture size or scale. All times come from the clock passed in.
5. **Keeping clear of it**: a dragged card on the map picture is not dimmed.
6. **The overlay** (`_areas` in `leafpeek/host/screen.py`) passes the rectangle on.
7. **Documents and records**, listed below.

## What is on the six pieces

Each was looked at enlarged. None holds a player's name or any chat.

- `perion-dungeon-entrance.png`: the buttons, the end of the map's name ("on Entrance"), a rock and a portal mark on the map picture.
- `free-market-1.png`: the buttons, the end of the map's name ("en Street", "Market <1>"), the frame. The map picture is painted grey.
- `free-market-1-compact.png`: the buttons and the frame. The map picture is painted grey. In the 3 rows under the minimap are a few coloured pixels of
  the scene, with nothing to recognise.
- `bar-henesys.png`: the buttons, the bar's end, some grass.
- `chrome-mac-kerning-city.png`: the buttons, the frame, a strip of Kerning City's map picture with red, green and blue marks and no names.
- `chrome-windows-compact.png`: the buttons, the frame, a strip of a Free Market room's map picture with red and yellow marks and no names.

## The run over the recordings

The same sample as the spec's, 2,034 pictures. 2,007 were read; the other 27 are narrower than 900 pixels or did not open. It took 21 seconds in two processes.

| Minimap | LeafPeek's own capture | Browser, double size |
|---|---|---|
| Full | 1,081 of 1,081 have an edge | 18 of 18 |
| Compact | 51 of 51 | 127 of 127 |
| Minimized | 197 of 197 | 16 of 16 |

- In the other 517 the button is not found, with the reason `not_open`.
- Every map whose name was read has one value for each state, from 142 to 226 for the full minimap and 20 for the bar. The compact ones give 106, 110 or 154.
- Four pictures (`report-item-20261216-*`) show a full minimap whose name does not read; they all give 152.
- The minimap's area is 66 rows high in all of them.

## Time added

The middle value of 200 runs with and without the new part, in turn: 20 microseconds at 1366 x 768, 18 and 20 at 2560 x 1440. In a browser's picture it was
56, where the whole reader takes about 4,600 and varies by more than that. All are under the plan's 0.1 ms.

## Tests

- With `-n 2`: 4,128 passed, 8 skipped, 0 failed. These are the plan's files, every test file that names the minimap, the layout or the view, the other overlay
  files, and the files that read the documents, in two runs (3,446 and 682 passed).
- Timing tests of those files in one process: 94 passed, 2 skipped, 0 failed.
- `check-rules` and `tcw validate`: no findings.
- The new tests were seen failing first. One, for a view with no lower edge, holds on main too; it was seen failing with the check of the number taken
  out. The tests for the dock and for a dragged card were also seen failing with only their own rule taken out.
- The older layout tests are unedited. In `tests/test_minimap.py` the assertion on `produces` changed, and the one on `announced` now covers both edges. In
  `tests/test_host.py` the new key joined the set of keys.
- Nothing changed under `leafpeek/platform/`, `leafpeek/look/` or `web/`, and no dependency.

The full suite was not run.

## What the plan or spec got wrong

- **The dock.** The spec holds the minimap's width for 60 seconds and also says the dock's place does not change. Built as planned, the held width would push
  the dock away from a narrower minimap for that minute. For the dock and the notices the rectangle now ends at the edge the minimap has now.
- **Two pieces painted.** In the two own captures of the Free Market, a part of another player's character and of an empty balloon showed through the map
  picture. Neither is a name or chat, but the map picture, which the reader never looks at, was painted grey.
- **The browser's tolerance is stricter than in the trial code**, which let a few pixels miss and tried three rows. As the spec says, every compared pixel
  must be within 16, at one place. All 145 open minimaps from a browser are still found.
- **`README.md`** needed a row: its table of values lists `minimap_edge`. The plan said it did not.
- **`tests/test_overlay_app.py`**, named in step 6, does not exist. `tests/test_overlay.py` and the other overlay files were run instead.

The plan is corrected in the first, second, fourth and fifth.

## Records and documents

- Capabilities `apps/overlay` and `reading/more-panels`, and the taxonomy's `overlay/keep-out-area`.
- `README.md`, `docs/design.md`, `docs/displays.md`, `docs/plugins.md`, `docs/compatibility.md`, and a release note.

## Not known yet

- LeafPeek's own capture on Windows: marked untested in `docs/compatibility.md`, with the collection task. Without an edge the cards start at 142, as before.
- Nothing was tried in the running game. The QA plan is on the item.
