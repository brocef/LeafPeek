## Steps

1. **Tests first.** In tests/test_samples.py: helpers `blocked_samples_folder` (a file in place of the folder, or a
   read-only folder, skipped on Windows and as root, permissions restored at the end) and `counted_threads` (wraps the
   samples module's `threading.Thread` to record which keeper started each thread), and the bold14 test. In
   tests/test_windows_bold12.py, the bold12 test using those helpers. In tests/test_description_font.py, the refusal tests
   for both letter sizes and the command's message. Done when they fail on today's code (spec criteria 1 and 2).
2. **Samples.** `_Kept._start` checks `_failed`; the log message adds "no more are tried until LeafPeek starts again".
3. **description-font.** `_nothing_in`, the per-source check in `lines_of` and `value_lines_from`, and
   `_value_lines_of_source` with its "no equipment description" entry. Done when step 1's tests pass.
4. **Records.** The two capability descriptions; docs/recordings.md ("Samples kept in play" and the description-font
   paragraph).
5. **Checks.** Full suite, `tcw validate`, `leafpeek check-rules leafpeek/`.

## Documentation Sync

docs/recordings.md [Recordings] fires (how samples are kept, and the tool's sources): updated in step 4. README.md
[Public-CLI-API]: the README names description-font only in a list, with no options or behaviour, so nothing there
changes. [User-Visible] does not fire: only development mode and a developer's tool change.
