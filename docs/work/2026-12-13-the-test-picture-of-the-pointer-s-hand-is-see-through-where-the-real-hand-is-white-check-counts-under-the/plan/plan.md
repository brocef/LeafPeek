# Plan: Counts under the pointer's real hand, and test pictures of the whole hand

Written on 2026-12-14 with the spec, and revised the same day after the adversarial review (the hand is now found once per
window, not per slot; the forms come from a search with no seed; the cutting script is a committed tool; a Mac collection
task), and again after the second review (comment 20261214T191126Z: the learner, the NPC shop's browser counts, the
browser-against-Mac comparison, the non-hand groups, the time limit, the halving, the Windows task). Each step leaves the suite passing. Working sketches of steps 1 to 3 were measured in the scratch folder
`/private/tmp/claude-501/s/756149184907/scratchpad/hand2/` (`unseeded.py`, `groups.py`, `consensus.py`, `place.py` for the
pictures; `finder.py` for the search; `sweep2.py`, `replay2.py`, `browsershare.py`, `timing.py`, `shortplaces.py` for the
measurements). The folder may be cleared; each step says all that is needed without it.

Run everything with `.venv/bin/python` and `.venv/bin/pytest` from the main checkout's `.venv` (a worktree has none).
Scripts that read the data folder only read it, and write only in a scratch folder outside the repository.

**Waits on** the collection task `pointer-hand-mac` for step 6, and `pointer-hand-windows` for step 8. Steps 1 to 5 do not.

## Step 1: the cutting tool, the hand's pictures, and checks on them

**Creates** `tools/cut_pointer_hand.py`, `leafpeek/builtin/templates/pointer-hand/*.png` (seven), `tests/test_pointer_hand.py`;
**changes** `pyproject.toml` (package data: add `"builtin/templates/pointer-hand/*.png"`), `docs/design.md` section 10.

`tools/cut_pointer_hand.py` (module docstring with its usage, like `tools/learn_pictures.py`; `from __future__ import
annotations`; reads only):

    .venv/bin/python tools/cut_pointer_hand.py [RECORDING ...] [--out FOLDER] [--check]

1. Frames: every frame of the named recordings (default: every recording in the data folder, `leafpeek.frames.data`), read
   with `leafpeek.frames.pictures`. When `leafpeek.engine.analysis._scale(pixels) == 2`, take every other pixel,
   `pixels[::2, ::2]`, as `analysis._analyse` does for an exact doubled frame (not by its size, so the Windows session's
   frames are treated as the engine treats them; not averaged, which would blend the two copies where the blocks start one
   pixel later) **(decided after the re-review)**; skip frames whose interface is smoothed (sizes the engine does not read
   exactly: today anything but scale 1 at 1366 by 768 and scale 2 at 2560 by 1440 on the Mac; on Windows, whatever
   `_scale` says is exact).
2. In each frame: `cv2.connectedComponentsWithStats` of the non-black pixels (4-connectivity, so each region is closed all
   round by black). Keep a region of 60 to 700 pixels, at most 30 by 30, at least 2 pixels from the frame's edge, holding
   white and at least 30 pixels of `slots.HAND[:5]`. Its picture: the region and its black ring (the pixels beside it, not
   diagonal).
3. Group the pictures by exact equality; count each group's sightings, places (recording, top, left) and recordings. Keep a
   group with 3 or more places. Leave out, before writing and in `--check`, the five groups known not to be the hand (the
   spec's interface icon in three groups and the two item pictures), each named in the tool by a short fingerprint of its
   picture (sha256 of its mask and colours) with what it is; the tool prints them as "not the hand (known)" **(decided after
   the re-review)**. Drop a group whose inside (its non-black pixels) lies, colours and all, within another kept
   group's at a shift of up to 3 pixels and has at least 10 fewer pixels: a hand with something drawn over it. One with a
   few fewer is an outline variant and is kept. (Measured: `pointing-thumb`'s inside has 320 pixels, all within
   `pointing`'s 322: kept; the two covered groups have 271 and 268, within `pointing-thumb`'s 320 and `leaning`'s 317:
   dropped.)
4. For each kept group, up to 300 sightings (chosen with a fixed seed): the crop round each with 2 pixels to spare; each
   pixel's colour where at least 97% share it, kept when it is in the region, or black and touching the region diagonally.
   Placed in 32 by 32 so that its bottom rows sit where `pointing.png`'s do (the back of the hand is the same in every
   form). Written as BGRA with `pictures.write`, named as the spec's table (the tool prints each group's numbers; the names
   are given by the person running it with `--names`, or written as `form-<n>.png` for a person to name).
