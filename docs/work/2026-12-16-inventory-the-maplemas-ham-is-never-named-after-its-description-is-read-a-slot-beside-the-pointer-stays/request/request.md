# Inventory: the Maplemas Ham is never named after its description is read, a slot beside the pointer stays unnamed, and an empty last slot is not marked empty

The owner filed three item reports from the Development panel on 2026-12-16 (Mac, Use tab, 1366 × 768). They show three
things LeafPeek gets wrong in the inventory:

1. **Maplemas Ham never named.** The pointer was on it (row 5, ×16) and its description was read correctly ("Maplemas Ham",
   id 2020036). Ten seconds later, with the pointer away and the slot in plain view, it was still the only slot with no name
   after learning (`completed`). Every other slot the owner had hovered was named. It is a seasonal item whose description
   has a "Usable Until" line and a small clock on its icon; either may matter.
2. **A slot beside the pointer stays unnamed.** In the third report, a blue scroll ×2 next to the hovered Claw Attack
   Scroll: Greater is unnamed after learning.
3. **An empty slot not marked empty.** The last slot of the third report looks empty, but is read as `empty: false` with
   no name.

Find why for each, fix what belongs to the inventory reader or the learning, and add tests from crops (names of other players
blurred; the inventory crop shows none).

## Origin

A bug. Owner reports `report-item-20261216-145447`, `-145457` and `-145524`, kept as recordings in the `inventory` category.

## References

- `~/LeafPeekData/recordings/report-item-20261216-145447`, `-145457`, `-145524`: each one picture with `readings.json`
  (the values read, and `completed`, the values after learning).
- `2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons` (at request): naming slots by
  their picture; related, but these slots were hovered or are empty, which learning and the empty check should already cover.
- docs/recordings.md, "Reports".

## Product changes

- The Maplemas Ham, and any other item whose description has been read, is named in the inventory afterwards.
- A slot next to the pointer is named once its item is known.
- An empty slot is read as empty.

None of the inventory's other behaviour changes.

## Out of scope

- Naming items never hovered, by their picture (the item `2026-12-06-name-every-inventory-item-by-its-picture-…`).
- Other tabs than Use, unless the cause is shared.

## Constraints

- Never use the game's JPEG screenshots; crops come from these PNG reports (design section 10).
- A committed crop shows no player's name.
- Mac first; say whether the same fault would show on Windows.

## Added 2026-12-16

From the spec stage's findings, accepted by the orchestrator:

- **Fault 3 was the orchestrator's mistake.** The last slot of the third report is read `empty: true`; the orchestrator's
  script listed every slot without a name, empty ones included. Product change 3 is withdrawn.
- **Fault 2 is LeafPeek working as designed.** The blue scroll ×2 is the picture every Lesser equipment scroll shares, which
  learning leaves unnamed on purpose (docs/items.md). Product change 2 is withdrawn.
- The third report also shows Greater-scroll pictures named "Blackbull's Deed to the Land", which is the existing item
  `2026-12-14-learned-item-pictures-name-the-greater-scroll-s-picture-blackbull-s-deed-to-the-land-…`; the reports are
  noted there.

This item now covers fault 1 only: the Maplemas Ham, whose plate spills over its slot's border so learning never records it.
