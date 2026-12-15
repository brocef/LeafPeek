## What and why
Part 2 of the overlay redesign (parent's spec, "Text size, platforms and screens"). The new look needs surfaces with two corner radii, 1-pixel borders, dashed lines and dots, and the layout needs text widths measured by the system instead of guessed from letter counts.

## Product changes
None visible until part 4 uses them; old shapes draw as before.

## Out of scope
The layout itself (part 4); any change to which windows the overlay makes or how it takes the mouse.

## Constraints
- Design section 2: changes to LeafPeek's own windows only; the Windows message test still passes; a person reviews it as a platform-layer change.
- The same measured width on both systems for the same text, within a stated tolerance.

## References
- Parent: `spec/spec.md` problems 1 and 5, Risks 1 and 2.
- `leafpeek/platform/mac/overlay.py`, `leafpeek/platform/win/drawing.py` (already measures text to draw it), `leafpeek/platform/win/controls.py`.
