# Plan: Counts under the pointer's real hand, and test pictures of the whole hand

Written on 2026-12-14 with the spec. Each step leaves the suite passing. Working sketches of steps 1 and 2 were measured in
the scratch folder `/private/tmp/claude-501/s/756149184907/scratchpad/hand/` (`scan2.py`, `scan3.py`, `consensus.py` for
the pictures; `variants.py`, sketch `W4`, for the reader; `sweep.py`, `replay.py`, `brreplay.py` for the measurements). The
folder may be cleared; each step says all that is needed without it.

Run everything with `.venv/bin/python` and `.venv/bin/pytest` from the main checkout's `.venv` (a worktree has none). Scripts
that read the data folder only read it, and write only in a scratch folder outside the repository.

## Step 1: the hand's pictures, and checks on them

**Creates** `leafpeek/builtin/templates/pointer-hand/*.png` and `tests/test_pointer_hand.py`; **changes** `pyproject.toml`
(package data: add `"builtin/templates/pointer-hand/*.png"`).

Cutting the forms, with a scratch script outside the repository:

1. For every frame in `~/LeafPeekData/recordings/*/frames/*.png` of 1366 by 768 (as it is) or 2560 by 1440 (halved,
   `[::2, ::2]`), other sizes skipped: find every place where at least 60% of the cream pixels (`slots.HAND[:5]`) of either
   seed form match exactly. The seed forms are the old fixture's solid cream pixels (`git show HEAD:tests/fixtures/pointer-hand.png`)
   and the pointing hand as it shows in `auto-session-20261204-105026` frame 625 (halved), top left at row 414, column 545.
   Places are proposed by votes of the (204, 187, 170) pixels (a vote is a frame pixel of that colour minus a seed pixel's
   place) and kept when the votes reach 40% of that colour's pixels in the seed. Skip places within 4 pixels of the frame's
   edge. Cut the 32 by 32 picture at each.
2. Group the cuts by the exact pattern of their cream pixels (a code per pixel: which of `HAND[:5]` it is, or none), and
   merge groups that are the same pattern shifted by up to 2 rows or columns (the votes place one hand at several
   neighbouring tops).
3. For each group of at least 10 cuts, in at least 2 recordings or 10 frames, its picture: each pixel's colour where at least
   97% of the group's cuts share it, see-through elsewhere. Keep it when it passes the checks below and is not another kept
   form with something drawn over it (look at each kept picture enlarged beside the others; the spec found such groups with a
   white box over the hand's lower right, for example). Expected, from the spec: the open hand (511 solid pixels), the
   pointing hand (396), the pointing hand with its thumb's outline 1 pixel different (seen 17 times), and at least five finger
   positions (seen 178, 84, 48, 23 and 21 times). Name each by its shape (`open.png`, `pointing.png`, `pointing-thumb.png`,
   `finger-bent.png`, ...). Record in the implement round each form kept, how many times and in how many recordings it was
   seen, and each group dropped with its reason.
4. Write each with a see-through channel (BGRA) through `leafpeek.frames.pictures.write`.

`tests/test_pointer_hand.py` (`from __future__ import annotations` after the docstring, like every test module):
- `test_each_form_is_a_whole_hand`: for every picture in the folder, read with `pictures.read(path, cv2.IMREAD_UNCHANGED)`:
  32 by 32 by 4; every solid pixel black, white, one of `slots.HAND[:5]` or one of the four shading colours (170, 153, 136),
  (119, 102, 85), (221, 204, 170), (153, 136, 102); the see-through pixels all connected to the picture's border (no hole
  inside the hand: `cv2.floodFill` from the border over see-through pixels reaches all of them); every solid pixel next to a
  see-through one is black (the outline is closed). At least two pictures, `open.png` with 511 solid pixels and
  `pointing.png` with 396.
