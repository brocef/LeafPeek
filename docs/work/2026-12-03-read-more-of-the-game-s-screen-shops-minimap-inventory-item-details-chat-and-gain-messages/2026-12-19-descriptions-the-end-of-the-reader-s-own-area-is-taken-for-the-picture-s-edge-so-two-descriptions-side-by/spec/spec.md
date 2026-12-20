# Spec: the end of the reader's own area is not the picture's edge

"Free" means that `at_edge` is False. Distances are in the interface's pixels.

## Capability changes

None. No capability says what `at_edge` means.

## Problem

- `DescriptionReader.read` gives `_box_touches_edge` the reader's area (480 by 380, `AreaSpec(cut=True)`). The function takes that area's end for the picture's, also where the area was not cut.
- `_numbers` and `_description` each ask `_box_touches_edge` themselves, with a different `after`. So they can differ when the stats read and a word does not.
- The docstring of `_box_touches_edge` says that a box with its stats read is exactly 230 wide. The code takes the farther of 230 and the end of the box's colour beside the name.

## Goals

- The area's right and lower end count as the picture's edge only where the picture ends there.
- A box at the edge is never called free. A free box called "at the edge" only loses a verdict; the other error gives a wrong one.
- `descriptions` and `equipment_numbers` say the same of a box.

## Non-goals

- The limit of 8, the search for the worn item's box, and everything else that is read.
- Letter learning (`_name_line`, `value_boxes`): it measures on the whole picture already.

## Design

| Way | For | Against |
|---|---|---|
| An area of full size has no edge on that side | One comparison | Right only while every box ends more than 8 before the area does. That holds for the width (468 of 480). For the height it rests on the tallest box seen so far (322 rows, 354 with the 24 rows a second box can stand lower), and a taller one could be called free at the edge |
| A wider and taller area | No new idea | Only moves the same fault, and every reader of `areas` would see another size |
| **Ask for the picture itself** | Right for any box and any picture, also one that ends where the area does | The reader looks past its area for this one answer |

**Advice: the last one.** `leafpeek.extend._frame()` and `Frame.place` exist for this, and the inventory and the pointer's search use them. The box is measured on the picture from the area's corner to
the picture's own end. Where the picture is not known, the area's end counts as before.

**Cost:** scenery in the box's colour that goes on from the box to the picture's own edge still makes it "at the edge".

**What the area's false end had hidden.** A box that seemed to reach it was "at the edge", whatever else was wrong. Two cases would now be called free at the real edge, so both get a rule:

- **The box seems wider than it is,** because scenery in its colour lies beside the name, and a hand covers its left margin. The right margin is then looked for in the wrong column. With the stats read it is now looked for where the known width (230) puts it, otherwise also at the widths boxes have (230 and 282).
- **The box seems taller than any box** (338 rows, one line of text more than the tallest seen), its width is not read, and a hand covers the name's row. The row near its foot then lies in the scenery. Such a box is now "at the edge".

**The two values:** `at_edge` is worked out once for each box, and both values take it. The width is known when the stats read, also when a word does not. Until now the function worked this out from where the text ended, so a name of
another item that ends in just that column would have counted as stats. It is now told.

**The docstring:** for the right edge, the code's larger width is the careful one and stays; the words change. For the right margin the code was wrong, as above.

## Acceptance criteria

1. Scenery in the box's colour beside the worn item's box, or below a box, that reaches the area's end but not the picture's, leaves the box free.
2. A box 8 or fewer from the picture's end is "at the edge", also where the area is full or ends exactly there.
3. Over all nine forms of the hand and a grid of places, for one box and for two, in own capture and from a browser, no made box at the edge is called free.
4. In the 495 browser pictures and the own captures with a description, nothing but `at_edge` differs, and each change of it is looked at.
5. In every reading of criteria 3 and 4 the two values say the same.
6. Each part of the rule, broken once, makes a test fail.

## Risks

- A free box whose stats do not read may be called "at the edge" more often. No verdict is given without the stats.
- A box wider than 282, or taller than any seen, under a hand.

## QA plan

No picture is known in which a player would see a difference, so nothing needs the owner's game. QA confirms that nothing else changed: the tests, and the comparison of criterion 4.
