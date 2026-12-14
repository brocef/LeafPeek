# Implement, round 4 (Mac session, 2026-12-14)

Plan step 5: the owner's four captures for `tasks/description-moved-up.yaml` are in. **None of them shows the case the task
asked for**, so criterion 6 is still not met, no capture was kept, and no test was added for it. A new collection task
asks again with corrected instructions. The item stays in implement (the plan: it does not leave implement until step 5 is
done, or the owner decides otherwise).

## What each capture shows

All four are 2560 x 1440 Mac pictures (`tasks/description-moved-up/description-moved-up-1` to `-4` in the data folder),
read at half size as `analyse` reads them. I looked at each one by eye, in crops kept outside the repository. In every
one the game did move the description up because the item was near the bottom of the screen, but by more than the hand's
height. So the hand rests on the box's left side **below** the blue dot, and the dot shows in full.

| Capture | Item under the pointer | Where the hand is, below the dot's top (interface rows) | Worn item's box beside it |
|---|---|---|---|
| 1 | Squishy Shoes (+5) | about 130: over the first stat lines | no |
| 2 | Battle Shield | about 87: over the jobs row ("Beginner") | yes, Stolen Fence |
| 3 | Steel Missel | about 45: over the item's picture | yes, Silver Sylvia |
| 4 | Emerald Earrings (+2) | about 5 to 10: just below the dot, at the box's left edge | no |

Capture 4 came closest: the window needed to be only a few pixels higher for the fingertip to cover the dot.

## What the reader gives on them

Run with this branch's code (main at `ece23ec`, which has steps 1 to 4):

| Capture | Dots found | Boxes found by `_white_line_boxes` | `descriptions` |
|---|---|---|---|
| 1 | (548, 460) | (545, 573) | read: "Squishy Shoes" (+5), id 1072128, `equipment` None |
| 2 | (760, 508), (998, 508) | (757, 621), (995, 621) | read: "Battle Shield" and "Stolen Fence", both with their equipment |
| 3 | (651, 492), (889, 492) | (648, 605), (886, 605) | read: "Steel Missel" and "Silver Sylvia", both with their equipment |
| 4 | (224, 508) | (221, 621) | read: "Emerald Earrings" (+2), with its equipment |

- Every box has its dot 3 columns right of the line's left end and 113 rows above the line, as the spec measured, so none
  reads `covered` and none should. These are correct readings.
- In capture 1 `equipment` is None because the hand covers marks of the stat lines below the first. That is the existing
  rule ("Equipment is read completely or not at all"), not part of this item.
- **The two boxes in captures 2 and 3 were moved up by the same amount**: their line rows are equal (621 and 621; 605 and
  605), and so are their dot rows. Spec Design 1 left open whether the game moves the hovered box and the worn item's box
  apart; in both pictures here it does not (a difference of 0 rows, against `OWNER`'s 24). The check that guards against
  it stays, since two pictures do not prove it never happens.

## Where the captures disagree with the spec

- The spec's "The reported case" says, following the request, that when the game moves the box up "the box's top-left
  corner then lies under the pointer". The captures show that it lies under the pointer only when the box is moved up by
  a little. The game moves the box up by as much as it needs to fit, so the further down the item is, the lower the
  pointer sits inside the box: over the picture, the jobs row or the stats. The dot is covered only in a narrow band of
  window places, about the hand's height. The Windows report `report-item-20261213-184541` shows that band exists. This
  changes no decision in the spec: the design already finds the box by parts below the hand in every case seen. I have not
  edited the spec.
- Spec Risks, "The hand covers the line, the jobs row or the first mark": the spec says a hand at the box's top-left
  corner cannot reach them. True, but captures 1 and 2 show the hand over the stats and the jobs row when the box is moved
  up further. In both the dot shows, so the reading does not depend on those parts. A picture where the hand covers both
  the dot and the jobs row cannot happen with one hand: they are about 100 rows apart.

## Autonomous decisions

1. **No capture kept, no criterion 6 test.** The plan keeps only pictures where an equipment description is moved up and
   the hand covers its dot. None qualifies, and the instruction for this step was not to force one. I did not cut any of
   them into `recordings/` (that also writes in the data folder, which this session was told to leave alone).
2. **No other test from these captures.** A test that they read as today would have to read from the task's results
   folder, which is deleted when a task is finished. Testing them for good would mean cutting them into `recordings/`, and
   they add nothing that criterion 5b (no false `covered` on 10 recordings) does not already check. A generated-picture
   test with the hand on the box's left side would use `white_pointer_hand()` from `tests/fakes.py`. The `build-hand`
   branch removes that function, and it is also changing `tests/test_descriptions.py` at the lines such a test would sit
   beside. Adding the test now would only make a conflict for that branch to resolve.
3. **A new collection task, `tasks/description-moved-up-a-little.yaml`** (capture x4, 5 s delay, Mac only), in place of
   `tasks/description-moved-up.yaml`, which is deleted in this commit since its results have been checked. The new
   instructions say what went wrong last time and how to get it right. Start with the window high enough that the
   description opens wholly below the pointer. Then lower it a little at a time until the description first moves up, so
   the fingertip covers the dot. If the hand is on the picture or the job names, raise the window a little. A taller
   description needs a higher window. It still asks for one picture with the worn item's box beside it. A new name rather
   than a rewrite of the old file, so the results of the two tasks are never counted together (the old folder already
   holds 4 results, its full amount).
4. **The item stays in implement**, not advanced to review: the plan says it does not leave implement until step 5 is
   done or the owner decides otherwise. Steps 1 to 4 were reviewed and merged already (comment of 2026-12-14T16:00:00Z).
   If the owner would rather close the item without a Mac picture of the case, criterion 6 can be dropped. Windows report
   184541 is a real picture of the case, and its crop is already tested (criterion 7). That decision is the owner's, so I
   have not made it.

## Still to do

- **The data folder:** `tasks/description-moved-up/` (4 results, about 22 MB, nothing cut from them) can be deleted. This
  session was asked not to write there, so it is left for the coordinating session. Then run
  `.venv/bin/leafpeek recording task-folders --task-files <checkout>/tasks` to check it is no longer listed.
- **Step 5 again** when `tasks/description-moved-up-a-little` has results, as plan step 5 says.

## Test results

- The item's test files: `tests/test_descriptions.py`, `tests/test_windows_fonts.py`, `tests/test_learning.py`,
  `tests/test_shop_covers.py` and `tests/test_tasks.py` : **187 passed** in 111.55 s.
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2987 passed, 46 skipped** in 820.77 s, with the recordings present, so the `owner_data` tests ran. No timing test failed.
- `leafpeek check-rules leafpeek/`: "No forbidden names found." (exit 0).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Records changed

- `tasks/description-moved-up.yaml` deleted; `tasks/description-moved-up-a-little.yaml` added.
- No code, capability, taxonomy or design change.
