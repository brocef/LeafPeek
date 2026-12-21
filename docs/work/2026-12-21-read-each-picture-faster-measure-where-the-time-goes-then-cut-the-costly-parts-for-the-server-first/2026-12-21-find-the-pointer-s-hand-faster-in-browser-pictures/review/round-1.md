---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at 20136062 against origin/main by Codex, read-only and separate from the implementer. Its `sandbox: read-only` line was checked, and HEAD was unchanged. Codex ended DONE. I checked its answers.

The full run at 20136062 (`tools/test.py`): **8416 passed, 154 skipped**; timing 21 passed, 2 skipped; exit 0.

## Confirmed
- **The quick test never wrongly rules a form out**, as far as the code shows. `_counted` uses the same padded placement coordinates and form masks as the correlation. Pixels outside the area count zero. See-through pixels are left out through `solid`. `_near_mask` uses the browser's own colour tolerance. Whole-pixel counts at an exact limit survive the 0.125 margin.
- **The order is kept.** `way` resets with each search. A form the quick test lets through goes through today's code unchanged: the same candidates, boxes, scores, sorting and overlap suppression. Past 256 outline survivors, the original correlation runs. Neither path changes the placements returned or their order.
- **The tests compare against a faithful copy of today's search.** The test at the outline's exact limit would catch the margin's removal.
- **The implementer measured** all 546 of the owner's browser pictures: 0 readings differ, and 0 of 697 areas have different placements.

## Narrowed (no code change needed)
- **"The same placements on any computer" rests on a measured margin.** It is not a proof. `SURE` is 0.125 of a pixel count. The largest correlation error measured on Windows was 6e-5, so the margin is about 2,000 times the error. An OpenCV backend off by more than 0.125 of a pixel would break far more than this test. Accepted as it stands.
- **The timing test's comment overstates how it behaves on a busy computer.** Its 20 ms limit is several times the 3 to 7 ms measured. It runs in the separate one-process timing pass, so an occasional interruption should not fail it. Accepted. If it ever fails on a healthy machine, that is a reason to raise the limit, not to doubt the change.

## A decision made for the owner
The implementer measured three small sets (8 pictures, the hand over the inventory) as 4 to 7% slower, and changed spec criterion 6 from "no set slower" to "up to 10%, only where the hand is over the window".
- I accept that: elsewhere the search is 1.2 to 2.5 times faster, and `analyse` is about 10% faster over the parent's 80 pictures.
- The slowdown is the cost of the quick test where the first form fits. No quick test can avoid it.

## Findings
None blocking.