- `test_each_form_is_where_it_was_recorded` (`@pytest.mark.owner_data`, skipped without the recordings): a table naming for
  each form one recording, frame and top left where it appears exactly (every solid pixel equal), taken from step 1's cuts;
  for the open hand `gains-bright` frame 117 or another the cutting found, for the pointing hand `auto-session-20261204-105026`
  frame 625 at (414, 545) halved.

Nothing reads the pictures yet. **Done when** `.venv/bin/pytest tests/test_pointer_hand.py` passes (owner-data test included)
and spec criterion 1 holds.

## Step 2: the reader finds the hand by its pictures

**Changes** `leafpeek/builtin/slots.py`; **creates** tests in `tests/test_pointer_hand.py`.

In `slots.py`:
- Constants with a comment each: `HAND_SEEN = 8` (the fewest of a form's own pixels, not black or white, inside the slot for
  it to count as found), `HAND_SHARE = 0.85` and `NEAR_HAND_PICTURE = 24` (browser pictures: the share of a form's pixels
  inside the slot within this of their colour, each channel), and the shading colours as `HAND_SHADES`.
- `_hand_forms()`, cached with `@functools.cache` (the pictures do not depend on the font set): each form's colours, its solid
  mask, its own pixels (solid, not black, not white) and its palette, read once from the folder with `pictures.read`.
- `_hand_over(slot) -> np.ndarray | None`, as in spec Design 2. First a cheap test: fewer than `HAND_SEEN` pixels of
  `HAND[:5]` and `HAND_SHADES` in the slot (snapped with `NEAR_HAND_PICTURE` in a browser's pictures) returns None. Then for
  each form, with the slot padded by 31 on every side and an "inside" mask: `cv2.matchTemplate(..., cv2.TM_CCORR)` of the
  inside mask with the form's mask (pixels of the form inside the slot), with the form's own mask (own pixels inside), and,
  summed over the form's palette, of "the slot has this colour" (exact; in a browser's pictures after `snapped` to the
  palette with `NEAR_HAND_PICTURE`) with "the form has this colour". A placement is found where the colour matches equal the
  pixels inside (exact) or reach `HAND_SHARE` of them (browser), with at least `HAND_SEEN` own pixels inside. Return the
  union of the found placements' masks over the slot, widened by 1 pixel all round in a browser's pictures (`cv2.dilate`
  with a 3 by 3 kernel).
- In `count`, the `else` branch (`slots.py:148-154`): when not under a cooldown, before `_hand_hides`, `over = _hand_over(slot)`
  is worked out once per call (not per place), and `hidden` is true when `over` is not None and
  `over[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + PLACE].any()`. The older checks follow unchanged.
- Update `count`'s and the module's comments to say the hand is first found by its pictures, and that the older checks
  remain for covers that are no known form.

Tests, in `tests/test_pointer_hand.py`, all pasting forms with `fakes.pasted` (existing) and reading through `slots.count`:
- `test_a_count_is_never_read_short_under_any_form` (spec criterion 3), parametrised by form and by the Mac or a browser
  (`extend._BROWSER`, `through_browser` from `tests/test_inventory.py`): the made-up picture and canvas as
  `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot` builds them (`tests/test_inventory.py:222-251`); the
  counts of criteria 3 and 4; every place from -31 to 31; every reading the count or None, and the count read at some place
  (it is not refusing everything).
- `test_the_open_hand_was_read_short_before` : with `slots._hand_over` replaced (monkeypatch) by one returning None, the
  open hand over "14" on the Mac gives at least one reading of 1 (it shows the test has force; spec criterion 3's last
  sentence).
- `test_a_slot_without_the_hand_costs_nothing_more` (criterion 7): `slots.count` on the made-up picture with "552", best of
  five runs of 2,000 calls, with `_hand_over` in place and replaced by `lambda slot: None`: the difference at most 0.1 ms a
  call; with the open hand pasted at (8, 8), at most 5 ms a call.

Measure the time of the new tests with `--durations=0`; if criterion 8's 120 seconds (with step 3's sweeps) is passed, speed
up `_hand_over` first (for example only the colours the slot has, or the placements the cheap test allows), and only then
cut the counts of the other forms to the spec's minimum.

