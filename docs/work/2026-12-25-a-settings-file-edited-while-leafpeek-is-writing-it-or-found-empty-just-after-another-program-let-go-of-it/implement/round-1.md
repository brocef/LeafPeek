# Implement, round 1

Branch `settings-edit-kept`, from main c249780d. All in `leafpeek/host/settings.py`, 21 lines more and 5 fewer, with 11 tests (some with several cases) in `tests/test_held_files.py`.

- `File._write` looks at the file just before each try. What another program has saved since is left there, and no further try is made.
- `File.set` lets a change wait while the file is empty. `File.open` and `read_values` look at an empty file a second time after 0.1 seconds.
- The messages say which it was: held, changed by another program just now, or empty just now.

A click takes 1.30 ms instead of 1.17 (the middle of 200, measured on Windows before the review's mends).
