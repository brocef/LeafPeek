# browser-app, browser-check and browser-share say an out-of-range --port in one line instead of a traceback

`leafpeek browser-app`, `browser-check` and `browser-share` take `--port`. A number outside 0 to 65535 makes binding raise
`OverflowError` (not `OSError`), which none of them catches, so the player sees a Python traceback. `leafpeek run` now checks the
range first and says it in one line with exit code 1 (`leafpeek/tools/run.py`, `_run`); the three tools should do the same.

## Origin

Found while fixing the same fault in `leafpeek run`, in the overlay opt-in item's implement round 2
(`2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay`). It predates
that item.

## References

- `leafpeek/tools/run.py` `_run`, and `test_a_port_out_of_range_is_one_line_and_starts_nothing` in tests/test_run.py — the
  pattern to follow.
- The item "Make the test suite fast" (at plan) also changes `browser_check.py` and its tests; whichever lands second merges.
