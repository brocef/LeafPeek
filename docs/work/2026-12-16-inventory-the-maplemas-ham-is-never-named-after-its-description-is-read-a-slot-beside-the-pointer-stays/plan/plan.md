# Plan: the Maplemas Ham is named after its description is read

Work item: `leafpeek.work/2026-12-16-inventory-the-maplemas-ham-is-never-named-after-its-description-is-read-a-slot-beside-the-pointer-stays`.
Written 2026-12-16 at the plan stage, from `spec/spec.md` (Goals 1 and 2, acceptance criteria 1 to 8). The open points are
settled below, each with its reason.

## Overview

Four steps. The tests pass after each one.

1. Commit the two crops the tests need, with a record of where they came from.
2. Write the tests for the new rule. The ham's test is marked to fail until step 3.
3. Add the second cover rule to the inventory's learning step, and remove the mark from step 2's test.
4. Documentation block, the checks, and the sweep over the owner's recordings.

The code change (step 3) is small and sits in one function's call site and one new function. It comes after the tests
that pin both what it must accept and what it must still refuse.

## Files this item touches

- `leafpeek/engine/learning.py` (changed)
- `tests/test_learning.py` (changed)
- `tests/fixtures/maplemas-ham/inventory-use.png`, `tests/fixtures/maplemas-ham/described.png`,
  `tests/fixtures/maplemas-ham/crops.json` (new)
- `docs/items.md`, `docs/design.md` (changed)
- `docs/capabilities/` record for `leafpeek.capabilities/reading/learned-items` (changed, through `tcw capabilities set`)
- `docs/release-notes/upcoming/2026-12-16-inventory-the-maplemas-ham-is-never-named-after-its-description-is-read-a-slot-beside-the-pointer-stays.md` (new)

None of these is touched by the item now in review (`leafpeek/builtin/status_bar.py`, `leafpeek/engine/state.py`,
`leafpeek/helpers/exp.py`), so the two can be built and merged in either order.

Two items at request may later change `learning.py` too: the Blackbull's Deed item (`2026-12-14-learned-item-pictures-…`) and
naming items by their picture (`2026-12-06-name-every-inventory-item-by-its-picture-…`). Neither is being built now, so no
blocker is recorded. Whichever is built later merges over this change.

## Decisions settled in this plan

**P1. The new rule is a separate function, used only on the inventory's path.**
A new function `_spilled(pixels, x, y, colour, near)` in `leafpeek/engine/learning.py` decides the spec's second rule.
`_inventory` calls it only when `_framed` has refused. `_framed` and the shop's path (`learning.py:99`) stay exactly as they
are.
- Why: the spec keeps the shop out of scope and keeps today's rule first and unchanged. A separate function makes both
  visible in the diff and in a reader's eye.

