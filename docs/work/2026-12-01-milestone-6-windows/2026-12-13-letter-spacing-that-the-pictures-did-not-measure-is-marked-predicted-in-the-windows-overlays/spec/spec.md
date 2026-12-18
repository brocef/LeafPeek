# Spec: letter spacing that the pictures did not measure is marked predicted in the windows overlays

Written on Windows, on branch `description-font-spacing` from main (e4681af0). On main, `description-font` writes no mark,
although `leafpeek/engine/glyphs.py` allows `"predicted": true` on an entry.

## Capability changes

- **Changed: `tools/description-font`.** Spacing that no gap measured is marked `predicted` in the overlay and listed in the
  output. A later run that measures it writes it without the mark. The mark changes nothing LeafPeek reads.

## Decisions

- **D1. What is marked.**
  - A letter, or a pair of touching letters, with a side (`before` or `after`) that no gap set.
  - The space, when no word gap settled its width (the run already says "no word gap settles it" then).
  - A group's free offset is not marked. Every gap between letters inside a group is measured. A pair across two groups was
    never seen, and no single entry is to blame for it; the reader already refuses such a pair rather than misread it
    (`test_a_pair_never_seen_reads_inside_one_linked_group_and_not_across_two`).
- **D2. Where.** In `_written`, which already knows the linked sides and whether the width was settled. `_changed` compares only
  `rows`, `before` and `after`, so the mark cannot set a pair line aside.
- **D3. Dropping the mark** needs no code: each run learns from nothing again and writes every entry whole.
- **D4. The output** lists the marked letters, after the space's line: `spacing no gap measured, marked predicted: ...`.
- **D5. The Windows overlays are written again** with the tool, from the committed lines. Only the marks may change.
- **D6. The marks change no reading.** `Font.parse` reads only `rows`, `before` and `after`. This is shown by reading every
  frame of the Windows recordings in the data folder, with main's overlays and with the new ones, and comparing.

## Criteria

1. A run marks exactly the entries of D1, and a run with more lines that measure them does not mark them.
2. The marked font reads every text as the unmarked one does.
3. The rewritten overlays differ from main's only by the marks.
4. Reading the Windows recordings gives the same result before and after.
