# Plan

1. `tests/test_inventory.py`: `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short`, on the Mac and in browser
   pictures, with the hand at the 17 places where the old reader read short. It must fail before the change.
2. `leafpeek/builtin/slots.py`: `_tinted` (the Mac) and `_beside_hand` (a browser's pictures), called first in
   `_partly_hidden`; constants beside the others.
3. Measure: the hand sweep on both (no wrong count), and every count in the recordings `auto-session-20261204-105026` and
   `sweatbottom-shop` on the Mac against the readings before (none lost or different).
4. Records: `reading/inventory` gaps; nothing in design.md needs changing (6.4's "never guess" already says it).
5. `pytest`, `check-rules`, `tcw validate`.
