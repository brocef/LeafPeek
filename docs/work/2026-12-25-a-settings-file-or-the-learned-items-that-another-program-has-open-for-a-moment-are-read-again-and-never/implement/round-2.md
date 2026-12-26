# Implement, round 2

After the review on a Mac. Each part has a test that failed first or fails when the part is taken out.

| What the review found | Now |
|---|---|
| A change was lost when the file could be read but not replaced | It waits like one on a held file: tried again each second and once more at the stop |
| The same setting changed in the file and by a display: the file's value was written over without a word | The display's value still counts, and the player is told |
| On Windows a file without permission counted as held | Windows is asked after the last try (`leafpeek/platform/win/files.py`): "not allowed" is treated as on a Mac, "in use" stays held |
| `leafpeek read` and `events` ended for a held core file | They go on with `auto` for the letters and the pictures a second |
| The stop could take longer than its second, and always said "open in another program" | One second for all files together, and the true reason |
| Parts without a test | `tests/test_held_files.py`, 85 tests now |

`test_a_whole_visit_without_threads_programs_or_waits`: with one refused reading at the start it failed, since a pause is forbidden there. The test now hands in its own pause for the start and the
stop. A virus scanner was thought to have caused the one failure. It did not: `review/round-2.md` has the cause.

Found on the way, there before this change, and an item of its own: an edit saved while a write is being tried again is written over, and a click believes one look at the file
(`2026-12-25-a-settings-file-edited-while-leafpeek-is-writing-it-or-found-empty-just-after-another-program-let-go-of-it`).

The full suite on Windows, 4b31ed58 (only documents after it): 16,393 passed, 0 failed, 516 skipped; timing tests 144 passed, 5 skipped. Not run on a Mac.
