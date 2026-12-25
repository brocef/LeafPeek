`Failures.of` in `leafpeek/host/diagnostics.py` returns as soon as one panel is worth a picture. A second panel that begins to fail in that very picture is marked as saved with it, but the time at which it began to fail may not be noted yet. The next picture notes it as a new failure, so both panels are saved once more a minute later, though nothing has been read since.

Example, one picture a second: the shop fails from 0, the inventory from 5. Saved at 5 (both) and again at 65. If the inventory begins at 4, only the one at 5 is saved.

It costs one needless picture and loses nothing. Seen in the review of `debug-picture-at-once` on 2026-12-24; older than that change. Wanted: the times of all that fail are noted first, and only then it is decided whether a picture is saved.
