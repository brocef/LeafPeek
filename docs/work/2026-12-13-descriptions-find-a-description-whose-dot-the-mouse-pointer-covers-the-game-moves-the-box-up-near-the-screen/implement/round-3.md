# Implement, round 3 (Mac session, 2026-12-14)

Plan steps 1 to 4 are done; step 5 still waits for the results of `tasks/description-moved-up.yaml`, so the item stays in
implement. This round answers Codex's review of round 2 (`a93cc83`), records the Windows session's check of `9604bec`, and
rebases the branch onto main, which now has the bold-letters item and the fix for detached programs.

## The Windows session's check of `9604bec`

- `report-item-20261213-184541` (Iron Truncheon, the pointer on its dot) is still the only picture that reads differently
  from the base it was compared with; it reads `covered`.
- Timing, measured the way `locate` runs (the dot search first, then `_white_line_boxes` timed): worst 2.46 ms, under the
  5 ms limit. Step 4's worst on Windows, 5.49 ms, was a new picture's first call, which paid for converting the picture;
  measured the way `locate` runs, the dot search has converted it before the timed part.

## Codex's review of round 2 (`a93cc83`)

Questions 1, 3 and 5: no defect. Two findings, both checked against the code before acting.

### P1 (must fix): hitting the cap could give a wrong item reading (accepted, fixed)

Checked: in round 2's `_white_line_boxes`, the cap (`MOST_BOXES = 8`) returned `[]` *before* the jobs row was checked. So
places that had a line, its ends and the mark but no jobs row still counted towards the cap, and when they pushed the count
over 8, the real boxes were dropped too. `locate` then went on to the dot that does show and read it. Codex's case, the
moved-up-box picture of `test_a_worn_item_is_never_read_for_a_moved_up_box_beside_it` plus seven white lines with a mark and
no jobs row, reproduced here: on `9604bec` it read "Iron Ore" (the worn item, on the right) for the hovered "Steel Shield".
`_line_left` does not catch it, since the hovered box was moved 40 rows up, out of the rows that check looks at. Round 1
(which had no cap) found both boxes and gave `covered`.

What was done (`leafpeek/builtin/descriptions.py`):
1. The jobs row is checked **before** the cap, for every place left at once: the 7 rows by `WIDTH` columns above each line
   are taken from the packed picture in one step, and each job's columns must hold `CAN` or `CANNOT` but not both, which is
   the rule `_jobs` applies. Packed values compare equal exactly when the colours do, so the result is the same as calling
   `_jobs` place by place.
2. The work is bounded: that step runs only when at most `MOST_PLACES` (64) places are left after the line and mark checks
   (on the Mac recordings, at most 2 get that far). More boxes than `MOST_BOXES` (8) after the jobs row is still a picture the
   game cannot draw.
3. In both cases the search **gives up** and `_white_line_boxes` returns `None` (not `[]`), and `locate` then gives
   `covered`: one of those places could be the box under the pointer, so nothing in the picture is read. So reaching a bound
   can no longer lead to a reading.

**Tests** (`tests/test_descriptions.py`):
- `test_lines_without_a_jobs_row_do_not_hide_a_moved_up_box`: Codex's case. It asserts that the reading is `covered`, and that
  the two real boxes are found.
- `test_a_search_that_cannot_finish_within_its_bound_reads_nothing`: 65 lines with a mark and no jobs row beside a description
  whose dot shows; the search returns `None` and the reading is `covered`.

**Red before green**, with `descriptions.py` from `9604bec` put back for the run: the first test failed (it read "Iron Ore"),
the second failed (no `MOST_PLACES`; the code it would replace returned `[]` here and read the dot), and the cost test's
`cut` case failed (`[]`, not `None`). With round 1's code (`750eb71`), Codex's case passes, as Codex said, and the cost test
fails in all four cases. The file was restored afterwards.

**The four cost pictures** (`test_the_search_for_a_box_without_its_dot_stays_quick_on_any_picture`): `alternating`,
`striped` and `sparse` still find no box and read `not_open`. `cut` (1,725 places with every part of a box) now makes the
search give up, so the picture reads `covered`. That is acceptable: it is a made picture the game cannot draw, and refusing to
read it is the safe answer. The test now asserts each picture's result and reason.

