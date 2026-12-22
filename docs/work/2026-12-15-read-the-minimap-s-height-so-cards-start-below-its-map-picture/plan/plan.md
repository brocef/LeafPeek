# Plan: read the minimap's height, so cards start below its map picture

About 90 lines of product code and 230 of tests. Each step begins with a test that fails, and ends with its test files passing.
The numbers in brackets are the spec's acceptance criteria.

`P` below is `/Users/brian/Projects/LeafPeek/.venv/bin/python`, run from the worktree's top folder. Steps 1 and 2 touch only the
reader, step 3 only the host, steps 4 to 6 only the layout, so nothing on the game changes before step 6.

## Step 1: pieces of recorded minimaps for the tests

Files: `tests/fixtures/minimap-frame/*.png` (new), `tests/test_minimap_bottom.py` (new).

- Cut from the data folder, reading only. Each piece runs from 30 interface pixels left of the WORLD button to 42 right of it, and
  from the picture's top to 3 rows below the minimap. It holds the button, the frame and a strip of the map picture. Look at each
  piece before it is committed: no name and no chat. (Changed while building: in the two own captures of the Free Market the map
  picture is painted grey, since a part of another player's character and of an empty balloon showed there.)
- `perion-dungeon-entrance.png`: `gains-bright-2`, first picture.
- `free-market-1.png`: `capture-20261207-102238`. `free-market-1-compact.png`: `capture-20261207-102237`. Both at double size: keep
  every other pixel.
- `bar-henesys.png`: `capture-20261208-110214`.
- `chrome-mac-kerning-city.png`: `browser-check/20261206-114843/001.png`. `chrome-windows-compact.png`: a picture of
  `browser-check/player-shops-20261219-123426` whose edge is 110. Both halved in 2 x 2 blocks, as `_halved` does.

The test file first only checks that each piece holds one WORLD button and shows the expected state (`minimap.state`).

Done when: `P -m pytest tests/test_minimap_bottom.py` passes.

## Step 2: the reader gives `minimap_bottom`

Files: `leafpeek/builtin/minimap.py`, `tests/test_minimap_bottom.py`, `tests/test_minimap.py`, `tests/test_reading_privacy.py`.

Failing tests first:

- the values on the six pieces [1, 2]. The pieces from a browser are read with `browser=True`, through the helpers
  `tests/test_minimap_browser.py` uses for its own pieces;
- one changed pixel of the border, and one of the corner, gives None; changed pixels of the lower line left of the corner change
  nothing; a piece cut off above its corner gives None [3];
- the map read and the edge not sure: the area's reason is `""`. A black picture: `not_open` [4];
- `areas["minimap"]` is at most 560 x 66 [5].

Then the code:

- constants for the two border columns (38 and 39), the first row looked at (5), the two corners as 8 x 12 pictures with a mask of
  the pixels compared, the bar's end (15), and the browser's limit (16);
- `_bottom(pixels, x, y, shown)`: the first row below the minimap, or None;
- `MinimapReader.read` takes the whole picture from `extend._frame()` and its own place from `Frame.place(area)`. Without a frame
  there is no edge. The value is counted from the area's top;
- `produces` becomes `("map", "minimap_edge", "minimap_bottom")`, the map still first, and the extension lists the value with
  `announced=False`;
- not sure is `Reading()`, with a comment saying why it has no reason.

Change the assertion on `produces` in `tests/test_minimap.py`, and add `"minimap_bottom": OWN` in `tests/test_reading_privacy.py`.

Done when: these pass, with `tests/test_minimap_browser.py` and `tests/test_font_sets.py`.

## Step 3: the view carries it

Files: `leafpeek/host/host.py`, `tests/test_host.py`.

- Failing test: beside the one for `minimap_right`, the same cases for `minimap_bottom`: scale 1; scale 2 with the area not at the
  top; a value kept but not visible; no value; no area [6]. Add the key to the set of new keys (not `OLD_KEYS`) in
  `test_the_view_says_how_reading_goes`.
- Code: `_minimap_bottom(areas)` beside `_minimap_right`, and the key in `view()`.

Done when: `tests/test_host.py` and `tests/test_web_library.py` pass.

## Step 4: hold the minimap's rectangle

Files: `leafpeek/host/overlay_layout.py`, `tests/test_overlay_layout.py`.

- Failing tests on a new class `MinimapPicture`, with a clock the test moves: grows at once; shrinks at 60 seconds and not at 59.9;
  a taller minimap in between starts the 60 seconds again; dropped 3 seconds after the last edge that reaches the column, for an
  edge of 20 and for none; kept through 1.1 seconds of none; dropped at once with another picture size or scale [9, 10, 11].
- Code: `Held.keep` and `Held.see` take the time to hold as an argument, `HOLD` unless given. `MinimapPicture.update(area, right,
  bottom, sizes, picture, now)` gives a `Rect` or None, using `Held` for each edge. `RISE = 60.0` stands beside `HOLD`.

Nothing uses the class yet.

Done when: `tests/test_overlay_layout.py` passes.

## Step 5: keep clear of it, without dimming dragged cards

Files: `leafpeek/host/overlay_layout.py`, `tests/test_overlay_layout.py`.

- Failing tests on `Layout.place`: the card's top for edges of 130, 142 and 226 at scales 1 and 2 [7]; the second column [8]; a
  dragged card over the map picture and one over the first 66 rows [12].
- Code: `KeepOut` gets a field `dims_dragged`, True unless given. `every` in `Layout.place` leaves out those with False.
  `keep_out` takes the rectangle as a last argument, None unless given, and adds it with `dims_dragged=False`.
- Added while building: for the dock and the notices, the rectangle ends at the minimap's right edge as it is now. The width held
  for 60 seconds would otherwise push the dock away from a narrower minimap, against the spec's non-goal on the dock's place.

Done when: `tests/test_overlay_layout.py` passes, its older tests unchanged [13].

## Step 6: the overlay uses it

Files: `leafpeek/host/screen.py` (`_areas` only), `tests/test_overlay_layout.py`.

- Failing tests with `screen_for`: a view with `minimap_bottom` 226 puts the card at 238; the change from 150 to 226 and back [9];
  the map change of 1.1 seconds [10]; a view without the key, with `None`, and with a text in its place puts it at 142 [13].
- Code: `_areas` reads `minimap_bottom` through `layout._number` and passes the rectangle on.

Done when: `tests/test_overlay_layout.py`, `tests/test_overlay.py` and `tests/test_host.py` pass.

## Step 7: documents and records

Files, each under its own trigger:

- `docs/displays.md` [Public-Display-API]: `minimap_bottom` in the list of keys and its own entry.
- `docs/design.md` [Design-Decision]: the minimap's paragraph in the readers' list; "The dock, the cards and the notices" and
  "Keep-out areas" (the last sentence says that the map picture is not kept clear).
- `docs/plugins.md` [Public-Plugin-API]: the sentence on what the cards keep clear of.
- `docs/compatibility.md` [Compatibility]: a row "Where the minimap ends below" for the Mac, Windows (untested, linking the task),
  Chrome on a Mac and Chrome on Windows (double size only).
- `docs/release-notes/upcoming/2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture.md` [User-Visible].
- Capabilities `apps/overlay` (its text and its "Gaps") and `reading/more-panels`; taxonomy `overlay/keep-out-area`.
- `leafpeek/host/overlay_layout.py`: the comment beside `COLUMN_TOP`, which says "assumed".

- `README.md` (added while building): a row for `minimap_bottom` in its table of values, which lists `minimap_edge`.

Not needed: `examples/web_page.py` (it does not use the minimap's edges),
`docs/recordings.md` (nothing changes in how tasks work). The two task files came with this plan.

Done when: `tcw validate` and `P -m leafpeek check-rules leafpeek/` pass.

## Verification

What the tests cannot check, by the implementer:

- Run the reader over up to 60 pictures of each recording and of each browser folder, reading only. Every open minimap has an edge,
  and each map has one value for each state, as in the spec's table. Put the counts in the implement round.
- Time the reader with and without the new part, 200 runs, at 1366 x 768 and 2560 x 1440. It should add less than 0.1 ms.
- `git diff --stat origin/main` shows nothing under `leafpeek/platform/` and no change in `pyproject.toml` [14].

What only the game shows is in the spec's QA plan.

If `home-overlay` is merged first, rebase before step 6. Both change `screen.py`, in different functions.
