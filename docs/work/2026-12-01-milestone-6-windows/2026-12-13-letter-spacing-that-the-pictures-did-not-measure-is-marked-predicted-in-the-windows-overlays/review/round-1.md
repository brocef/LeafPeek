---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

Reviews implement round 1 (660e3a3f), read by the orchestrator, who did not write it.

## Checks run now

On the Mac, with main (44868084) merged in: the letter, description and boundary tests, 358 passed. `leafpeek check-rules leafpeek/`: exit 0.
`tcw validate`: 0 errors, 0 warnings, 0 unresolved. The full suite on the Mac runs before the merge.

## Acceptance criteria

1. **What is marked:** met, by the test with two names and with twelve.
2. **A marked font reads the same:** met, by the test. In `leafpeek/`, only `description_font.py` looks at the mark, to write and print it.
3. **The overlays differ only by the marks:** met. Compared with main's as data, with the marks left out, both files are the same. Marked:
   `)` in bold14; `+`, `0`, `9`, `D`, `H`, `r`, `t` and the space in bold12.
4. **The Windows recordings read the same:** met by the builder's comparison of 917 frames. Not repeated on the Mac; criterion 3 and the
   code give the same answer.

The capability `tools/description-font` is declared as changed, and its new sentence says what the code does.

## Noted, not a fault

A gap measures the sum of one letter's `after` and the next one's `before`, never each alone. So an unmarked letter's two numbers may still
be one choice of several that read the same. The spec's D1 says so for groups. The same holds for a side seen only beside a space whose
width is not settled: the space then carries the mark.