**Timing**, on this Mac, best of five on the four cost pictures: 2.4 ms (`alternating`), 0.6 ms (`striped`), 4.0 ms (`cut`)
and 6.0 ms (`sparse`). On the owner's Mac recordings, measured as round 2 did (every frame of every recording, 6,841 frames,
halved when 1,440 rows or taller, made read-only, `_dot().places` first, then `_white_line_boxes` timed), with `9604bec`'s
version timed in the same run on the same frames:

|              | median  | 99th percentile | worst   |
|--------------|---------|-----------------|---------|
| this round   | 0.23 ms | 0.49 ms         | 2.55 ms |
| `9604bec`    | 0.21 ms | 0.46 ms         | 0.74 ms |

The worst, as in round 2, is the first frame the script read (`auto-level-up-20261205-121803` frame 1), so it includes
one-time setup. Both versions found the same 365 boxes, no frame's result differs, and no frame made the search give up.

### P2: the timing assertion took a single sample (accepted, fixed)

Checked: the test timed one call and asserted under 50 ms, which a slow or busy machine can fail by chance. It now times five
calls and asserts that the quickest is under 50 ms. The bound stays generous (the slowest case here is about 6 ms) and still
fails on round 1's code: with `750eb71`'s `descriptions.py`, the quickest of five took 948 ms (`alternating`), 107 ms
(`striped`) and 204 ms (`sparse`), and `cut` returned 1,725 boxes.

## The rebase onto main

`git rebase origin/main` (main at `96e2092`). Main had changed `descriptions.py` (the bold letters item: `_box_touches_edge`,
`_box_end`, `name_line`, `NAME_FORM`), `docs/design.md` and the item-descriptions capability. Conflicts, and how each was
resolved, keeping both sides' behaviour:

1. `tests/test_descriptions.py` (in the commit with the tests on the owner's recordings): main added the `name_line` tests
   (`shop_frame`, `line_of`, the pushed-box tests) where this branch added criterion 5a and 5b's tests. Both kept, main's
   first. No test name is defined twice.
2. `docs/design.md` section 8.4, "Item descriptions" (twice: the documents commit and this round's): main added the Windows
   sentence on bold letters and a longer sentence on `place` and the Debugger. Main's text was kept whole, and this branch's
   sentences on the covered dot (and, from this round, the bound) were added after "a missing line would look like a missing
   stat.", as before.
3. The item-descriptions capability's `Gaps`: main rewrote the Windows part. Main's text was kept, with this branch's sentence
   on a covered dot added at the end. The value is now quoted, since that sentence holds a colon followed by a space.
4. `leafpeek/builtin/descriptions.py`, the imports only: main imports `corner, interface` from `leafpeek.engine.analysis`;
   this branch imports `_packed` beside `Finder`. Both kept. Everything else (`_box_touches_edge`, `_box_end`, `name_line`,
   `NAME_FORM`) merged without a conflict, since this branch does not touch them.

Sections 6.5 and 9 of `design.md` merged without a conflict.

Checked after the rebase:
- `locate` still runs the covered search before the old `not_open` path (`descriptions.py`, `DescriptionPanel.locate`).
- `name_line` still works: its tests pass. When `locate` gives `covered`, `analyse` gives no descriptions area, so `name_line`
  says "no description", which is right.
- `tests/test_bold_edge.py`, `tests/test_windows_bold.py`, `tests/test_descriptions.py` and `tests/test_windows_fonts.py`:
  154 passed.

## What the spec or plan got wrong

- Round 2's search (recorded in round 2, not in the spec) put the cap before the jobs row; the spec's rule, that a box is
  found by all three parts, was right, and the cap should have counted only places that have all three. The spec says
  nothing on a search that gives up; `design.md` 8.4 now does.

## Test results

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests` (after the rebase): **2893 passed, 46 skipped** in 440.51 s, with the recordings present, so the `owner_data` tests ran.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Records changed

- `docs/design.md` 8.4: the search's bounds, and that giving up reads as `covered`.
- The capability does not change (a made picture that reads as covered is not something the owner sees).