**P2. The four sides are worked out by one shared helper.**
The list of four sides (`learning.py:150`) and the per-side "frame colour, black or shadow" test (`learning.py:153`) move
into a helper, `_sides(pixels, x, y, colour, left)`, returning the per-side true/false arrays (or None when the slot is too
near the picture's edge). `_framed` and `_spilled` both use it. `_framed`'s answers do not change.
- Why: the two rules must judge the frame by the very same pixels. Copying the slicing would let them drift apart.

**P3. "Touches the slot or its frame" uses the hand mask cut one pixel wider.**
`_inventory` already finds the hand once per picture (`hand()`, `learning.py:112-116`), as a mask over the window from the
inventory area's corner. A second small helper inside `_inventory`, `near(slot)`, returns that mask cut at
`[y - 1:y + 33, x - 1:x + 33]` in the window's coordinates, clipped at 0 where the slot sits at the window's left or top
edge (the first column's slots have place x = 0). It shares `hand()`'s lazy computation, so the hand is still searched at
most once per picture.
- Why: the spec's condition 4 names the slot and its one-pixel frame. Where the frame lies outside the window's mask, the
  hand-colour count (condition 5), which reads the whole picture, still covers it.

**P4. The limits are named constants.**
`HALF = 0.5` in `learning.py`: the smallest share of each side that must be frame colour, black or shadow. The hand-colour
limit reuses `slots.HIDES` (20), as the spec says, rather than a new number.
- Why: the spec measured both against the recordings (sweep: other covers at most 0.34, the ham 0.78; the ham has 12 hand
  colours). A comment beside `HALF` gives those numbers.

**P5. The crops live in their own folder, with a `crops.json`.**
`tests/fixtures/maplemas-ham/`, following `tests/fixtures/scroll-price/crops.json`: each file's source report, where it
was cut, its size, and what it shows and does not show.
- Why: other test folders record where their crops come from this way, and the next reader of the test needs it.

**P6. The description's picture is committed with everything but the ham's own pixels painted over.**
The 64 × 64 double-size picture in report 1 (at (807, 550) in the frame) lies on the description's see-through background,
and a player's name behind it shows faintly through the top rows. So the committed `described.png` keeps only the pixels
`learning._solid` marks as the ham's own (taken from the inventory slot's picture, doubled to 2 × 2 blocks). Every other
pixel is set to `FRAME`, (247, 246, 245). Checked at the plan stage: the masked picture shows no letters, and `_shows` still
matches it against the slot's picture.
- Why: design section 14.5 forbids a committed crop that shows a player's name, and `_shows` compares only those pixels
  (`learning.py:177-180`), so nothing the test needs is lost.

**P7. The ham's test builds its readings by hand, on a made frame.**
The test pastes the window crop into a black frame (400 × 500) at (10, 10) and reads it with the inventory reader
(`analyse` with `inventory.EXTENSION`), which finds the window there (checked at the plan stage: area at (10, 10), 174 ×
276). The description reading is built by hand, as `look()` does: `Description("Maplemas Ham", place=(0, 0, 113, 14))`
under a `ReadArea(296, 241, 200, 150, "")`, with `described.png` pasted at (300, 300), which is that corner plus the
`LARGE` offset (4, 59) where the ham's picture sits below the description's three lines.
- Why: the descriptions reader cannot read a made description, and reading the real one would need the whole frame, which
  cannot be committed. The inventory half uses the real reader, so the slot's place and count are the reader's own.

## Steps

### Step 1. The crops

Create `tests/fixtures/maplemas-ham/` with:

- `inventory-use.png`: report `report-item-20261216-145457`'s frame, rows 266 to 541 and columns 707 to 880 (the
  inventory area `readings.json` gives: x 707, y 266, 174 × 276). It shows the Use tab, its 30 slots and the meso total;
  no player's name.
- `described.png`: report `report-item-20261216-145447`'s frame, rows 550 to 613, columns 807 to 870, masked as P6 says.
- `crops.json`: for each file, `file`, `report`, `x`, `y`, `width`, `height`, `frame_width` 1366, `frame_height` 768, and
  `shows`. Its `about` says: Mac, Use tab, 1366 × 768, interface at its normal size; the ham's slot is at (72, 180) in the
  window, count 16, id 2020036, fingerprint `ec346359885c5d84`; the description picture is the one `Learner._descriptions`
  takes at the `LARGE` offset (4, 59); and why the mask (P6).

Cut them with a short script in the scratchpad, not committed. Read the frames from the data folder; change nothing there.
Never use the game's JPEG screenshots (design section 10). Look at both pictures by eye before committing: no letters of
any name.

Done when: the three files exist, both pictures show no name, and `.venv/bin/pytest` passes (nothing uses them yet).

### Step 2. The tests

In `tests/test_learning.py`, add a fixture loader (`HAM = Path(__file__).parent / "fixtures/maplemas-ham"`) and these tests.
Each is named for what it proves.

1. `test_an_item_whose_own_colours_reach_over_its_frame_is_learned_from_its_description` (criterion 1). A new `Learner`
   with an empty `SeenItems(tmp_path)`. Twice: the made frame with `described.png`, the description reading as P7. Then
   `OFTEN` times: the made frame without it, `descriptions` `Reading.none("not_open")`. The slot whose place starts at
   (72, 180) reads `name` "Maplemas Ham", `count` 16, `id` 2020036. Mark it
   `@pytest.mark.xfail(strict=True, reason="the second cover rule comes in step 3")` so the suite passes now and fails
   loudly if it starts passing early.
2. `test_a_hand_over_an_item_that_reaches_over_its_frame_is_still_a_cover` (criterion 2). As test 1, but in the frames
   without a description, the hand form `closed` (`leafpeek/builtin/templates/pointer-hand/closed.png`, through
   `test_pointer_hand.form` and `fakes.pasted`, as `test_a_learned_item_under_the_hand_is_never_counted_short` does) is
   pasted with its top left at (180, 78) in the window, which is where `pointer.finds` places it in report 1. The slot stays
   unnamed and `learner.seen.pictures()` holds no picture with the ham's fingerprint.
