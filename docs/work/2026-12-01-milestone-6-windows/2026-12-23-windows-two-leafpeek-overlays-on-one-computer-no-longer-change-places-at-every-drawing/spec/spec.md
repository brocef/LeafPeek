# Spec

**It happens.** On 2026-12-24 two overlays in two programs, over a stand-in window, changed places at each of 28 drawings in 3 seconds, on Windows 11.

1. An overlay knows another LeafPeek's by its window class, `LeafPeekOverlay`. Every version has had it since the first Windows overlay, so an older LeafPeek is known too.
2. Another LeafPeek's overlay does not cover the game, and ours are never placed beneath it.
3. Beside one, ours are placed only when they are not where they belong. An overlay alone makes itself topmost at every drawing, as before; two that did so would change places at the top.
4. An older LeafPeek beside a newer one comes to rest, whichever starts first.
5. Beside no other overlay nothing changes.

Which of two overlays lies above the other is left open: the one that was placed last. Where both draw at one place, one hides the other's drawing there.

Criteria: the tests beside another overlay in `tests/test_win_overlay_logic.py`, and with real windows `test_two_overlays_over_one_game_come_to_rest`.
