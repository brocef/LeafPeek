# Implement, round 1 (Mac session, 2026-12-13)

Plan steps 1 to 3 are done. Step 4 belongs to the Windows session, and step 5 waits for the results of
`tasks/description-moved-up.yaml`. The item stays in implement until both are done.

## What was done, step by step

### Step 1 (commit `2ff03b6`)

- `leafpeek/builtin/descriptions.py`:
  - `_white_line_finder()` is one `Finder` covering both the white line's row and the first stat mark's three `CAN`
    pixels. The mark's pixels are the rarest colour, so the finder checks them before any white.
  - `_white_line_boxes(pixels)` returns each place where that finder matches, the line's ends are not white, and `_jobs`
    accepts the jobs row.
  - `_has_its_dot(x, y, dots)` says whether one of the found dots is that box's dot.
  - `locate` now returns `covered` when any such box has no dot where its dot belongs, before the old
    `not_open` / `_line_left` / `PanelPlace` path, which is otherwise unchanged.
  - The module docstring gains one sentence.
- `tests/fakes.py`: the test hand moved here from `tests/test_shop_covers.py`, as `white_pointer_hand()` and `pasted()`.
  `test_shop_covers.py` now imports them, using the name `white_hand`.
- `tests/test_descriptions.py`: new helpers `equipment()`, `covered_dot()` and `moved_up()`. The line row is 115 rows
  below the name's top, where every recorded box has it. New tests:
  - `test_an_equipment_description_whose_dot_the_hand_covers_is_covered` (criterion 1): 5 seeds × 3 hand places.
  - `test_the_same_description_in_full_view_is_read` (criterion 2).
  - `test_a_line_without_the_rest_of_a_description_is_not_taken_for_one` (criterion 3).
  - `test_nothing_is_read_from_a_box_found_without_its_dot` (criterion 4).
  - `test_a_worn_item_is_never_read_for_a_moved_up_box_beside_it` (criterion 12).
- `tests/test_learning.py`: `look()` takes `descriptions=`, and there is a new test,
  `test_no_picture_is_recorded_while_a_description_is_covered` (criterion 11; `covered` records nothing, `not_open`
  records the picture).

**Red before green, against the code before the change:**
- 17 failed, 56 passed in `tests/test_descriptions.py` and `tests/test_shop_covers.py`:
  - all 15 cases of criterion 1, and criterion 4: `(None, 'not_open') == (None, 'covered')`;
  - criterion 12: **the old code read the worn item for the moved-up box**,
    `(Description(name='Iron Ore', ...),) != None`. This is the wrong reading the reviewer suspected, now shown on a
    made picture.
- Two tests pass both before and after the change, so I broke the behaviour they pin by hand to see them fail:
  - Criterion 3 failed when I removed the jobs check (case `224-True-both`) and, separately, when I removed the
    line-ends check (case `225-True-ok`).
  - Criterion 11 failed (case `covered-False`) when I made `learning.py:50` treat `covered` like `not_open`.
  - Each time I restored the file from a copy, and `git diff` was empty afterwards.

**Cost (step 1.4, criterion 10).** I timed `_white_line_boxes` with a scratch script outside the repository, on every
frame of the owner's Mac recordings: 6,841 frames, halved when 1,440 rows or taller, made read-only as the engine does.
- Median 0.36 ms, 99th percentile 0.67 ms.
- **Worst 1.28 ms** (`auto-level-up-20261205-121803` frame 1), under the 5 ms limit.
- It found 365 boxes. All but one have their dot; the one is `sizes-lg-2026-12-03` frame 414, as the spec says.

### Step 2 (commit `9f3b3fa`)

`tests/test_descriptions.py`:
- `test_a_recorded_description_with_its_dots_hidden_is_covered` (criterion 5a): the 12 `SEEN` frames, halved, with the
  test hand pasted over every dot.
- `test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description` (criterion 5b): every second frame of the
  10 recordings in `WITH_EQUIPMENT` (the spec's 8, plus `game-restart` and `m0-interruptions-3-2026-12-02`), plus
  frame 414 of `sizes-lg-2026-12-03`.

Both are `owner_data` tests. 5b takes about 34 seconds for all 10 recordings, under the plan's 60, so the list was not
cut down.

**Red before green:** with step 1's two new lines in `locate` removed, all 12 cases of 5a failed and 5b passed (12
failed, 10 passed). With the lines back, all 22 pass.

### Step 3 (commit `51860c4`)

- `docs/design.md` section 6.5, "Item descriptions": I added the sentence from the plan.
- `docs/capabilities/reading/item-descriptions/tcw-capability.yaml`: I added the sentence to `Gaps` with `tcw
  capabilities set ... --field Gaps=...`, which also rewrapped the field across lines. The status stays `Partial`.

## Test results (run just now, after step 3)

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2566 passed, 45 skipped** in 434.85 s.
  The recordings are present on the Mac, so the `owner_data` tests ran.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **Plan step 2, 5b:** "every second frame" of `sizes-lg-2026-12-03` skips frame 414, the one frame the test must see as
  `covered`; the first run failed with `[] == ['000414.png']`. The test now adds frame 414 to that recording's frames.
- **Plan step 1, the helper `equipment`:** the plan put the line 120 rows below the name. I used 115, where every
  recorded box has it (spec, "Measured on the Mac recordings"); either is inside `LINE`.
- **Plan step 1, the test hand:** the plan named only `white_pointer_hand()` for `tests/fakes.py`. `pasted()` moved with
  it, because both test files need it.
- Nothing else found wrong.

## Records changed

- Capability `leafpeek.capabilities/reading/item-descriptions` (its gaps), as `capabilities.yaml` declares. No taxonomy
  changes.
- Documentation sync: CLAUDE.md names no entries beyond keeping `docs/design.md` up to date, which step 3 did. The README
  and `docs/recordings.md` do not change.

## Rejections answered

None: this is the first implement round. The two review rounds of the spec and plan are answered in the comment
"Review rounds" (2026-12-14T03:35:46Z).
