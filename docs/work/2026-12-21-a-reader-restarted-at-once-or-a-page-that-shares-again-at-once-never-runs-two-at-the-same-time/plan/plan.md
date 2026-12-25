# Plan

1. Tests that fail: in `tests/test_browser_share.py` a stand-in whose questions the test answers when it chooses; in `tests/test_share_page_in_browser.py` the real page in a Chromium, with a made picture in place
   of the window and a server that holds answers back. No fixed sleep.
2. `SharedInput`: an Event for each opening, given to its thread, and a lock while a picture is handed on.
3. The page: one object for each share in place of the three shared variables; an `AbortController` for its request; the worker says when it sends nothing more, and the next share waits for that, at most 2 seconds.
4. `docs/design.md` and `docs/displays.md`.