**Done when** the new tests pass, `.venv/bin/pytest tests/test_inventory.py tests/test_shop.py tests/test_shop_covers.py
tests/test_descriptions.py tests/test_browser_recordings.py tests/test_cooldown.py` passes unchanged (the old fixture is no
form, so nothing found in it changes those tests), and the force test fails when `count`'s new lines are taken out.

## Step 3: the existing tests use the real hand

**Changes** `tests/fakes.py`, `tests/test_inventory.py`, `tests/test_shop.py`, `tests/test_shop_covers.py`,
`tests/test_descriptions.py`, and `leafpeek/builtin/slots.py` (comments only); **deletes** `tests/fixtures/pointer-hand.png`.

- `tests/fakes.py`: `POINTER_HAND` becomes the open form read from `leafpeek/builtin/templates/pointer-hand/open.png`;
  `HAND_FORMS`, a dict of every form's name to its picture; `hand(form="open")` returns `(colours, where)` as
  `white_pointer_hand` did. Delete `white_pointer_hand` and its comment.
- `tests/test_inventory.py:130`, `tests/test_shop.py:158`, `tests/test_shop_covers.py:23`: `HAND = fakes.POINTER_HAND`.
  `tests/test_descriptions.py` and `tests/test_shop_covers.py`: `white_pointer_hand()`/`white_hand()` become `hand()`.
- Run the four files and fix what the new picture changes, each keeping its purpose. Measured in a scratch copy of `main`
with only the picture swapped (no reader change): `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot`
fails on the Mac (11 read as 1) and in browser pictures (44 as 4), `test_the_hand_hides_a_digit_s_place_wherever_it_could`
fails (the 514), the scroll sweep fails for "11" beside the Intermediate scroll (read as 1), and 7 of the recorded
description tests fail; after step 2 the count tests are expected to pass, the rest is fixed here:
  - `test_shop_covers.py`: `test_the_hand_hides_a_digit_s_place_wherever_it_could` counts the places where 20 or more of the
    hand's colours fall in a digit's place (514 with the old picture): put the new number, and check that `_hand_hides` is
    still true at each; update `HAND_BODY`'s comment (`slots.py:24-25`) with the new number and the fewest body pixels found
    there. Remove `SAME_AS_BEFORE` and `old_count` and the comment above them; `test_a_count_beside_a_scroll_is_never_read_short_under_the_hand`
    then asks for no count read short, and is parametrised by every form instead of "white hand" (keep "row-2's piece").
    Spec criterion 5.
  - `test_inventory.py`: `SHORT` (`:205-207`) lists places where the old picture made counts short; keep it and the test as
    they are (any place where the new hand is: none may read short). The comment says the places were found with the old
    picture.
  - `test_descriptions.py`: `test_a_recorded_description_with_its_dots_hidden_is_covered` (`:378-389`) pastes the hand with
    its top left 2 above and 2 left of each dot. With the real open hand that leaves the dot in view (measured: 7 of its
    frames fail at `:386`), because what covered the dot there was the old picture's leftover diagonal, which is not the
    hand. Paste it so that the hand's own pixels cover the dot (choose the offset by measuring with the open hand, for
    example the finger's tip over it), and say why in the comment. Each of `HAND_PLACES` (`:80`) must still hide the
    synthetic description's dot (the tests assert it); if one no longer does, choose another place that does.
  - `test_shop.py`: `test_a_price_under_the_pointer_in_a_browser_is_never_read_wrongly` keeps its places.
- `git grep -n "pointer-hand.png\|white_pointer_hand\|white_hand"` finds nothing (criterion 2).

**Done when** `.venv/bin/pytest tests/test_inventory.py tests/test_shop.py tests/test_shop_covers.py tests/test_descriptions.py
tests/test_pointer_hand.py` passes and criterion 2 holds.

## Step 4: the recordings, measured

