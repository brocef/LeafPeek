# Spec

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/learned-items`: items that reach over their slot's frame, or have
  see-through edges, are learned too.

## Design

In `leafpeek/engine/learning.py`:

- `_shadow(part, colour)`: the pixels that are `colour` darkened by the same amount in each channel (0.4 to under 1,
  within 1.5 per channel), as a see-through edge or shadow leaves it.
- `_solid` (the item's own pixels compared with the description's) leaves out the slot colour's shadows.
- `_framed` still accepts a frame of exactly its colour. Otherwise, each frame pixel must be its colour, black (an
  item's outline) or its shadow, and no pointer colours (`slots.hand_pixels`) may be in or around the slot; the
  pointer's own outline is black, but its hand is always beside it.

The fingerprint is unchanged. The two items this finds, Cranberry Sauce (the owner's capture) and The Green Relaxer (in
`auto-session-20261204-105026`, which the new frame rule records; its description is in the same recording), are added
to `pictures.json` and `item-pictures`.

## Acceptance criteria

1. On the owner's two captures, a learner names slot 24 "Cranberry Sauce", count 1, id 2020031, whichever is seen first.
2. A made-up item with a see-through edge pixel and an outline and shadow over its frame is learned from its
   description; without the change it is not (test).
3. A pointer whose outline is over the frame is still a cover (test).
4. `test_no_item_of_a_recording_is_learned_wrongly` passes: no learned name differs from the table, and every recorded
   picture is in it.
5. Full suite, check-rules and tcw validate pass.
6. In the game: an item like Cranberry Sauce, pointed at once, is named in the inventory (the Debugger's panel).
