# Spec: Windows text widths

## Finding

Not a bug in units, scale or fallback (measurements in comment 20261216T002445Z): Segoe UI is narrower than the Mac's system
font at the same size, 0.79 to 0.95 of the Mac's widths, mean 0.88; the fixed-width face is 0.985.

## Decision

Keep Segoe UI; change the check, not the font. The layout sizes everything from `Canvas.measure`, so narrower text cannot
spill; the check exists to catch a wrong unit or scale.

## Acceptance criteria

1. On Windows, the fixed-width face is within 10% of the Mac's widths.
2. On Windows, each system-face sample is between 0.77 and 1.05 of the Mac's, and their mean between 0.83 and 0.95.
3. The Mac's own 3% check, the product code, `look.json` and `tests/data/canvas-widths.json` are unchanged.
4. The full suite passes on Windows and on the Mac.

## Non-goals

A different face for Windows; the semibold weight at small sizes (its own item).
