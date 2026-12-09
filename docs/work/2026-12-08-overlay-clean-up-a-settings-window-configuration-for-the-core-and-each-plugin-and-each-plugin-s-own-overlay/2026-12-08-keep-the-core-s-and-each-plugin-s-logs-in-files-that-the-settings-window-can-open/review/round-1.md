---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Checks run then:
- Full suite twice with a temporary HOME and LEAFPEEK_DATA: 1209 passed, 168 skipped each (the tests needing the
  owner's recordings).
- Once with the real folders: 1381 passed, 4 skipped.
- The home folder and ~/LeafPeekData were unchanged, with no logs folder.
- check-rules exit 0; `tcw validate` clean.

Scripts: scratchpad logs-r1/ (crit10.py, load.sh, partial.py, fail.py, threads.py, steps.py).

Criteria 1-9 and 11-17 met (11 as written, but see C; 4 and 5 rely on the flaky test in B). 9's second half (read by
the reviewer, call by call): no log call formats another player's text. Only item names (allowed) and error messages
(the accepted exception) reach a log. Note for QA: an item name not in the table is read from the gain line, so a
misread could be any text; it still counts as an item name. Criterion 10 is not met (A). Capability records host/logs,
host/manage-apps, host/process and the taxonomy term describe the code. The 8 departures in implement round 1 are all
sound.

The names the settings-window plan uses are all present:
- `logs.where` (logs.py:271);
- `logs.shown` (:43);
- `overlay.log` opened by `Connected.run` (tools/overlay.py:52), with a warning from another thread tested there.

Belongs to this change:

A. Under `leafpeek run`, an unwritable logs folder prints "cannot be written" twice on standard error (crit10.py,
   outside pytest, with `early.hold()` and `catch_uncaught()` as `run` sets them). `LogFile._say_once` (logs.py:186-187)
   prints the notice, then logs it marked `printed`. Only `ToStandardError` drops such records; `early._Held.emit`
   (early.py:28-29) prints it again, and Python's last-resort handler would too when no handler is attached. The test
   missed it because pytest's own handler hides the duplicate. Fix the echo, and add a test that runs the host as `run`
   sets it up, in a separate process, and counts the notices on standard error.
B. `tests/test_plugins.py::test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size` lists the logs
   folder while the reader may still be moving files: the loud plugin can have up to a pipe's worth (about 64 KB) still
   unread. It failed 2 of 5 times on a loaded machine (load.sh), with `loud.log.moving` in the listing. The 0.1-second
   step check itself has a wide margin (about 5 ms measured under load). Check the files after the plugins are closed,
   or once the listing settles, and keep the time check.
C. `LogFile._move_along` (logs.py:169-178) renames the current file to `.moving` first. If a later rename fails (for
   example on Windows, with `core.log.1` open in an editor), a fresh current file is begun and the old lines sit in
   `.moving`. The next successful attempt overwrites `.moving` and loses them (partial.py: lines A0-A8 in no file,
   though 3 older files were allowed). That also goes against the spec ("keeps writing to the current file"). On any
   failure inside the move, put `.moving` back, and never overwrite an existing `.moving`. Add a test where the second
   rename fails.

Needs a separate change (filed as its own item):
- A crashed plugin's child processes are not ended. They keep its standard error pipe and reader thread alive, and can
  write to its log after "ended (shut down)" (threads.py, with the `forks` plugin).
- Not filed, minor: one record per logs folder covers both "cannot begin a new file" and "cannot be written" and is
  never cleared, so a later, different failure in that folder is not said. This matches "once per logs folder" as
  written.
