# Plan: a browser test that gets no answer says how far its page had come

1. **The helper, with its test first.** `tests/test_page_answers.py`: small pages without Python that hang, leave an error or a rejected promise uncaught, name a script that is not there, and a browser that the test kills; also a late step of the visit before. Then `tests/page_answers.py` and `tests/reader_page/tells.js`. Done when the tests were red without the helper and are green with it (criteria 1 and 2).
2. **`played` uses it** (`tests/test_reader_page_in_browser.py`). Done when all tests that use `played` pass.
3. **`a_page_that_saves` uses it** (`tests/test_store_in_browser.py`). Its tests do not change. Done when they pass.
4. **The kept test uses it, and its page tells its steps** (`tests/test_kept_in_browser.py`, `tests/reader_page/kept.js`). The two visits become a function that takes the page's script and the limit. Done when it passes in its usual time (criterion 4).
5. **Three broken copies of `kept.js`** in the scratch folder, not committed, each run through that function with a short limit. What the test says goes into the implement round (criterion 3).
6. **The browser tests three times,** `tests/test_no_fixed_sleeps.py`, `leafpeek check-rules leafpeek/` and `tcw validate` (criterion 5).

## Documentation Sync

No entry fires: nothing that a player, a plugin's author or a contributor does changes. The helper's own comment says how to use it.

## Verification

Windows: the tests there have to be run by the session on the Windows computer. Whether the next real failure can be explained by the new message shows only when it happens.
