# Overlay layout: a card that was hidden or dragged comes back without its old column and sizes

The layout keeps each card's column, width, height and whether it was folded for want of room, and never drops them when the card is missing from a
picture or is dragged. A card that comes back later can therefore be drawn too tall for 3 seconds, or go first to a column that no longer suits it.

**To decide in the spec:** how long a card may be missing and still count as the same one. A plugin that restarts, or a card missing for a single
picture, should probably not make the cards jump.

## Origin

Codex's review of 2026-12-16-overlay-layout-a-dimmed-card-s-other-column-..., 2026-12-18. That item drops only the two memories it added.

## References

- `leafpeek/host/overlay_layout.py`, `Layout`: `_columns`, `widths`, `heights`, `_for_room`.
