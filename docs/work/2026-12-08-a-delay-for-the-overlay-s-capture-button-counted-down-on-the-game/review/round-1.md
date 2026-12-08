---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer): `tests/test_host.py` and `tests/test_overlay.py` 45 passed; tcw validate
0 errors; check-rules clean.

Criteria 1-6 met (the two tests in `tests/test_host.py`; the 30-second ceiling checked by hand). Criterion 7 is the
owner's, in QA. The overlay redraws 10 times a second on a timer, so a delayed capture is at most 0.1 s late; it
cannot fire twice (`_due` is cleared first, and clicks and drawing share the main thread); it fires while hidden.
Old or odd saved values read as 0. The capability description and documents are accurate.

Belonging to this change, minor: a hand-edited `"capture_delay": true` passed as a whole number. Fixed after the
review (`type(delay) is int`), a one-word change; host tests pass.

Separate, not changed: a countdown cannot be cancelled while the toolbar is hidden; one that runs out while the game
window is not found fires when it comes back; the buttons after Capture move right while it reads "Cancel capture".
