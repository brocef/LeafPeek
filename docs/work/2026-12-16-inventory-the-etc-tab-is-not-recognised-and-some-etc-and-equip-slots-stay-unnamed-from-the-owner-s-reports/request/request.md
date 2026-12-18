# Inventory: the Etc tab is not recognised, and some Etc and Equip slots stay unnamed

The owner filed three item reports at 15:10 on 2026-12-16 (Mac, 1366 × 768, a Magician at level 22), without saying which
item each was about. What the orchestrator saw in them:

- **The Etc tab is read as `tab: None`** in report `-151046`, where the Equip and Use tabs are read in the others.
- **Etc slots unnamed beside named ones** after learning: for example the blue snail shell ×78 next to the named Snail Shell
  and Red Snail Shell.
- **Equip tab:** both descriptions (hovered and worn) read correctly, and a hovered item is learned by the next report.
  Some first-row slots stay unnamed (the first slot, never hovered). Slots under an open description are "unknown or
  covered", which is expected.

Go through every unnamed, not-empty slot in all three, say for each whether it is expected (never hovered, covered, a
shared picture) or a fault, and find why the Etc tab is not recognised. Fix the faults.

## Origin

A bug. Owner reports `report-item-20261216-151011`, `-151021`, `-151046`, kept as recordings in the `inventory` category.

## References

- The three recordings in `~/LeafPeekData/recordings/`, each one picture with `readings.json`.
- `2026-12-16-inventory-the-maplemas-ham-is-never-named-…` (being built): learning's frame check; a slot that spills over its
  frame may explain some.
- `2026-12-06-name-every-inventory-item-by-its-picture-…`: items never hovered are named by picture only after that item.
- docs/items.md.

## Product changes

- The Etc tab is recognised.
- Any slot that should be named after learning is named.

## Out of scope

Naming items never hovered (the picture item above).

## Constraints

PNG reports only (design section 10); committed crops show no player's name.
