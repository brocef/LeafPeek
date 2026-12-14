# Plan: Descriptions: find a description whose dot the mouse pointer covers (the game moves the box up near the screen's bottom edge)

Revised on 2026-12-13 after two reviews (comment "Review rounds"): the search order (mark first), the function names, the
check for a box without its dot beside a found dot, the learning test, and the fourth capture.

The spec's change is one new path in `DescriptionPanel.locate`, taken only when no dot is found. The order:
1. the generated-picture tests and the code (Mac, no owner data needed to pass);
2. the tests on the owner's Mac recordings (the dot hidden in real descriptions, and no false `covered`);
3. the documents;
4. the Windows check (Windows session);
5. the Mac picture of the reported case, once the collection task has results.

The tests pass after every step. Steps 1 to 3 do not wait on anything. Step 4 needs the Windows session and step 5 the
owner's captures; neither blocks the others, and the item does not leave implement until both are done (or the owner
decides otherwise).

Who does what:
- "Mac" steps run on the Mac, which has the owner's recordings.
- The "Windows" step is run by the Windows session, which has `report-item-20261213-184541`.
- Whole frames stay in the data folder. Only the Windows crop of step 4 enters the repository, cut below the name and
  blurred where anything not drawn by the game's interface shows through (design section 14.5).

## Collection task (added in this plan's commit)

| Task | Kind | Computer | What it decides |
|---|---|---|---|
| `tasks/description-moved-up.yaml` | capture x4, 5 s delay | Mac | criterion 6: real Mac pictures of an equipment description moved up with the hand over its dot, one with the worn item's comparison box beside it (spec Design 1) |

The Mac session watches `tasks/events.jsonl` in the data folder (docs/recordings.md, "Watching for results") and uses each
result as docs/recordings.md says ("Using the results").

No blockers: the item does not need the Windows bold letters
(`leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures`), since
nothing is read from a box found without its dot (spec Design 3).

## Step 1: find an equipment description without its dot, and say `covered` (Mac)

Write the tests first, run them against today's code, and check that the ones named "fails today" fail.

