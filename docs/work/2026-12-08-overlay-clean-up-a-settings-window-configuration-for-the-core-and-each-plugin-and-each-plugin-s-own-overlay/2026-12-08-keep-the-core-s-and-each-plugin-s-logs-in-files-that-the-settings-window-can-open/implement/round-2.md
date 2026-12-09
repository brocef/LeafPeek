# Implement round 2: the core's and each plugin's logs

This round answers `review/round-1.md` (verdict rejected, judges 1): findings A, B and C, the three it says belong to this change.
The fault that a crashed plugin's child processes are not ended was filed by the review as its own item and is not touched here.
Nothing is committed. The Debugger item's accepted change is still in the tree; none of its files were edited.

Each fault was reproduced with the reviewer's scripts (scratchpad `logs-r1/`) before the fix, and its new test was seen red first.

## A. An unwritable logs folder said twice on standard error

**Cause, confirmed.** `LogFile._say_once` prints the notice, then logs it marked `printed`. Under `leafpeek run` the host's first
lines are written while `early.hold()` still holds, and `early._Held.emit` echoed every record, `printed` or not. With no handler
at all on the `leafpeek` logger and its parents, Python's last-resort handler would print it again too.

**What changed.**
- `leafpeek/host/early.py:28`: the echo skips a record marked `printed`. It is still kept, so it still reaches `core.log` when the
  log can be written. The module's opening text says so (`early.py:6`).
- `leafpeek/host/logs.py:202-203`: `_say_once` logs the notice only when `log.hasHandlers()`. That is the same test Python's logging
  uses before it falls back on the last-resort handler, so with no handler the notice is printed once (by `_say_once`) and not logged.

**Test.** `tests/test_logs.py:482`, `test_a_logs_folder_that_cannot_be_written_is_said_once_on_standard_error_in_a_program_of_its_own`,
in two cases, each a separate Python process (`subprocess.run`) with its own temporary `HOME` and `LEAFPEEK_DATA`, a logs folder
made read-only, counting "cannot be written" on its standard error:
- "as leafpeek run starts the host": `early.hold()`, `logs.catch_uncaught()`, `Host(PushInput(), folder, local=True)`, `start`, `stop`;
- "with no handler at all": a bare `LogFile` written three times, after checking the `leafpeek` logger has no handler.

Both were red before the fix (2 notices each) and green after.

**Reproduction.** `crit10.py` (outside pytest, as `run` sets up): before, 2 lines with "cannot be written" on standard error;
after, 1.

## B. The loud-plugin test listed the logs folder while files were still being moved

**Cause, confirmed.** The drawing can arrive while up to a pipe's worth of the plugin's output is still unread, so the reader may
be in the middle of moving `loud.log` along when the test lists the folder.

**What changed.** `tests/test_plugins.py:289-293`: after the step check (kept as it was: no step over 0.1 s), the test takes the
plugin's process, calls `plugins.close()`, and waits (at most 30 s) for that process's `output_ended`, which the reader sets only
after it has read the pipe to the end and handed every line to the log. Only then are the files listed and their sizes checked.

**Reproduction.** `load.sh` (two busy loops per core) passed 5 of 5 before the change on this run, so it did not show the fault
this time. A heavier variant, scratchpad `logs-r1/r2/load4.sh` (four busy loops per core, the loud test 10 times), failed 1 of 10
before the change, with `loud.log.moving` in the listing, as the review saw. After the change: `load.sh` 5 of 5 passed (each run is
the loud, misbehaving and first crash tests), and `load4.sh` 10 of 10 passed.

## C. A move to a new file that failed partway could lose lines

**Cause, confirmed.** `_move_along` renamed the current file to `.moving`, then moved the older files up, then `.moving` to `.1`. A
failure after the first renaming left the lines in `.moving` while a fresh current file was begun, and the next successful move
renamed the new current file over `.moving`.

**What changed.** `leafpeek/host/logs.py:169-194`:
- `_move_along` (`:169`) now wraps the rest of the move: on any `OSError` after the current file became `.moving`, it renames
  `.moving` back to the current file (`:181`) and raises as before. `_begin` then reopens that same file for appending, so writing
  goes on in it, up to twice the size, as the spec says.
- If putting it back fails as well, `.moving` is left. At the start of the next move, an existing `.moving` is moved first
  (`:174`): the older files move up and it becomes `.1`. Only then does the current file move. `.moving` is never written over, and
  its lines, being the older ones, end up in the older file.
- The moving up is now `_move_up(moving)` (`:184`), used for both.
- `LogFile`'s description says a failure to rename "the full file or an older one" keeps writing to the current file.

**Tests,** both red before the fix and green after:
- `tests/test_logs.py:499`, `test_when_a_later_renaming_fails_the_full_file_is_put_back_and_no_line_is_lost`: the first renaming
  (current file to `.moving`) works, the second fails, and putting back works. Afterwards only `core.log` is in the folder, every
  line is in it, and the "cannot begin a new file" notice is said once. Renaming then works again, a minute later in the test's
  clock. After that there are `core.log`, `.1` and `.2`, and every line written is in one of them.
- `tests/test_logs.py:526`, `test_a_half_moved_file_is_moved_first_and_never_written_over`: every renaming of `.moving` fails,
  putting it back too, so `.moving` stays beside a new `core.log`. Once renaming works, no `.moving` is left, the files are
  within the 3 kept, every line is in some file, and the oldest file holds the first line.

**Reproduction.** `partial.py`: before, "A0..A8 still in some file: []"; after, all nine are found, and the folder ends as
`core.log`, `core.log.1`, `core.log.2`.

## Where the plan or spec was wrong

Nothing new. The spec's "keeps writing to the current file" is now true for a failure at any point of the move, not only the first
renaming.

## Records

No capability or taxonomy record changes: the three fixes bring the code in line with what `host/logs` already says.

## Noticed, not changed

After `Plugins.close` has closed a plugin's log, a reader that is still reading the rest of the pipe hands its last lines to the
closed `LogFile`, which opens the file again to write them. No line is lost, but that file stays open until the handler is
collected. This sits next to the review's separately filed item about a crashed plugin's child processes keeping the pipe open.

## Results (commands run just now)

- `.venv/bin/pytest -q`: 1385 passed, 4 skipped in 329.81 s (the live tests skipped, as without `LEAFPEEK_LIVE=1`).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `ls -a ~` and `ls -a ~/LeafPeekData` before and after the full run: the same; `~/LeafPeekData/logs` does not exist.
