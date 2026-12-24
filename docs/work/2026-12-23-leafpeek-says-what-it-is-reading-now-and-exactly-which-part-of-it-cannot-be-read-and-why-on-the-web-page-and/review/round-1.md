---
verdict: accepted
judges: 11
---

# Review round 1

Steps 1 to 3 were reviewed before each merge (rounds 5 to 8). Step 4 was read by two agents that had not built it, and round 11, which mended their last findings, by a third on Windows, who broke about 20 rules in a copy. Nothing had to be mended before the merge.

**Criteria**

- **Held by tests that fail when the rule is broken:** 1, 2, 4, 5 and 6 (`test_market_under_mouse.py`), 8 and 9 (`test_unread.py`, `test_now.py`), 11 (`test_now.py`, `now.test.tsx`), 12 (`test_debugger_unread.py`, with made-up pictures), 14 (`test_now.py`, `test_reading_privacy.py`).
- **3:** the same file as 1, read and not broken.
- **Checked by hand alone:** 7, that everything stored stays the same over the 495 pictures (rounds 1 and 3); 13, the limits (round 4: 0.81 ms more at the 95th percentile on the desktop; not measured in a browser as in play).
- **10:** partly by tests; the older plugin kit and host were tried by hand, a page built from the older version was not.

Over 3,615 stored pictures no sentence was false. Full runs on 46415cd5: Mac 14,533 Python tests, timing 141, browser 114; Windows 14,188, timing 139.

**Can wait,** taken up next as small mends:

1. While a picture cannot be taken, the card says "not in the picture" of every panel, for up to 3 seconds.
2. After the game was minimised for less than 3 seconds, a sentence comes back with the second picture, true but early.
3. In a rare moment the host can see "nothing is unread" between two steps of the engine, and a sentence goes and has to wait again.
4. Where one stat does not read and another does not add up, the plugin's sentence names neither.
5. No test covers a missed picture between two part pictures.
