# Implement round 1: the core's and each plugin's logs

This is the first implement round, so it answers no earlier rejection. Nothing is committed. Another agent was implementing the
Debugger item at the same time (`leafpeek/plugins/debugger/`, `tests/test_debugger.py`, and the debugger's lines in
`tests/test_host_settings.py`); this round did not touch its files.

## Names taken from the configuration item, checked against the landed code (c52861a)

Every name the plan takes from that item exists as the plan says: `Host._open_log()` (returned None), `Host.core_settings`, the
`local` argument of `Host`, `local` settings left out of `core_settings` and refused by `send` on a host that is not local,
`early.hold()` and `early.release(handler)`, `leafpeek_folder()` and `data_folder()` in `leafpeek/frames/data.py`, and `run.build`.
Two things the plan did not name were already there and are used: `Host.where(settings, data)`, the settings-and-data line (now
written with `logs.shown`), and `settings.core_setting(name)`, used for the two settings' defaults and limits. The settings tests are in
both `tests/test_settings.py` (declarations) and `tests/test_host_settings.py` (a host's files); both were updated.

As the comment from the configuration item's review 1 asked, the sizes on a host that is not local come from the declarations'
defaults (`logs.sizes`), or from `host-process`'s arguments, never from `core_settings` alone.

The names the settings-window plan uses are kept: `logs.where(owner, host=None) -> tuple[Path | None, str]`, `logs.shown(path)`, and
`<data folder>/logs/overlay.log` opened by `leafpeek overlay` (in `Connected.run`), where a warning on the `leafpeek` logger from
another thread lands (tested).

## What was done, step by step

1. **The handler and the line format.** New `leafpeek/host/logs.py`: `Lines` (the line format: local time with its offset, the level,
   the file under `leafpeek/` that wrote it, the text cut at 2,000 letters with `… (cut)`, one line per message, the traceback after,
   the home folder as `~`; `plain` for a plugin's log); `shown(path)`; `LogFile`, a subclass of `RotatingFileHandler` with its own
   `emit`: a new file when the next line would pass `log_file_kb`, older parts moved up and any beyond `log_files_kept` deleted (also
   those left from a higher setting), the current file emptied when `log_files_kept` is 0, renaming that fails → writing on up to twice
   the size and then one line saying lines are dropped, retried at most once a minute; any other failure said once per logs folder on
   standard error and in the core's log, the lines dropped, opening retried at most once a minute; nothing raises. New
   `tests/test_logs.py` with the step's 13 tests. They were red (no module) before the code; each behaviour was then broken by hand
   (the ceiling, the cut, the once-per-folder notice, emptying with 0 kept, deleting beyond those kept, the `~`) and the matching test
   went red.
2. **The two settings.** `leafpeek/host/settings.yaml`: `log_file_kb` (integer, 1024, 10 to 102400, restart, local) and
   `log_files_kept` (integer, 3, 0 to 20, restart, local), and the header comment. Tests: `tests/test_settings.py` (declared, with
   their limits), `tests/test_host_settings.py` (in a local host's `core.yaml` with their defaults and "applies when LeafPeek next
   starts"), `tests/test_host_process.py` (a `setting` message for either is answered with `E`).
3. **The core's log.** `leafpeek/host/host.py`: `Host` takes `log_file_kb` and `log_files_kept` (decision 4) and keeps
   `log_sizes` and `logs` (`<folder>/logs`); `_open_log()` returns a `LogFile` for `core.log`; `start` writes the started line
   (`logs.started_line()`: LeafPeek's version, Python's, the operating system and its version, the machine) and the
   settings-and-data line, releases the held lines, then `logs.attach`; `stop` writes `LeafPeek shut down` after the plugins and the
   engine have ended, then detaches. `logs.attach` sets the `leafpeek` logger to information, adds the handler, and adds one shared
   handler printing warnings on standard error unless the root logger already prints there; detaching puts the level back once the
   last host is gone. Tests in `tests/test_logs.py`: criteria 1, 2, 15 and 16. `tests/test_run.py`'s in-memory test of the
   configuration item's criterion 16 still replaces `_open_log()`; its expectation of the first line and of the last line after
   `stop` was updated (`LeafPeek … started, with Python …`; `LeafPeek shut down`).
4. **Uncaught errors.** `logs.catch_uncaught()` sets `sys.excepthook` and `threading.excepthook` to log the error as critical with
   its traceback; `leafpeek/tools/run.py` and `leafpeek/host/process.py` call it beside `early.hold()`. Test: criterion 12 in-process
   (an error in a thread and one given to `sys.excepthook` reach `core.log`, printed on standard error once); red with the hooks
   removed.
5. **Each plugin's log, through a pipe.** `leafpeek/host/plugins.py`: `_Process` starts the plugin with `stderr=PIPE` and
   `PYTHONUTF8=1`; a third thread reads standard error in bytes, keeps at most `LINE_BYTES` (8,000) of a line and reads and drops the
   rest, decodes with `errors="replace"`, and writes `| <line>` through the plugin's `LogFile`, even when the log cannot be written;
   it sets `output_ended` at the end. `plugin-data/<name>/log.txt` is no longer opened. `Plugins` takes `logs` and `sizes` and gives
   each `Running` one `LogFile` for the life of the host; `Host` passes `logs/plugins`. `LeafPeek: started (LeafPeek <version>,
   protocol 1)` is written once the program runs, before any of its output is read. New test plugins `talks` and `loud`. Tests in
   `tests/test_plugins.py`: criterion 3, criteria 4 (plugin half) and 5 (20 MB written; its drawing arrives; files `.log`, `.1`, `.2`
   within the size; no step over 0.1 s). The `start` fixture passes `logs`; the old `log.txt` test now reads the new log.
6. **Crashes, hangs, turning off.** `Running.crashed(now, why, told=None)`: `why` is still what the player sees; the log gets
   `crashed: <told or why>` (`stopped with exit code N` or `ended by signal N` from `how_it_ended()`, `read nothing for 10 seconds, so
   it was ended`, `was too slow for its events`, `could not start: …`, `failed: …`) and `starting it again in N seconds` or `turned off
   after 5 crashes in 10 minutes`. `_say(..., after=process)` hands them to a thread of their own that waits for that run's
   `output_ended` for at most `OUTPUT_WAIT` (1 s), after any earlier such thread, so the step never waits. The core's warning names
   the plugin, the reason, what happens next and `shown(<its log>)`. `turn(False)` writes `stopped (turned off by the player)`;
   `Plugins.close` writes `ended (shut down)` or `ended forcibly; it did not end within 2 seconds` (`_Process.end` now returns whether
   it had to kill), waits for those lines, and closes each log; a second `close` does nothing. `tests/plugins/crashes/main.py` prints
   a line and raises `RuntimeError` (exit code 1); new `tests/plugins/forks/`. Tests: criterion 6 (the lines in order; the core's
   warning; turned off after 5 crashes in the test's clock; `forks` started again within 1.5 s and the noticing step under 0.1 s),
   criterion 7 (`deaf`, `stubborn`), and turning off and on with both logs. Saying the lines on the step instead turned the `forks`
   test red.
7. **What no log may keep.** `plugins.py`: a new `Wrong` error, whose text names the fault and the kind of value, never the value
   (`a text is a list, not text`, `a str cannot be drawn`, `a colour must look like #00ff00`); `Drawing.of` turns any other fault into
   `Wrong` naming only the kind of error; the "sent something wrong" warning gives a `Wrong`'s text or only the error's kind.
   `leafpeek/overlay.py:102`: `a button of the overlay failed`. New `tests/plugins/spills/` (copied as five plugins, each drawing a
   sentinel in another wrong part). Test: criterion 9 (a host with the bundled plugins and the five, a made-up seller, shop title and
   chat line in the values and in events; none of the 9 files under `logs/` holds any of them); red when `Wrong` quoted the error.
   The "search of `leafpeek/`" half is for review.
8. **A repeated traceback once.** `leafpeek/plugin.py`: `_Errors` prints a traceback once, counts the same one again, and prints
   `the same error again, N times` at most once a minute, before a different one, and when `run` ends. New `tests/plugins/repeats/`.
   Test: criterion 8 (50 clicks: one traceback, then `| the same error again, 49 times`); red before the code.
9. **What else the core's log keeps.** `host.py`: the game's window found (with its size) and lost, the picture's size and scale once
   per change, and the engine's `problem` texts once per change (as `the overlay shows: …`). `leafpeek/host/diagnostics.py`:
   `save_picture` logs each debug picture's file name and what failed, with `said` given by the watcher for unread gain lines
   (`gain_unread: N lines could not be read`; the picture's `.json` keeps what it kept). `leafpeek/frames/clips.py`: a line for each
   capture and recording saved. Plugins' starts, stops, shut down, crashes and forced ends are in step 6. Tests:
   `tests/test_logs.py` (window found and lost, picture size, each once; red without the once-per-change check) and
   `tests/test_clips.py` (the debug-picture and capture lines, and the watcher passing the count; its two stand-ins for
   `save_picture` take the new argument).
10. **`leafpeek host-process`.** `--log-file-kb` and `--log-files-kept`, refused by argparse outside the settings' limits (taken from
    settings.yaml), passed to `Host`. Tests: criterion 14 (`player/logs/core.log` and `plugins/*.log` after a run; with
    `--log-file-kb 10 --log-files-kept 1` and the `loud` plugin, `loud.log` and `loud.log.1` only, every file within the size; nothing
    in the LeafPeek folder) and the refused values.
11. **`overlay.log` and "Open logs".** `leafpeek/tools/overlay.py`: `Connected.run` writes `<data folder>/logs/overlay.log` with the
    default sizes, with a started line and an ended line. `logs.where(owner, host=None)` (decision 7). Tests: criterion 13, and an
    overlay run with a fake platform whose view reader logs a warning from its own thread.
12. **Documents and records.** `docs/plugins.md` (where a plugin's log is and that the old `log.txt` is left alone; a new "Logs"
    section: the line format, LeafPeek's own lines, the cut, `PYTHONUTF8`, the size, the repeated traceback, and the rule on what a
    log may keep, with the player's own name allowed on purpose and the error-message exception), `docs/displays.md` (host-process's
    `players/17/logs/`, its two arguments, the settings being `local`; where `overlay.log` is), `docs/design.md` 12.5 (the log as
    built), `README.md` (the logs folder in the data folder). The project declares no Documentation Sync entries. A note at the end
    of `plan/plan.md` lists the departures below.

## Where the plan or spec was wrong, or the code departed from it

- **Decision 3 was incomplete for `host-process`.** Setting the `leafpeek` logger to information means its information lines also
  reach the root logger's handler, which `logging.basicConfig(level=WARNING, stream=sys.stderr)` leaves without a level of its own,
  so the operator's standard error would get every information line. `host-process` now gives `basicConfig` a
  `logs.ToStandardError()` handler (warnings and up, and it skips a failure notice already printed).
- **Step 4's "then call the previous hook"** would print every uncaught error twice, since the `leafpeek` logger already prints it on
  standard error. The previous hook is called only for Ctrl+C.
- **Decision 5:** `Running` is given its log's handler (`log_file`) rather than the folder; `Plugins` takes the folder and the sizes.
- **Step 6, "with no reader a short-lived thread writes them":** with nothing to wait for, the lines are written at once (still after
  any earlier lines waiting on their thread). Writing a line is not waiting; the step is not held up.
- **Step 7, "with the plugin's name where known":** `Button` does not know which plugin drew it, so the message names no plugin.
  The plan's three places were not the only ones that could quote read text: Python's own messages for a wrong shape name, a wrong
  key or a bad colour quote the value, so every fault in a drawing goes through `Wrong`.
- **The `~` rule** is applied to every line the log format writes (tracebacks and plugins' lines too), not only to paths the core
  logs. The spec's risk that tracebacks show the user name is smaller than it said, for the log files (not for standard error).
- **The spec's "until the configuration part exists, the defaults are used"** never applies: configuration had landed (as the plan
  said).
- Step 9's debug-picture and capture tests are in `tests/test_clips.py`, where the watcher's fakes are, not `tests/test_logs.py`.

## Records

- New capability `host/logs`, "Find out what went wrong from LeafPeek's logs" (Supported; Subject `host/log`, `diagnostics`).
- Changed: `host/manage-apps` (each plugin's log, its lines from LeafPeek, its size) and `host/process` (logs in `<folder>/logs`, the
  two arguments, warnings on standard error). Checked against the other records: nothing else names `log.txt` or a log's place.
- New taxonomy Vocabulary `host/log`, worded as in the spec.

## Results (commands run just now)

- `.venv/bin/pytest -q`: 1381 passed, 4 skipped in 315.74 s (the live tests skipped, as without `LEAFPEEK_LIVE=1`).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `ls -a ~` before and after both full runs: the same names; `~/LeafPeekData` has no `logs` folder.

During the work, two tests in `tests/test_host_settings.py` failed for a while because of the Debugger item's new debugger settings
(that agent's files); they passed in both full runs once it had updated them.

## Left for review and QA

- Criterion 9's second half: reading every logging call and `print` to a log in `leafpeek/` against "What no log may keep".
- QA (comments 20261208T203207Z and 20261209T014655Z) on the owner's Mac: `core.log`'s first lines, each bundled plugin's log from
  "started" to "ended (shut down)", turning the Progression Tracker off and on, no other player's text after a busy town, no file much
  over 1 MB; and the two checks moved from the configuration item (the settings-and-data line; `data_folder` naming another folder).
