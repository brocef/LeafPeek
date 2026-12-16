---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at 02116a14 by the orchestrator (reading the code diff) and Codex (read-only, four bounded questions; the session
header said `sandbox: read-only`, and HEAD and the tree were unchanged after). The local model was not run this round; it runs
on round 2. The two crops were checked by eye, enlarged: no name shows.

## Accepted findings, to fix

1. **A corner cover is kept for good.** `_spilled` accepts a slot whose frame is covered on under half of each side, such as a
   menu or window edge over its corner. A slot's fingerprint uses only its middle (`slots.fingerprint`, `[2:18, 12:30]`), so the
   covered picture gets the same fingerprint as the clean one, and `SeenItems.picture` never replaces a picture once stored
   (`leafpeek/tables/seen.py:112`). Codex built it: `screen(in_inventory=art(3))` with `pixels[49:60, 9:20] = 9`, `OFTEN` times;
   the later clean picture is then never stored. Required: a picture accepted only through `_spilled` must not be able to block a
   later one accepted through `_framed` (for example, a `_framed` picture replaces art first stored through `_spilled`), or
   `_spilled` must refuse this case. Add a test that fails today.
2. **A test that cannot fail.** `test_a_hand_over_an_item_that_reaches_over_its_frame_is_still_a_cover`
   (tests/test_learning.py:297) checks only `HAM_FINGERPRINT`, which the hand changes; Codex showed it still passes with
   `_spilled` replaced by `True`. It must check that no picture at all is recorded from the covered slot.

## Not defects

- `near(slot)` is in window coordinates, the same as `slot.place`; clamping at the window's edge cuts, it does not shift.
- `_framed` gives exactly its old answers, for the inventory and for the shop (`left=False`).