1. **`tests/test_descriptions.py`**, new helpers beside `picture()`:
   - `equipment(pixels, x, y, width=d.WIDTH, mark=True, jobs="ok")`: adds to a picture the parts of an equipment
     description below a name whose box's left edge is `x` and name's top is `y`. The line: row `y + 115` (where every recorded box has it), columns `x` to
     `x + width - 1`, set to `d.WHITE`, with the pixels at `x - 1` and `x + width` on that row set to (0, 0, 0) so the
     scenery cannot lengthen it. The jobs row: rows `y + 99` to `y + 105` (the line's row minus 16 to minus 10), in each
     job's columns of `d.JOBS` (relative to `x`), a 2 × 2 block of `d.CAN` for the first two jobs and of `d.CANNOT` for the
     others; with `jobs="both"`, the first job's columns get one block of each; with `jobs=None`, no jobs row is drawn. The mark: with `mark=True`, row `y + 130`
     (line + `d.STATS` + 4), columns `x + 4` to `x + 6`, set to `d.CAN`. Returns the picture.
   - `hand()`: the test pointer hand with its inside filled white, moved from `tests/test_shop_covers.py`'s `white_hand()`
     into `tests/fakes.py` as `white_pointer_hand()` so both test files use one copy (and `test_shop_covers.py` imports
     it). Its colours and where it is solid, as `white_hand()` returns today.
   - `covered_dot(pixels, x, y, top, left)`: pastes the hand with its top left at (`y + top`, `x + left`) and returns the
     picture.
2. **New tests** in `tests/test_descriptions.py`:
   - `test_an_equipment_description_whose_dot_the_hand_covers_is_covered` (criterion 1; fails today: `not_open`): for
     seeds 0 to 4, `picture(("Iron Ore", d.WHITE), seed=seed)` plus `equipment` at the description's place (300, 200),
     and the hand at three places chosen while writing the test, each with the hand's solid pixels over the dot's diamond
     (for example top-left offsets (-6, -2), (-2, 0) and (-10, -4), relative to the box's corner; whichever three the hand's
     shape allows). For each, first `assert d._dot().places(pixels) == []`, then `read(pixels).value is None` and
     `.reason == "covered"`.
   - `test_the_same_description_in_full_view_is_read` (criterion 2; passes today and after): the same pictures without
     the hand; the first description's name is "Iron Ore" and the reason is not `covered`.
   - `test_a_line_without_the_rest_of_a_description_is_not_taken_for_one` (criterion 3; passes today, guards the new
     path): no dot drawn (a plain scenery picture, `picture()` with no names); for each of: a 224-pixel line alone
     (`equipment(..., mark=False, jobs=None)`); a 225-pixel line
     with jobs row and mark; a 224-pixel line with the jobs row and no mark; a 224-pixel line with the mark and
     `jobs="both"`: the reason is `not_open`.
   - `test_nothing_is_read_from_a_box_found_without_its_dot` (criterion 4; fails today: `not_open`): the picture of the
     first test without the hand, with only the dot's 5 × 5 place (rows `y + 2` to `y + 6`, columns `x + 3` to `x + 7`)
     set to (40, 40, 40); `read(...).value is None` and `.reason == "covered"`.
   - `test_a_worn_item_is_never_read_for_a_moved_up_box_beside_it` (criterion 12; fails today: the right box's name is
     read): two descriptions with `equipment` parts, the left at (300, 160) with its dot hidden by the hand, the right at
     (538, 200) with its dot showing (the left box 40 rows higher, so its line is 75 rows below the right box's dot,
     outside `_line_left`'s 88 to 189); the reason is `covered` and there is no value.
2b. **`tests/test_learning.py`**: give `look` a `descriptions=None` argument that, when given, is used as the
   `descriptions` reading in place of the one it builds. New test `test_no_picture_is_recorded_while_a_description_is_covered`
   (criterion 11; passes today, pins the rule at `learning.py:50`): with `screen(in_inventory=art(3))` and
   `inventory=True`, `descriptions=Reading.none("covered")` records no picture (`not list(learner.seen.pictures())`),
   and the same with `descriptions=Reading.none("not_open")` on a new `Learner` records one.
3. **`leafpeek/builtin/descriptions.py`**:
   - `_white_line_finder()`: a cached `Finder`, like `_dot()` (`:67-70`), of a picture `STATS + 5` rows by `WIDTH`
     columns in which only these pixels count (`only`): row 0, all `WIDTH` columns, `WHITE`; row `STATS + 4`, columns 4
     to 6, `CAN`. The `Finder` puts its rarest colours first, so the 3 `CAN` pixels are compared before any white. Do not
     search for the white row on its own first: a white area gives thousands of places, and that search took up to a
     second on the owner's recordings (spec Design 2). Not `_line`: that name is the stat-line reader (`:148`).
   - `_white_line_boxes(pixels) -> list[tuple[int, int]]`: the left edge and line row `(x, y)` of every place the finder
     gives where the pixel at `x - 1` (if `x > 0`) and the one at `x + WIDTH` (if inside the picture) are not `WHITE`,
     `y >= 16`, and `_jobs(pixels[y - 16:y - 9, x:x + WIDTH]) is not None`. Its docstring says what it finds, why only
     these parts (spec Problem, "What the box offers besides the dot"), and that nothing is read from such a box (spec
     Design 3).
   - `_has_its_dot(x, y, dots) -> bool`: some dot `(dx, dy)` in `dots` has `dx - DOT_AT[0] == x` and
     `y - (dy - DOT_AT[1])` in `LINE`.
   - `locate` becomes, in this order: `found = _dot().places(pixels)`; if any box of `_white_line_boxes(pixels)` fails
     `_has_its_dot(..., found)`, return `Reading.none("covered")`; if `found` is empty, return
     `Reading.none("not_open")`; otherwise the two lines it has today (`:215-216`). Nothing else in the file changes.
   - The module docstring gains one sentence: an equipment description whose dot is covered is found by its white line,
     its jobs row and its first stat's mark, and then the whole reading is covered; nothing is read from it.
4. **Measure the cost** (criterion 10) with a scratch script outside the repository: `_white_line_boxes` on every frame of
   the owner's Mac recordings, at the size `analyse` reads it (frames 1440 rows or taller halved, as the other recorded
   tests do), with the picture made read-only as the engine does (`find.py`'s `_packed` keeps the packed copy only then).
   Write the median, the 99th percentile and the worst frame with its time in the implement round's notes (the planning
   prototype gave 0.34, 0.67 and 1.25 ms, `sizes-lg-2026-12-03` frame 369). If the worst is over 5 ms, stop and say so in
   the round's notes before going on.
5. Run `.venv/bin/pytest tests/test_descriptions.py tests/test_shop_covers.py`, then the whole suite.

Done when: the three "fails today" tests failed before the change and pass after, and the whole suite passes.

## Step 2: the owner's Mac recordings (Mac)

1. **`tests/test_descriptions.py`**, two `owner_data` tests, each skipped when its recordings are missing (as the tests
   there are today):
   - `test_a_recorded_description_with_its_dots_hidden_is_covered` (criterion 5a; fails today): for each frame of `SEEN`,
     the frame halved as `test_the_worn_item_is_never_taken_for_the_one_under_the_mouse` does (`[::2, ::2]`), then the
     test hand (`white_pointer_hand()`) pasted over every place `d._dot().places` gives, with its top-left at the dot's
     place minus (2, 2); assert `d._dot().places(...) == []`, then the reason is `covered`.
   - `test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description` (criterion 5b; passes today and must
     after): every second frame of the 8 recordings the spec names ("Measured on the Mac recordings"), and of `game-restart` and
     `m0-interruptions-3-2026-12-02`, each recording
     skipped if missing; no frame's reading has the reason `covered` except `sizes-lg-2026-12-03` frame 414, and each frame
     where `d._dot().places` finds nothing at the scale `analyse` reads it has the reason `not_open`. Halve 2560 × 1440 frames as the other tests do, or call `analyse` on the frame as it is,
     whichever the other recorded tests in this file do for that recording size.
2. Run both with the recordings present (they are on the Mac) and note in the round's notes how long 5b takes. If it takes
   over 60 seconds, keep every second frame of only the four recordings with the most passing places
   (`auto-session-20261204-105026`, `gameplay-2026-12-03`, `gains-bright`, `gains-bright-2`) and say so in the notes.

Done when: 5a failed before step 1's change (check by running it with step 1's change to `locate` undone) and both pass
now.

