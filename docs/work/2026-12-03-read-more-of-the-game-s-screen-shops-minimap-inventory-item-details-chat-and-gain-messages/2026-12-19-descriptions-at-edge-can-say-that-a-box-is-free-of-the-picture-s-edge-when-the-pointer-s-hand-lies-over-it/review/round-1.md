---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at fc51fed8, with main and the "(+N)" change merged in: 7521 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- With the stats read, the bottom edge is still taken from the margins alone. Scenery that breaks all of them could hide it. No picture shows this.
- Without the stats, a box whose margins show nothing is called "at the edge". The verdict needs the stats, so nothing is lost there.
- The changed test of `test_equipment_numbers.py` had a name without any box around it. Its picture now has one, and it asserts the same.

## Acceptance criteria

All met, by the builder's figures: no made box at the edge is called free any more (16,827 readings before in own capture, 1,874 from a browser). In 495 browser pictures and 670 own captures with
a description nothing that is read changed.

## Autonomous decisions

- **The request's claim that the fault does no harm was wrong in part:** the stats can be read while a box 3 to 8 columns from the right edge is called free. No real picture shows such a box,
  so the priority stayed low.
- **A second row near the foot instead of a search for the hand,** which costs time in each picture and can miss from a browser.
