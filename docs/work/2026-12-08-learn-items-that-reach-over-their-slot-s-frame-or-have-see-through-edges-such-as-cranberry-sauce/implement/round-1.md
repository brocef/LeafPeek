# Implement, round 1

- `leafpeek/engine/learning.py`: `SHADOW`, `_shadow`; `_solid` leaves out shadows of the slot's colour; `_framed`
  accepts black and shadowed frame pixels when no pointer colours are near.
- `tests/test_learning.py`: `test_an_item_with_a_see_through_edge_that_reaches_over_its_frame_is_learned_from_its_description`
  (fails without the change) and `test_a_pointer_over_the_frame_is_still_a_cover`.
- `leafpeek/tables/pictures.json` and `item-pictures`: Cranberry Sauce (9ea18e9954f660d6, from capture-20261208-110218,
  slot 24) and The Green Relaxer (31d08bfec579ee1e, auto-session-20261204-105026 frame 462; its description at frame
  465 names it, and the picture is a green and blue folding chair). `tests/test_items.py`: 100 kept pictures.
- `docs/items.md`: 100 of 105, and the paragraph on what is a cover.

Checks: criterion 1 by script, both orders: "Cranberry Sauce", 1, 2020031. `tests/test_learning.py` and
`tests/test_items.py` 32 passed. Full suite below.
