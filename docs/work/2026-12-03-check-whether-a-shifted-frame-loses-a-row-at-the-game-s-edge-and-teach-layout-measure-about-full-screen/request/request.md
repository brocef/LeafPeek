# Check whether a shifted frame loses a row at the game's edge, and teach layout_measure about full screen

- The interface sometimes sits one pixel lower or further right in a frame (`m0-p2-dell-2-2026-12-03`, frames 1 to 644). The frame then
  probably lacks one row or column at the opposite edge. Find out whether CrossOver or our removal of the title bar causes it.
- `tools/investigate/layout_measure.py` predicts the wrong scale in full screen (1.5208 instead of 1.3177) and measures one frame
  per window size, so it cannot reproduce the question 4 table by itself.

## Origin

Review round 1 of milestone 0 part 2 (2026-12-03), findings that need a separate change.

## References

- `docs/findings-m0.md`, questions 3 and 4
