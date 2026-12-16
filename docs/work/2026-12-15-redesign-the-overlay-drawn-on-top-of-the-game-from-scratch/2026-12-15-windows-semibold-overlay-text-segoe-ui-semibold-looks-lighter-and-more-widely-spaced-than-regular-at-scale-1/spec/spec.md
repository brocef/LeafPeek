# Spec: semibold text on Windows at small sizes

## Finding

Ink per column of "EXP 1,234,567 Settings" (regular / Segoe UI Semibold / bold): 11 px 2.95 / 2.82 / 3.79; 12 px 3.29 / 3.03 /
3.83; 13 px 3.67 / 3.16 / 4.71; 14 px 3.68 / 4.24 / 4.57. Below 14 px GDI's hinting draws Semibold thinner and more widely
spaced than regular. At scale 1 this hits the label (12) and chip (11) steps.

## Decision

Below 14 screen pixels, "Segoe UI Semibold" is asked for as Segoe UI 700, for measuring and drawing alike. Not ClearType
quality: it would change every text on Windows and depend on each PC's font-smoothing setting. Trade-off: at 11 to 13 px,
weights 600 and 700 look the same.

## Acceptance criteria

1. Semibold below 14 px is made as Segoe UI 700; from 14 px as Segoe UI Semibold; every other font unchanged.
2. Measuring and drawing use the same font.
3. The Windows width bands still pass.
4. The full suite passes on Windows and on the Mac.
