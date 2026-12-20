---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at 4e583763, with main merged in: 8007 passed, 156 skipped, exit code 0.
- **Reading time,** old and new in turns, three rounds on a quiet Mac: no difference beyond 0.2 ms (a shared picture with a description 19.8 ms, an own capture 5.6 ms).
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- **A free pair can newly lose its verdict** when the hand hides the worn item's stats and its box ends 9 to 60 columns from the picture's edge. It was seen in made pictures only. In the game the hand is on the hovered item.
- **Scenery in the box's colour that reaches the picture's real edge** still makes a free box "at the edge".
- **With the stats read,** a box at the bottom could be called free if scenery breaks all of its margins. This is older, and no picture shows it.

## Acceptance criteria

All met, by the builder's figures: no value differs in 36,980 from real pictures, and in the made ones boxes at the edge called free went from 2,480 to 0 (one box: 2,379 in own capture, 101 from a browser).

## Autonomous decisions

- **The box is measured to the picture's own end,** not "an area of full size has no edge", which would call a taller box than any seen so far free at the edge.
- **Without the stats a box counts as the wider kind** unless a row shows that it is not. This loses a verdict at worst. The other way round could give a wrong one.
