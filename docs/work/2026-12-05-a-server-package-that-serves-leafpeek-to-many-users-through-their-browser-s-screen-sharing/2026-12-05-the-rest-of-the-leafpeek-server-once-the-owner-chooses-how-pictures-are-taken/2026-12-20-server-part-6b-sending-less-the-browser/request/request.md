# Server part 6b: sending less, the browser half: the share kit halves, finds the start, skips unchanged areas, within 5 megabits a second

## What and why

Part 6b of the LeafPeek server (parent item, "Parts"). The share kit halves pictures by the engine's rule, finds the block start for every picture, sends a halved whole picture before areas on a new start, skips areas that did not change (resending each every 3 seconds), and sends what `W` asks; the session service keeps one waiting slot per kind and area. The owner's live measurement: at most 5 megabits a second in every whole minute while trading in a shop.

## Product changes

Sharing the game fits a home connection's upload.

## Out of scope

Changed-tile updates (a follow-up item if criterion 41 is missed).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 39 to 42.
- A miss of criterion 41 stops this part: its report gives the numbers to the owner, who decides what comes next. The goal is not bent. The share kit's changes are reviewed by a person against design section 2.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).

## Added 2026-12-22, from part 6a's rewritten spec

Part 6a's spec, section 12, says what this part builds on; read it first. In short: each message builds on the one before, so the session service may not drop or replace one once it took it from the page, and
must tell the page to begin anew when it refuses one itself. This replaces the parent's one waiting slot for each area.
