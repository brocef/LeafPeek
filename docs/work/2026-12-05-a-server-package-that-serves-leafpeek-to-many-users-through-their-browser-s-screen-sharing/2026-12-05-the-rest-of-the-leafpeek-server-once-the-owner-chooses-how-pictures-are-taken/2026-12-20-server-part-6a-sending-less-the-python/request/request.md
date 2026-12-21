# Server part 6a: sending less, the Python half: area and halved pictures in the engine, leafpeek/frames and the host process

## What and why

Part 6a of the LeafPeek server (parent item, "Parts"). Areas, whole pictures and halved pictures in the engine and `leafpeek/frames` (so milestone 4's capture agent reuses them); the host process's `H`, `A` and `W`, the rebuilt full-size picture and the check strip; the reading rate and skipped areas. Python only. This item's plan starts with the measurements in the parent spec's "Sending less": how often each area is unchanged between frames on the owner's two kept shares, how many frames pass `_scale`'s test, and Chrome's halved PNG sizes.

## Product changes

None that a player sees until part 6b uses it.

## Out of scope

The share kit's half and the session service's slot per area (part 6b).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 38, and the Python checks of 39 and 42.
- The item `2026-12-20-the-engine-s-two-halved-pictures-agree-…` may change halving's first step; it does not block this part.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
