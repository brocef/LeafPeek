# Implement round 2

The fixes from the code review of defe1bab (the newest comment on the item before this round). Built on Windows; the owner was
playing, so only the affected test files ran, and the page check ran alone.

## Fixes

1. **One picture that cannot be made no longer ends the sharing.** Drawing and `convertToBlob` are caught for each picture,
   with the frame closed in `finally` (closing a closed frame does nothing). The page says "A picture could not be made (…);
   still sharing, trying again…", the failed count goes up, and the next picture is tried at the pace. Only an error outside a
   picture still ends the sharing as `broken`.
2. **The worker's Blob address is given back** with `URL.revokeObjectURL` once the worker is made, in a `finally` so that a
   worker that cannot be made gives it back too.
3. **`started.onerror` checks `worker === started`**, as `onmessage` does, so an old worker's error never ends a newer share.
4. **Wording.**
   - Design 5.5 and the gaps of `plugins/progression-tracker` and `helpers/gain-messages` now say what the 11 recordings
     with about 20 messages show: two pictures a second told as much as four, and one a second missed some.
   - The `browser_screen` comment in `tests/test_gains.py` says the share sent one picture a second before 2026-12-18 and now
     sends about two.
5. **Tools.**
   - `tools/measure_picture_rate.py` prints the share's `why` line and exits 1 when no share answers, with no traceback. Tried
     on a port with nothing on it.
   - `tools/check_share_page.py` says it was tried on Windows only, with Chrome 159.
6. **The page check gained three checks.**
   - One picture cannot be encoded: a page copy fails the third `convertToBlob`.
   - Nothing changes: the made video stops drawing, so the last picture must be sent again.
   - The window changes its size: the made video goes to 1920 × 1080. The check reads each picture's own size from its PNG
     header.

## Checks

`tools/check_share_page.py`: all 16 checks passed.

| New check | Measured |
|---|---|
| One picture cannot be made | told "A picture could not be made (made to fail once)…", then 2.0 a second |
| Nothing changes | 5 pictures in 5 s, all sent again, none changed |
| The window changes its size | only 1920 × 1080 pictures afterwards, 2.0 a second, PNG median 45 ms |

The earlier checks gave the same results as in round 1: 2.0 a second in front, hidden and shown again, and never two sends at
once.

Tests: `tests/test_browser_share.py`, `tests/test_gains.py` and `tests/test_engine.py`, each run on its own. The full suite still
waits until the owner stops playing. `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.
