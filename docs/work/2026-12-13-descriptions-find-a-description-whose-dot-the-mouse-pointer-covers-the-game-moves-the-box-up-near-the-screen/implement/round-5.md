# Implement, round 5 (Mac session, 2026-12-25)

Plan step 5 again, with the owner's captures for `tasks/description-moved-up-a-little.yaml`. **Two of the four show the reported
case, and both already read `covered`**, as the spec asks. No reader code changed. The work is on branch `moved-up-captures`.

## What each capture shows

All four are Mac pictures of 1366 x 768 (`tasks/description-moved-up-a-little/description-moved-up-a-little-2` to `-5` in the data
folder). I looked at each by eye. In all of them the pointer is on the same worn item in the equipment window, Emerald Earrings (+2),
and one description shows. The first capture was discarded by the owner and was not used.

| Capture | Is the blue dot in view? | `descriptions` | Place (x, y, width, height) |
|---|---|---|---|
| 2 | yes, the hand is above the box | read in full | 0, 0, 224, 206 in the reader's area |
| 3 | yes, the hand is above the box | read in full | 0, 0, 224, 206 in the reader's area |
| 4 | no, the hand covers it | nothing, reason `covered` | 278, 557, 224, 113 in the picture |
| 5 | no, the hand covers it | nothing, reason `covered` | 275, 557, 224, 113 in the picture |

- Captures 2 and 3 read, and every number matches the picture: level 30 and the other requirements 0, all five jobs, DEX +5 (0 +5),
  Magic Def. +28 (27 +1), Critical Damage +2, Remaining Enhancements 0, ID 1032007.
- `equipment_numbers` says the same as `descriptions` in all four.
- In captures 4 and 5 the hand covers the dot and none of the name. Giving nothing there is the decision in spec Design 3.

## The test

`test_a_description_moved_up_under_the_pointer_is_covered` (criterion 6, `owner_data`) in `tests/test_descriptions.py`, for captures 4
and 5. It names the parts to be cut below, and is skipped until they exist.

I ran it on copies of the two captures in a scratch data folder, cut with the same command: 2 passed. With the check for a box
without its dot taken out of `locate`, both failed.

## What is not shown

- **The worn item's box beside a description whose dot is covered.** Criterion 6 names such a picture. None of the eight captures of the
  two tasks shows both at once. Round 4's captures 2 and 3 show two boxes, moved up by the same amount, with both dots in view.
  A generated picture tests the case (criterion 12), and `sizes-lg-2026-12-03` frame 414 is a recorded one, though of a box that the
  spec does not say was moved up.
- **Three different items.** All four captures are of the same one. The reader finds the box by parts that do not depend on the item.

## Decision left open

The item stays at implement, because criterion 6 is not met to the letter. I recommend accepting it without the two-box picture and
moving the item to review: the reported case itself is now tested on the Mac and on Windows. The alternative is a new collection task
for that one picture.

## Still to do in the data folder

Nothing was written, moved or deleted there. From the main checkout:

```bash
.venv/bin/leafpeek recording cut ~/LeafPeekData/tasks/description-moved-up-a-little/description-moved-up-a-little-4 description-moved-up-dot-covered-1 --end 1 --category inventory --notes "description moved up, hand over its dot (work item 2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers)"
.venv/bin/leafpeek recording cut ~/LeafPeekData/tasks/description-moved-up-a-little/description-moved-up-a-little-5 description-moved-up-dot-covered-2 --end 1 --category inventory --notes "description moved up, hand over its dot (work item 2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers)"
```

Then run `.venv/bin/pytest -n 0 -rs tests/test_descriptions.py -k moved_up_under_the_pointer` on this branch: 2 passed, none skipped.
After that, `tasks/description-moved-up-a-little/` can be deleted, the discarded capture with it (docs/recordings.md, "Finishing").

## What the plan or spec got wrong

- Plan step 5 names the task `description-moved-up`; round 4 replaced it.
- Plan step 5 expects one set of pictures to show both the covered dot and the worn item's box. The game shows a second box only
  when the pointer is on an item in the inventory and one of its kind is worn, so it needs a capture of its own.

## Test results

- `tests/test_descriptions.py`, `test_windows_fonts.py`, `test_equipment_numbers.py`, `test_tasks.py` and `test_capture_names.py`, 3 workers:
  **370 passed, 2 skipped** in 31.00 s. The two skipped are the new test, until its parts are cut. 4 timing tests were left out.
- `check-rules leafpeek/`: "No forbidden names found." `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- No full run: only a test and records changed.

## Records changed

- `tasks/description-moved-up-a-little.yaml` deleted: its captures are used.
- No capability, taxonomy, design or other document change: nothing that LeafPeek does has changed.