3. `test_an_item_reaching_over_a_frame_more_than_half_covered_is_not_recorded` (criterion 3). On `screen(in_inventory=art(3))`:
   two coloured pixels on the left frame (`pixels[60:62, 9] = (0, 221, 136)`, the ham's garnish), so the frame is not black
   or shadow only, and the bottom frame `pixels[82, 10:30]` (20 of 32) set to (9, 9, 9), not black, as another window
   would. `look(..., inventory=True)`; no picture is recorded.
4. `test_an_item_reaching_over_its_frame_with_many_hand_colours_is_not_recorded` (criterion 4). The same garnish pixels on
   the left frame, and 20 pixels of `slots.HAND[0]` inside the slot, `pixels[56:60, 12:17]` (4 × 5, left of the made
   item's art and too small for any hand form). Before looking, assert `pointer.hand_over` finds no hand in the window area, so the refusal comes
   from the colour count. No picture is recorded.
5. A companion to test 4 at 19 pixels of `slots.HAND[0]` (the same block less its last pixel), which is recorded, so the
   limit is pinned at exactly `slots.HIDES`. This one is also `xfail(strict=True)` until step 3.

Note on test 2: with the closed hand pasted, the ham's slot and frame hold 216 of the hand's colours (12 without it;
checked at the plan stage), so the colour limit alone would refuse it too. Test 6 in step 3 checks the hand-mask condition
on its own.

Leave `test_a_pointer_over_the_frame_is_still_a_cover`, `test_a_covered_item_is_not_recorded` and every other test as
they are (criteria 5 and 6).

Done when: `.venv/bin/pytest tests/test_learning.py` passes, with tests 1 and 5 reported as expected failures and tests 2,
3 and 4 passing (today's rule already refuses all three).

### Step 3. The second cover rule

In `leafpeek/engine/learning.py`:

- Add `HALF = 0.5` with a comment giving the sweep's numbers (P4).
- Add `_sides` (P2) and rewrite `_framed` to use it, with the same answers.
- Add `_spilled(pixels, x, y, colour, near)`. It answers yes only when all of these hold (spec Design, conditions 2 to 5):
  - `_sides` gives sides (the slot is not at the picture's edge);
  - at least one frame pixel is none of the frame's colour, black or shadow;
  - on each of the four sides, the share of frame colour, black or shadow is at least `HALF`;
  - `near` is None or has no true pixel;
  - `slots.hand_pixels(pixels[y - 1:y + 33, x - 1:x + 33]) < slots.HIDES`.
  Its docstring names the Maplemas Ham, the limits and the cost of a wrong yes (an unnamed picture, never a wrong name;
  spec Design).
- In `_inventory`, add `near(slot)` (P3) beside `hand(slot)`, and change the condition at `learning.py:131` to
  `free and value.tab and (_framed(pixels, x, y, FRAME) or _spilled(pixels, x, y, FRAME, near(slot))) and self._often(fingerprint, None)`.
  Condition 1 of the spec (no description open) is `free`, already there.
- Update `_framed`'s docstring: it no longer carries the coloured case; point to `_spilled`.

In `tests/test_learning.py`, remove the two `xfail` marks, and add:

6. `test_the_hand_found_on_a_slot_s_frame_alone_stops_the_second_rule`. On the ham's window crop (no hand pasted), with the
   slot at (72, 180): `_spilled(window, 72, 180, FRAME, None)` is true; with a 34 × 34 `near` mask that is true at one
   pixel of its frame only (row 0, column 10) it is false.

Done when: `.venv/bin/pytest` passes in full, with tests 1 to 6 passing outright, and the owner-data test
`test_no_item_of_a_recording_is_learned_wrongly` still passes (it runs on this Mac, where the recording exists).

### Step 4. Documentation, checks and the sweep

The documentation block (below), then:

- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` passes.
- The sweep for criterion 6 and the owner's run for criterion 1 (Verification, below), with their results written into
  the implement record.

Done when: all of the above pass and the implement record holds the two runs' results.

## Documentation Sync

Evaluated against every entry the stage lists.

- **`docs/items.md` [Item-Pictures]: fires.** Line 13: after "their black outline and their shadow there are not taken for a
  cover", add that an item's own colours over its frame are not taken for one either, as long as each side is still at
  least half frame, black or shadow, the pointer's hand is not found there, and fewer than 20 of the hand's colours are on
  the slot (the Maplemas Ham).
- **`docs/design.md` [Design-Decision]: fires.** The "Learning" bullet (section 6.5, at "**Learning**
  (`leafpeek/engine/learning.py`…"): add one sentence that a picture is learned only while nothing covers it, judged by its
  slot's frame, and that an item's outline, shadow, or own colours reaching over that frame are not a cover (docs/items.md).
  No review history line: the decision came from the spec stage, not a review.
- **Capability `leafpeek.capabilities/reading/learned-items`: changed** (the item's `capabilities.yaml`). Through
  `tcw capabilities set` (the `capabilities-create` skill), the body's "This includes items whose picture reaches over their
  slot's frame or has see-through edges, such as Cranberry Sauce" becomes "…reaches over their slot's frame, in outline,
  shadow or in their own colours, or has see-through edges, such as Cranberry Sauce and the Maplemas Ham". Status and gaps
  stay as they are.
- **`docs/release-notes/upcoming/<item folder name>.md` [User-Visible]: fires.** Under `## Fixed`: "Items whose picture
  spills over the edge of their inventory square, such as the Maplemas Ham, are now recognised in the inventory once you
  have looked at their description."
- `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API]: no. What a player sees in the README does not change, and
  no command or exported name changes.
- `examples/`, `examples/web_page.py`, `docs/plugins.md`, `docs/displays.md`: no. The plugin and display interfaces do not
  change.
- `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules]: no. How people and agents work does not change.
- `docs/recordings.md` [Recordings]: no. The reports stay in the `inventory` category as they are; crops follow the existing
  rule.
- `docs/game-data.md` [Game-Tables]: no. The tables do not change.
- `docs/compatibility.md` [Compatibility]: no. What LeafPeek works with does not change; learning already runs the same on
  Windows (spec, "Windows").

No taxonomy term changes.

## Verification

What the tests cannot check, done by the implementer on this Mac:

1. **The owner's run (criterion 1, second half).** In a scratchpad script, copy `~/LeafPeekData/items` to a temporary
   folder and run a `Learner` on that copy over the three reports in order (`-145447`, `-145457`, `-145524`), each frame read
   with `analyse` and the inventory, shop and descriptions extensions; the first report given twice (`TWICE`: a description
   read once is not trusted, so with report 1 given once nothing can be named; corrected at the implement stage) and the
   second and third `OFTEN` times, as a still screen would be. Report 3's slot at (72, 112) must read "Maplemas Ham", 16, 2020036. Nothing in the data folder is
   written.
2. **The sweep (criterion 6).** In a scratchpad script, over the 14 recordings the spec names (`auto-session-20261204-105026`
   at every third frame, the ten `capture-20261208-*` pictures, the three reports): for every inventory slot that is not
   empty, has no name from the reader, has no cooldown band, and is seen with `free` true, compare `_framed` with
   `_framed or _spilled`. The set of fingerprints the new rule newly accepts must be exactly `{ec346359885c5d84}`. If any
   other appears, look at it by eye and stop: report it to the orchestrator rather than loosening or tightening a limit.
3. **Fault 3 (criterion 7).** Read report 3's frame with the inventory reader before and after the change: the slot at
   (144, 214) is `empty: true` both times. (The reader is not touched, so this is a check, not a fix.)
4. **Windows.** Not verifiable here: no Windows picture of the ham exists. The code path is the same on Windows (spec,
   "Windows"); the QA plan already lists it as not tested.
5. **The game itself.** The QA plan's scenarios are for the owner at the end (QA batched at the end), not for the
   implementer.

## Self-review against the spec

- Goal 1 and criterion 1: step 2 test 1 and step 3; Verification 1.
- Goal 2 and criterion 2: step 2 test 2, and step 3 test 6. Criterion 3: test 3. Criterion 4: tests 4 and 5. Criterion 5: the existing test,
  left unchanged. Criterion 6: the full suite in step 3, and Verification 2. Criterion 7: Verification 3. Criterion 8:
  the documentation block.
- The shop's path, the reader, faults 2 and 3, and the Blackbull's Deed name are left alone, as the spec's non-goals say.
- `_spilled`, `_sides`, `near` and `HALF` are named the same everywhere above.
