---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at 9f4b2c5b against origin/main (017f3e95) by Codex, read-only and separate from the implementer. Its `sandbox: read-only` line was checked, and HEAD was unchanged. Codex ended DONE. I checked its answers.

The full run at 9f4b2c5b (`tools/test.py`): **8466 passed, 154 skipped**; timing 23 passed, 2 skipped; exit 0.

## A decision made for the owner
The item's title asks to "look near where each was last". The implementer measured that and rejected it, and made the whole-picture searches faster instead. I accept the change of approach:
- **It cannot keep the answers.** A window's title or coin found at two places means `not_open`, and `Finder.near` keeps the best place in the whole picture, so the whole picture must be searched every picture anyway. The description panel's place is the leftmost and highest dot of every box, and a box without its dot anywhere means `covered`.
- **Its ceiling was at most 5.4 ms,** and only while windows stay put. The faster searches save 5.8 ms a picture (14%) on browser pictures, and 12% on the Mac's own capture, with no state kept between pictures.

## Confirmed
- **`near`:** each summed term is a non-negative squared difference, and masked terms are zero. So a partial sum that reaches the limit proves the full sum does too. Kept places stay strictly below `limit`, matching today's rejection at equality. Ties still go by `min((score, x, y))`. A picture smaller than the template still gives `[]`.
- **`places`:**
  - BGR packed to BGRA with a constant alpha byte is four bytes, so equality viewed as int32 is equality of the pixels, in either byte order.
  - `_listed` gives row-major places as `np.intp`, as `np.nonzero` did.
- **`_spread`:** the old block means and deviations are exact binary quarters. Their bounded sum is exact in any order, so `k / 4 / n` gives the same float.
- **Descriptions:** `cv2.split` and `_listed` give the same values, order and dtype.
- **No new state between pictures:** the only cache is the existing `find._packed`/`_last`, which is checked against the picture object itself and is unchanged.

## Narrowed
- **"Identical on any computer":** Codex showed a 32-bit numpy whose default integer is 32 bits. There, the old `.sum()` could overflow on an all-black template against white, and `_sums`' int64 gives the right answer instead. LeafPeek runs on 64-bit numpy 2 on the Mac and Windows, where the default integer is 64 bits on both, so readings cannot differ. The new code is only more correct. No change needed.

## Evidence the implementer gave, which I checked
- **Whole recordings,** every frame read in order with today's functions and the branch's: 6,267 frames, 0 different.
  - 546 browser frames;
  - 3,938 frames of 7 Mac recordings, including window size changes, and windows that open, move and close;
  - 1,783 frames of 5 recordings sent as Chrome sends a doubled interface.
  - I read the saved results (`same-mac.txt`, `same-sent.txt`).
- **The new test file:** 37 tests, 16 of which failed on today's code. Each deliberate breakage failed a test.

## Findings
None blocking.