No file changes in the repository. With a scratch script (as the spec's `replay.py`): every frame of every recording in the
data folder through `analyse(pixels, [inventory.EXTENSION, shop.EXTENSION, player_shop.EXTENSION])`, once with this branch's
`slots.py` and once with `main`'s (import each from its own checkout, in separate processes), recording each `slots.count`
call's result in order. Then the browser copies: every 5th frame through `tests/test_browser_recordings.py`'s `as_browser`
(start (0, 0), seed 0) and `analyse(..., BUILT_IN_EXTENSIONS, browser=True)`, plus every picture in
`~/LeafPeekData/browser-check/*/`. Criterion 6: the only differences are counts left unread, at most 1% of those read, and
`_hand_over` finds the hand in each such slot. Write the totals and each difference into the implement round. If a count is
lost with no hand found, or more than 1%, stop and return to spec.

## Step 5: capabilities and design

**Changes** `docs/capabilities/reading/inventory/tcw-capability.yaml`, `docs/capabilities/reading/shops/tcw-capability.yaml`,
`docs/capabilities/reading/player-shops/tcw-capability.yaml`, `docs/design.md`.

- Inventory and shops, Gaps: replace "A count partly under the mouse pointer is left unread; from a browser's screen sharing a
  few such counts are still read short." with: "A count partly under the mouse pointer is left unread. The pointer's hand is
  known in the forms recorded on the Mac (its finger moves); another form is caught only by the colours of the hand beside
  the count, and could leave a count read short. From a browser's screen sharing a few counts beside the hand's outline are
  still read short." Player shops, Gaps: add the same two sentences about the pointer (it reads counts with the same reader,
  `player_shop.py:284`).
- `docs/design.md`, section 6.5's inventory bullet (the sentence "a count that the mouse hides in part is not read"): add
  "The pointer's hand is found by its pictures, every form recorded (`leafpeek/builtin/templates/pointer-hand/`), and a count
  is not read when the hand reaches into its next digit's place; colour checks catch other covers." and the work item's name.
- `tcw validate`: 0 errors.

## Step 6: the whole check

`.venv/bin/pytest` (all, owner-data tests included), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `--durations` for
criterion 8, `tcw validate`.

## Step 7: Windows (waits on the collection task `pointer-hand-windows`)

The Mac steps can be reviewed without it; the item does not go to qa until this is done. The Windows session (`lp-win`),
when `tasks/events.jsonl` on that computer says the task is complete:
- runs step 1's search over the task's recording and over its own recordings (exact sizes only), and checks that every group
  of at least 10 cuts is exactly one of the pictures (every solid pixel equal);
- a form that is new or differs: add it as in step 1, and run step 2's tests with it, on both computers;
- runs the whole suite on Windows;
- writes what it found into the implement round, deletes `tasks/pointer-hand-windows.yaml` in that commit, and the task's
  folder in the data folder as docs/recordings.md, "Finishing", says.

## Documentation Sync

- `docs/design.md` 6.5: step 5.
- Capabilities (`reading/inventory`, `reading/shops`, `reading/player-shops`): step 5, as `capabilities.yaml` declares.
- Taxonomy: no change.
- `docs/recordings.md`, `docs/items.md`, README, changelog: nothing they describe changes. The test pictures moving from
  `tests/fixtures/` to the package is described in the test modules' docstrings.

## Follow-up

- `2026-12-14-the-pointer-s-colours-in-slots-hand-one-is-not-the-hand-s-four-of-its-shading-colours-are-missing` (filed,
  blocked by this item): whether `slots.HAND` should lose (204, 204, 187) and gain the shading colours.

## Verification

Not covered by a test:
- That the pictures are every form the game draws: step 1 finds what was recorded; a form never recorded is a gap (step 5).
  The reviewer should look at each picture enlarged and at the dropped groups' reasons.
- The recordings' losses (criterion 6) are measured once (step 4), not by a lasting test: the run takes about 10 minutes.
- In the game (QA plan): the pointer moved over counts in the inventory and shops on the Mac and Windows.