## Step 3: documents (Mac)

1. **`docs/design.md`**, section 6.5, the "Item descriptions" bullet (line 745): add, after "Equipment is read completely
   or not at all ...": "An equipment description whose dot the pointer covers (the game moves the
   box up near the screen's bottom edge, under the pointer) is found by its white line, its jobs row and its first stat's
   mark (searched mark first, since a white area holds thousands of white rows), and the whole reading is `covered`, even
   when another description's dot shows; nothing is read from it. A description of another item whose dot is covered is
   `not_open`."
2. **`docs/capabilities/reading/item-descriptions/tcw-capability.yaml`**: add to `Gaps`: "A description whose dot the
   mouse pointer covers is not read; for equipment the reason is covered, for other items not_open (the box has nothing
   else of its own colour to find it by)." Change the record with `tcw capabilities` as the capabilities skill says, not
   by hand, if the command can set the gaps; otherwise edit the file and run `tcw validate`.
3. Run `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/`.

Done when: both pass and the two texts are in place (criterion 8).

## Step 4: Windows (Windows session)

1. On the Windows PC, in a copy of this branch: run `analyse` with the `windows` font set on the frame of
   `report-item-20261213-184541` (as `tests/test_windows_fonts.py`'s `reading` sets the font set) and check that
   `descriptions` is `covered` (criterion 7, first half; the reviewer's prototype of the same checks gave `covered` there
   already). If it is `not_open`, find which of the three checks fails
   (line, jobs row, mark) and stop: report the colours found there in the item, and the spec is revised (spec Design 5).
2. Cut a crop from that frame: the box's columns `x - 2` to `x + WIDTH + 1`, and rows from the line's row minus 20 to the
   line's row plus 20, where `x` and the line's row are what `_white_line_boxes` found. Blur anything seen through the box that
   the game's interface did not draw (scenery is fine; another player's name or chat is not). Save it as
   `tests/fixtures/windows/description-covered-dot-line.png`.
3. **`tests/test_windows_fonts.py`**: `test_a_description_whose_dot_is_covered_is_found_by_its_line` (criterion 7, second
   half): `DescriptionPanel().locate(crop(...))` with the `windows` font set is a `Reading` with the reason `covered`. It
   runs on any computer. It fails before step 1's change.
4. Note in the item the report's place and what was checked.

Done when: the test passes on both computers.

## Step 5: the Mac picture of the reported case (Mac, after the task's results)

1. When `tasks/events.jsonl` shows the `description-moved-up` task's results, look at each: keep those where an equipment
   description is moved up and the hand covers its dot, and the one with the worn item's comparison box beside it. Cut each kept one into `recordings/` with
   `leafpeek recording cut ... --category inventory --notes "description moved up, hand over its dot (work item
   2026-12-13-descriptions-find-a-description-whose-dot...)"`, as docs/recordings.md says.
2. **`tests/test_descriptions.py`**: `test_a_description_moved_up_under_the_pointer_is_covered` (criterion 6, `owner_data`,
   skipped without the recordings): for each kept recording, `read(frame).value is None` and `.reason == "covered"`.
   For the comparison-box picture, also note in the round how far apart the two boxes' line rows are: if they differ
   by more than `OWNER` (24), that is the case spec Design 1 guards against, now seen in the game.
3. If a kept picture says `not_open`, find which check fails and stop: the spec is revised.
4. Delete `tasks/description-moved-up.yaml` in that commit, and the task's folder in the data folder after the checks of
   "After each recording", saying what was deleted.

Done when: the test passes with the kept recordings.

## Documentation Sync

The project names no documentation entries (`tcw work docs`); CLAUDE.md asks that `docs/design.md` stay up to date and that
the capabilities ledger change with the work. Both are step 3. The README and docs/recordings.md do not change: no command,
setting or recording rule changes.

## Verification (what the tests cannot check)

- The reported case on the game itself, on both computers: the QA plan's scenarios 1 to 4 (posted on the item, the
  second QA plan comment), checked by the owner when QA runs.
- The cost of the new search (step 1.4, criterion 10): a measurement, not a test, since timings differ between computers.
  On Windows the reviewer's measurement (median 1.2 ms, worst 8.8 ms) stands; the Windows session may repeat it in step 4.

## Criteria to steps

| Criterion | Step |
|---|---|
| 1, 2, 3, 4, 10, 11, 12 | 1 |
| 5a, 5b | 2 |
| 6 | 5 |
| 7 | 4 |
| 8 | 3 |
| 9 | every step |
