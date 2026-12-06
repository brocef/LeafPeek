---
verdict: rejected
judges: 1
---

# Review round 1

Reviewer: a separate read-only agent (adversarial code reviewer), not the author, on implement round 1. Its verdict:
"Merge, with notes", no blocking or significant findings, DONE. Rejected here only so the notes below land as
implement round 2 and are reviewed.

It repeated the author's measurements independently:
- recordings, 6,397 frames: no value differs and none is lost;
- the 22 browser pictures: values gained, none lost;
- swapping the old rules into the new browser test reads 0 of 48 cases;
- raising `INK`, lowering `DIGIT`, raising `TILE` or removing the column clearing each fails the "inked as before" tests.

Notes accepted, for implement round 2:
1. The plan's step 2 and a sentence in the spec's Design still said `WHITE` is removed and `DIGIT = 170`.
2. The browser test asserts nothing about the name; add that it is never read there.
3. `docs/design.md` section 18, question 13 still says browser pictures cannot be read.
4. `tools/measure_tolerant_reading.py` repeats the brightness weights, and its docstring says the package does not use
   brightness.
5. The capability's gap text says level digits other than 0, 1 and 4 are not read; the templates hold 0 to 4. The
   reviewer called it older than this change; it is in a record this change edits, so it is corrected here.

Noted, not acted on: a pale yellow pixel (brightness above 215, lowest channel low) now counts as a level digit. No
template is a subset of another, so turning one digit into another needs a cover that removes and adds exactly the right
pixels; none was seen in 6,397 frames, level-ups included.
