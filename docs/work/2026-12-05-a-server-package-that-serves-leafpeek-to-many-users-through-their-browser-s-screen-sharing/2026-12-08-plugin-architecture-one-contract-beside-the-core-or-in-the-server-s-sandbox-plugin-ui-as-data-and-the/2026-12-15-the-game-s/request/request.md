## What and why
Part A of the plugin-architecture item. Chrome's picture of a window includes its title bar, so the overlay draws everything below what it marks (2026-12-08 test on the Mac). The view gains `game_area`, worked out by the host from the picture's size, and the overlay maps that rectangle onto the game's drawing area.

## Product changes
- Drawings line up with the game when the pictures come from a browser's window share.
- A share the rule does not recognise shows a warning notice on the overlay.

## Constraints
The rule, examples and tests are in the parent's spec, "Where the game sits in the picture" and "Criteria the parts must meet", A. No reader changes. Design section 2 holds.

## References
- Parent: `spec/spec.md`.
- `leafpeek/platform/mac/windows.py:33-43` (the title-bar rule), `leafpeek/overlay.py:173-174`, `leafpeek/tools/overlay.py:35`, `leafpeek/host/host.py:197-204`.
