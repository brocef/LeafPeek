# Tests: the test of what a browser keeps says which visit got no answer, and what its page last did

On 2026-12-25 `tests/test_kept_in_browser.py::test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version` failed once on Windows: `said.get(timeout=LIMIT)` got nothing in 180 seconds. The output says neither which of the two visits it was nor how far the page had come. Its error should name both, so that the cause can be found when it happens again.

## Known

- Commit 503662ac, in a full run. The next full run passed, and so did the test alone: 6 of 6 on Windows and 4 of 4 on the Mac.
- It usually takes about 40 s on Windows for both visits, 57 s in the full run that passed, and 34 s on the Mac. A page or browser that hung is likelier than plain slowness, but that is a guess.
- Nothing under `web/` or `leafpeek/host` had changed. The reader's Python had.

## Origin

The full test run on Windows before the merge of `bar-through-box`.

## References

- `2026-12-24-tests-on-windows-an-edge-started-by-a-browser-test-can-stay-behind-and-hold-its-folder` — another failure in the same file, with a cause that is cured since.