5. Print, per group: sightings, places, recordings, solid pixels, kept or dropped and why, and one recording, frame and top
   left where it appears exactly (for the owner-data test).
6. `--check`: write nothing; for each kept group say which picture in `leafpeek/builtin/templates/pointer-hand/` it is
   exactly (every solid pixel equal), or `new` or `differs`, and how many times each picture was found; exit 1 if any is new
   or differs.

Run it over every Mac recording; expect the spec's table (seven forms; `open.png` 511 solid pixels and `pointing.png` 396,
pixel for pixel the first search's pictures). Look at each picture enlarged beside the others before keeping it, and record
in the implement round each form kept, its numbers, and each dropped group with its reason.

`docs/design.md` section 10: add a bullet: "**The pointer's hand** (`leafpeek/builtin/templates/pointer-hand/`, one picture
per form the game draws) is cut from lossless recordings by `tools/cut_pointer_hand.py`, which finds the hand with no picture
to start from (a region closed by black holding white and the hand's cream colours, seen at three or more places), and with
`--check` tells whether another computer's recordings show the same forms." and the work item's name.

`tests/test_pointer_hand.py` (`from __future__ import annotations` after the docstring, like every test module):
- `test_each_form_is_a_whole_hand`: for every picture in the folder, read with `pictures.read(path, cv2.IMREAD_UNCHANGED)`:
  32 by 32 by 4; every solid pixel black, white, one of `slots.HAND[:5]` or one of the five shading colours (blue, green,
  red: (170, 153, 136), (119, 102, 85), (221, 204, 170), (153, 136, 102), (136, 119, 102)); the see-through pixels all
  connected to the picture's border (`cv2.floodFill` from the border over see-through pixels reaches all of them); every
  solid pixel next to a see-through one is black. Seven pictures, `open.png` with 511 solid pixels and `pointing.png` with
  396.
- `test_each_form_is_where_it_was_recorded` (`@pytest.mark.owner_data`, skipped without the recordings): a table naming for
  each form one recording, frame and top left where it appears exactly (every solid pixel equal), taken from the tool's
  output; for example the closed hand at `auto-session-20261204-105026` frame 608, top left near (233, 996).

Nothing reads the pictures yet. **Done when** `.venv/bin/pytest tests/test_pointer_hand.py` passes (owner-data test
included), the tool's `--check` over the Mac's recordings exits 0, and spec criterion 1 holds.

## Step 2: the search, `leafpeek/builtin/pointer.py`

**Creates** `leafpeek/builtin/pointer.py`; **adds** tests to `tests/test_pointer_hand.py`.

- Constants with a comment each: `HAND_SEEN = 8` (the fewest of a form's own pixels, not black or white, inside the area for a
  find), `HAND_SHARE = 0.75` and `NEAR_HAND_PICTURE = 24` (browser pictures; the spec's measurement on Chrome's pictures:
  the real hand 0.992 to 1.000, the nearest non-hand at most 0.500), `HAND_SHADES` (the five shading colours).
- `_forms()`, cached with `functools.cache`: per form its colours (int16), solid mask, own mask (solid, not black, not
  white), and the forms' own colours together.
- `_inside(height, width)`, cached with a bounded `functools.lru_cache` (`maxsize=32`; window sizes are few, but a size
  given by a caller must not grow the cache without end): per form, `cv2.matchTemplate` (`TM_CCORR`) of "inside the area" (the area padded by 31
  on every side) with the form's own mask: how many own pixels each placement has inside. Window sizes are fixed, so this is
  worked out once per size.
- `hand_over(area) -> np.ndarray | None` (spec Design 2). Colour masks with `cv2.inRange` (each palette colour, exactly or
  within `NEAR_HAND_PICTURE`; numpy broadcasting over the palette made the sketch 3 to 4 times slower). The own-colour
  mask; None when it has fewer than `HAND_SEEN` pixels.
  - The Mac: per form, one `matchTemplate` of the padded own-colour mask with the form's own mask; candidates where it equals
    the inside count, with at least `HAND_SEEN` inside; each candidate compared directly: every pixel of the form inside the
    area equal.
  - A browser's pictures: three masks, dark (every channel at most 48), light (every channel at least 231) and own (within
    24 of an own colour; the three may overlap, so that this stage passes whatever the next one passes). Per form, the sum
    of their correlations with the form's black, white and own pixels must reach `HAND_SHARE` of the form's pixels inside,
    and the own part `HAND_SHARE` of its own pixels inside and at least `HAND_SEEN`. Then, over the candidates' bounding box
    only, per palette colour, the correlation of "within 24 of this colour" with "the form has this colour": a fit has
    `HAND_SHARE` of the form's pixels inside within 24 of their colour.
  The union of the fits' masks, widened by 1 (`cv2.dilate`, 3 by 3) in a browser's pictures. The sketch (`finder.py`) is
  this; the implementer may make it faster (for example only the forms' shared back of the hand first) if it keeps
  criteria 3 to 9.
- Module docstring: what it finds, that it is called once per window, and that a hand with something drawn over it is not
  found (the older checks in `slots` remain for that).

Tests:
- `test_the_hand_is_found_wherever_it_is_over_a_slot` (spec criterion 5), parametrised by form and by the Mac or a browser:
  the made-up picture with "63" on the 48 by 48 canvas of `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot`;
  the form pasted at every 3rd place from -31 to 31 (rows and columns) on the Mac, every 6th in browser pictures; `hand_over` on the canvas (through `through_browser`
  for the browser) finds a shape wherever at least 8 of the form's own pixels are inside the canvas, and on the Mac the shape
  holds the pasted form's mask inside the canvas; the count read with `hand=` its part over the slot is 63 or None, and 63 at
  some place. `hand_over` on the canvas without the hand is None.
- `test_nothing_is_found_in_the_kept_item_pictures`: every kept item picture (`tests/kept_pictures.py`) with a count, on the
  Mac and through a browser: `hand_over` is None.
- No lasting timing test: criterion 9's per-frame numbers are measured in step 5 (they need the recordings), and a timing
  test on a shared machine fails for reasons of its own.

**Done when** the new tests pass and nothing else changes.

## Step 3: counts use the found hand

**Changes** `leafpeek/builtin/slots.py`, `leafpeek/builtin/inventory.py`, `leafpeek/builtin/shop.py`,
`leafpeek/builtin/player_shop.py`; **adds** tests to `tests/test_pointer_hand.py`.

- `slots.count(slot, left=0, cooldown=False, hand=None)`: in the `else` branch (`slots.py:148-154`), when not under a
  cooldown, `hidden` is true first when `hand is not None and hand[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + PLACE].any()`;
  the older checks follow unchanged. Docstring: `hand` is where the pointer's hand is over the slot, from `pointer.hand_over`.
- `inventory.InventoryReader.read` (`inventory.py:110-114`): `over = pointer.hand_over(area)` once; `_slot(picture, tab,
  hand=None)` gets `over[y:y + SIZE, x:x + SIZE]` or None, and passes it to `slots.count`.
- `shop.ShopReader.read` (`shop.py:204-208`): `over = pointer.hand_over(area)` on the window it is given, before the snapped
  copy is made (`shop.py:205-206`; the copy has the same size, so the mask indexes it). `_rows(window, x, among=None,
  over=None)` (`shop.py:152-169`) passes `slot(over, x, row)` (`shop.slot`, `shop.py:146-149`, cuts any array of the window's
  size) to `slots.count`, or None. `_rows`' new argument is last and optional, as `tools/learn_pictures.py` and
  `tests/test_windows_fonts.py:269` call it.
- `player_shop.read_window(window)` (`player_shop.py:306-320`), which tests call directly: `over = pointer.hand_over(window)`
  once, and `_row(window, row, over=None)` (`player_shop.py:269-289`) passes `over[y:y + SIZE, x:x + SIZE]` or None to
  `slots.count` (`:284`).
- `leafpeek/engine/learning.py`, `Learner._inventory` (`:101-128`): it counts the items it names (`:117` and `:127` call
  `slots.count(picture)` with no hand). It calls `pointer.hand_over` once on the inventory's window in the picture it is
  given (`pixels[y:y + 276, x:x + 174]` at the window's corner; the picture is already at the interface's size and is never a
  browser's, `:43-48`) and passes each slot its part **(decided after the re-review: the learner finds the hand itself,
  which is simpler than carrying the outline in the reading's value)**. Test (in `tests/test_pointer_hand.py`):
  `test_a_learned_item_under_the_hand_is_never_counted_short`: an item not in the table, learned as `tests/test_learning.py` teaches one,
  with a form pasted over its slot at a place where `slots.count` without `hand` reads it short; the learner's count is the
  count or None.
- Module comments of `slots.py`: the hand is first found by its pictures, once per window; the older checks remain for covers
  that are no known form.

Tests (spec criteria 3 and 4), in `tests/test_pointer_hand.py`, pasting forms with `fakes.pasted`:
- `test_a_count_is_never_read_short_with_the_hand_s_shape_given`, parametrised by form and by the Mac or a browser: the
  canvas as above; the counts of criteria 3 and 4; every place from -31 to 31; the pasted form's shape over the slot passed
  as `hand` (widened by 1 for the browser); every reading the count or None, and the count read at some place.
- `test_the_open_hand_was_read_short_without_its_shape`: the same over "14" with the open hand on the Mac, `hand` left out:
  at least one reading of 1 (the test has force; criterion 3's last sentence).

**Done when** the new tests pass and `.venv/bin/pytest tests/test_inventory.py tests/test_shop.py tests/test_shop_covers.py
tests/test_player_shop.py tests/test_descriptions.py tests/test_browser_recordings.py tests/test_cooldown.py` passes
unchanged (the old fixture is no form, so nothing is found in it).

## Step 4: the existing tests use the real hand

**Changes** `tests/fakes.py`, `tests/test_inventory.py`, `tests/test_shop.py`, `tests/test_shop_covers.py`,
`tests/test_descriptions.py`, and `leafpeek/builtin/slots.py` (comments only); **deletes** `tests/fixtures/pointer-hand.png`.

- `tests/fakes.py`: `HAND_FORMS`, a dict of every form's name to its picture read from the package folder; `POINTER_HAND =
  HAND_FORMS["open"]`; `hand(form="open")` returns `(colours, where)` as `white_pointer_hand` did. Delete
  `white_pointer_hand` and its comment.
- `tests/test_inventory.py:130`, `tests/test_shop.py:158`, `tests/test_shop_covers.py:23`: `HAND = fakes.POINTER_HAND`.
  `tests/test_descriptions.py` and `tests/test_shop_covers.py`: `white_pointer_hand()`/`white_hand()` become `hand()`.
- `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot` (`tests/test_inventory.py:222-251`): pass the pasted
  hand's shape over the slot as `hand` (widened by 1 for the browser). It then tests the rule with the real open hand at
  every place, at today's speed.
- `SHORT` (`tests/test_inventory.py:200-207`) was found with the old picture. Replace it with the places measured with the
  real forms: the spec's re-measurement (each form pasted at every place over that inventory, 1 pixel apart, read on `main`
  with the Mac's exact colours) found 44 places: closed-thumb-out 25, closed 8, open 6, leaning 2, and pointing,
  pointing-thumb and leaning-far 1 each (for example the open hand's top left at (212, 114) reads 63 as 6, the closed hand's
  at (137, 242) reads 150 as 1); the scratch `shortplaces.py` printed them, and the implementer measures them again with the
  committed pictures (in browser pictures too, adding any place found there). `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short` pastes, at each
  place, the form that read short there, through `analyse` (so the reader's own `hand_over` runs), on the Mac and in browser
  pictures (spec criterion 6). Keep its comment's purpose and say the places were found with the real forms.
- `test_shop_covers.py`: `test_the_hand_hides_a_digit_s_place_wherever_it_could` counts the places where 20 or more of the
  hand's colours fall in a digit's place (514 with the old picture): put the new number with the open form, and check that
  `_hand_hides` is still true at each; update `HAND_BODY`'s comment (`slots.py:24-25`) with the new number and the fewest
  body pixels found there. Remove `SAME_AS_BEFORE`, `old_count` and the comment above them;
  `test_a_count_beside_a_scroll_is_never_read_short_under_the_hand` is parametrised by every form instead of "white hand"
  (keep "row-2's piece", which tests the older checks), passes the pasted form's shape as `hand`, and asks for no count read
  short (spec criterion 6).
- `test_descriptions.py` (the covered-dot item's tests, `2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-the-game-moves-the-box-up-near-the-screen`):
  `test_a_recorded_description_with_its_dots_hidden_is_covered` (`:378-389`) pastes the hand with its top left 2 above and 2
  left of each dot. With the real open hand that leaves the dot in view (measured by the first planner: 7 of its frames fail
  at `:386`), because what covered the dot there was the old picture's leftover diagonal, which is not the hand. Paste it so
  that the hand's own pixels cover the dot (choose the offset by measuring with the open hand, for example the finger's tip
  over it), and say why in the comment. Each of `HAND_PLACES` (`:80`) must still hide the synthetic description's dot; if
  one no longer does, choose another place that does. Note in the implement round that these tests, which belong to the
  covered-dot item, changed, and why.
- `test_shop.py`: `test_a_price_under_the_pointer_in_a_browser_is_never_read_wrongly` keeps its places.
- `git grep -n "pointer-hand.png\|white_pointer_hand\|white_hand"` finds nothing (criterion 2).

**Done when** `.venv/bin/pytest tests/test_inventory.py tests/test_shop.py tests/test_shop_covers.py tests/test_descriptions.py
tests/test_pointer_hand.py` passes, criterion 2 holds, and criterion 10's times hold: `tests/test_inventory.py` and
`tests/test_shop_covers.py` within the spec's limits, the new tests within theirs. If a limit is passed, make the search
faster first; cut places only to the spec's minimum.

## Step 5: the recordings and the time, measured

No file changes in the repository. With scratch scripts (as the spec's `replay2.py` and `timing.py`):
- every frame of every recording through `analyse(pixels, [inventory.EXTENSION, shop.EXTENSION, player_shop.EXTENSION])`,
  once with this branch and once with `main` (each imported from its own checkout, in separate processes), each
  `slots.count` call's result in order; then the browser copies of every 5th frame (`tests/test_browser_recordings.py`'s
  `as_browser`, start (0, 0), seed 0) and every picture in `~/LeafPeekData/browser-check/*/`, through `analyse(...,
  BUILT_IN_EXTENSIONS, browser=True)`. Criterion 8: the only differences are counts left unread, at most 1% of those read,
  each in a slot where the hand was found. Write the totals and each difference into the implement round, with whether each
  lost count was right (compare with the slot in frames before and after). If a count is lost with no hand found, or more
  than 1%, stop and return to spec.
- the NPC shop's counts in browser pictures, which the spec's measurement left out (its script found slots by their place in
  memory in the window given, and the NPC shop reads a snapped copy): this time each reader runs as committed, and
  `slots.count` is wrapped only to record each call's result and the `hand` it was given (`hand.any()`), so every reader's
  counts are compared, the NPC shop's included **(decided after the re-review)**.
- the browser-against-Mac comparison (spec criterion 8, and the main test of `HAND_SHARE`): for each browser copy of a
  recorded frame, `hand_over` on each reader's window in the copy and in the original exact frame (the same window, as the
  engine places it in each); every browser find (form, top, left) lies on the hand as spec criterion 8 says (within 3
  pixels of a Mac find, or within the hand's 32 by 32 box where the Mac cannot match it exactly, each listed), and every count the
  browser copy leaves unread that `main` read is in a slot where the Mac's search found the hand. Write the number of
  browser finds, Mac finds and any browser find with no Mac find near into the implement round. A browser find away from the
  hand: stop and return to spec with `HAND_SHARE`.
- the time of criterion 9: `hand_over` on each window of every 20th recorded frame (Mac) and of each Chrome picture, best
  of 5, in one process with nothing else running; the 95th percentile and the largest per frame, against the spec's limits.
  Also the whole reader call (`InventoryReader.read`, `ShopReader.read`, `PlayerShopReader.read`) per window, best of 5,
  stated for information: the built-in readers are not held to design 12.6's 50 ms (spec criterion 9).
- the `SHORT` places of step 4, if not already measured there.

## Step 6: real frames of the case (waits on the collection task `pointer-hand-mac`)

When `tasks/events.jsonl` says the task is complete (docs/recordings.md, "Watching for results"): check each result with
`leafpeek recording moments`, look at the frames where the owner pressed (the game may draw the item's picture beside the
pointer while it is held: such frames are a cover the older checks handle, and are named in the round), cut the parts where the pointer moves over counts into `recordings/` (category as
docs/recordings.md says), and find with `tools/cut_pointer_hand.py --check` that every form there is one of the pictures (a
new form: add it as in step 1, and its sweeps). Then a scratch script lists the frames where a found form's white pixels lie
in a count's next digit's place (through the readers, with `hand_over`'s shape and the form's own white pixels).

**Creates** an owner-data test in `tests/test_pointer_hand.py`, `test_real_frames_with_the_hand_s_white_over_a_next_digit`
(`@pytest.mark.owner_data`, skipped without the cut parts): those frames, named in a table, through `analyse` with the three
readers: no count read short (each count is None or the count read in the same slot in the nearest frame without the hand
near), and the table is not empty (spec criterion 7). State in the implement round how many frames, and how many of them
`main` reads short. Delete `tasks/pointer-hand-mac.yaml` in that commit, and the task's folder in the data folder as
docs/recordings.md, "Finishing", says.

## Step 7: capabilities and design

**Changes** `docs/capabilities/reading/inventory/tcw-capability.yaml`, `docs/capabilities/reading/shops/tcw-capability.yaml`,
`docs/capabilities/reading/player-shops/tcw-capability.yaml`, `docs/design.md`.

- Inventory and shops, Gaps: replace "A count partly under the mouse pointer is left unread; from a browser's screen sharing a
  few such counts are still read short." with: "A count partly under the mouse pointer is left unread. The pointer's hand is
  known in the forms recorded on the Mac (its finger moves: seven forms); another form, or the hand with something drawn
  over it, is caught only by the colours of the hand beside the count, and could leave a count read short. From a browser's
  screen sharing a few counts beside the hand's outline are still read short." Player shops, Gaps: add the same two
  sentences about the pointer (it reads counts with the same reader, `player_shop.py:284`).
- `docs/design.md`, section 6.5's inventory bullet (the sentence "a count that the mouse hides in part is not read"): add
  "The pointer's hand is found once per window by its pictures, every form recorded (`leafpeek/builtin/templates/pointer-hand/`),
  and a count is not read when the hand reaches into its next digit's place; colour checks catch other covers." and the
  work item's name.
- `tcw validate`: 0 errors.

## Step 8: Windows (waits on the collection task `pointer-hand-windows`)

The Mac steps can be reviewed without it; the item does not go to qa until this is done. The Windows session (`lp-win`),
when `tasks/events.jsonl` on that computer says the task is complete:
- runs `tools/cut_pointer_hand.py --check` over the task's recording and over its own recordings (the tool takes every
  other pixel when `_scale` says 2, as the engine does); it must exit 0, and the open and the pointing hand must each be found at least 20 times
  (spec Design 6). If one is found fewer times, the task is repeated with that form asked for, rather than the check
  passed on fewer;
- a form that is new or differs: add it as in step 1, and run steps 2 to 4's tests with it, on both computers;
- runs the whole suite on Windows;
- writes what it found into the implement round, deletes `tasks/pointer-hand-windows.yaml` in that commit, and the task's
  folder in the data folder as docs/recordings.md, "Finishing", says.

## Step 9: the whole check

`.venv/bin/pytest` (all, owner-data tests included), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `--durations=0` for
criterion 10, `tcw validate`.

## Documentation Sync

- `docs/design.md` 10 (step 1) and 6.5 (step 7).
- Capabilities (`reading/inventory`, `reading/shops`, `reading/player-shops`): step 7, as `capabilities.yaml` declares.
- Taxonomy: no change.
- `docs/recordings.md`, `docs/items.md`, README, changelog: nothing they describe changes. The test pictures moving from
  `tests/fixtures/` to the package is described in the test modules' docstrings; the tool, in its own docstring and design 10.

## Follow-up

- `2026-12-14-the-pointer-s-colours-in-slots-hand-one-is-not-the-hand-s-four-of-its-shading-colours-are-missing` (filed,
  blocked by this item): whether `slots.HAND` should lose (204, 204, 187) and gain the shading colours, and merging this
  item's `HAND_SHADES` and `NEAR_HAND_PICTURE` with `HAND` and `NEAR_HAND` (a comment there says so).
- "One pointer finder per frame shared by slots, shop rows, descriptions' covered dot and the level reader" (filed, low):
  this item's `pointer.hand_over` is called by three readers on their own windows; one search per frame, shared, would serve
  the other readers that ask where the pointer is.

## Verification

Not covered by a lasting test:
- That the pictures are every form the game draws: step 1 finds what was recorded, with no seed; the Mac task adds the
  moments most likely to show more; a form never recorded is a gap (step 7). The reviewer should look at each picture
  enlarged and at the dropped groups' reasons.
- The recordings' losses (criterion 8) and the per-frame time (criterion 9) are measured once (step 5): they need the whole
  data folder and take about 10 minutes.
- In the game (QA plan): the pointer moved over counts in the inventory and shops on the Mac and Windows.
