# Implement, round 12

Branch `now-leftovers`, from main: points 1, 2, 3 and 5 of the review of round 11. Point 4 (mixed faults name no stat in the panel) stays as it is, since the Overview names them.

1. **The card keeps its lines while a picture is missing.** The view's `reading` has a new key `missed`: true while a picture could not be taken and LeafPeek still says that it reads, and with the
   first picture after it, since a sentence comes back only with the second. "What is read" keeps its lines as long. A picture that shows no panel is still told from that, and says "not in the picture".
   Where there is no picture at all, which the page says above, each line says "no picture": until now "not in the picture" stood there. An older host sends no `missed`, and its page is as before.
2. **After a minimised game all begins anew,** however short it was. `Looked.over` says that LeafPeek no longer says it reads: at once for a minimised or closed window, after 3 seconds of brief failures.
3. **An answer half changed takes nothing back.** Between the engine's two assignments the values are newer than the rest, and `Now.see` leaves such an answer out.
4. **The test for `perhaps`** at a missing picture after one that came in parts: it fails with `perhaps=()` taken out.

**Tests:** 11 in Python failed before, two of them for the new argument alone, and 3 of the page's. `tests/test_now.py`, `test_unread.py`, `test_host.py`, `test_in_browser.py` and `test_engine.py`: 357 passed.
`npm test`: 1,011 passed. The page was built anew on Windows (`npm run build:app`).

**Not done:** the overlay's own line. It is still empty at a missing picture, since it goes by `now`.
