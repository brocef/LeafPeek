# Plan: the core's and each plugin's logs, in files kept to a size

Follows the spec beside this folder (`spec/spec.md`, with its Decisions and both "Changes after spec review"
sections). Criterion numbers below are the spec's acceptance criteria.

## Before starting

- **This item is blocked by the configuration item**
  (`…-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted`), and
  starts only once that item has landed. It uses what that item makes:
  - the core's declarations in `leafpeek/host/settings.yaml`, where step 2 adds `log_file_kb` and `log_files_kept`;
  - `Host.core_settings`, the `local` argument of `Host`, and `local` settings being left out and refused on a server;
  - `leafpeek/host/early.py` (`hold()` and `release(handler)`) and the hook `Host._open_log()`, which returns None
    there and which step 3 here makes open `logs/core.log`;
  - `leafpeek_folder()` and `data_folder()` in `leafpeek/frames/data.py`, so the logs follow `data_folder`.
  The spec's "until configuration exists, the defaults are used" therefore never happens: configuration is already
  there.
- **Files shared with the configuration item**, not to be changed by both at once (the configuration item must be
  finished with them first): `leafpeek/host/host.py` (steps 3, 5, 9), `leafpeek/host/plugins.py` (steps 5, 6, 7),
  `leafpeek/tools/run.py` (step 4), `leafpeek/host/process.py` (steps 4, 10), `leafpeek/plugin.py` (step 8),
  `leafpeek/host/diagnostics.py` (step 9), `leafpeek/tools/overlay.py` (step 11), `leafpeek/host/settings.yaml`
  (step 2). This item does not change `leafpeek/host/screen.py`.
- **Work going on elsewhere.** Another agent is changing `leafpeek/plugins/market_analyzer/` and
  `leafpeek/builtin/player_shop.py`. This plan changes neither: the bundled plugins already log nothing but
  tracebacks (spec, Problem 4), which goes through `leafpeek/plugin.py`. Leave those files and their tests alone.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **Where the code goes.** `leafpeek/host/logs.py` (new): the line format, the `~` rule for paths, the size-limited
   file handler, the reader of a plugin's standard error, and the answer for "Open logs".
2. **The handler** is a subclass of the standard library's `logging.handlers.RotatingFileHandler` (one lock per
   handler, so one writer per log), with `maxBytes = log_file_kb × 1024` and `backupCount = log_files_kept`. Its
   additions: a line longer than 2,000 characters is cut and says so; when renaming fails it keeps writing to the
   current file, tries renaming again at most once a minute, and drops lines past twice the size with one line saying
   so; any other failure to write is said once on standard error and the line dropped; nothing it does raises.
   `log_files_kept: 0` means the current file only. The standard class never begins a new file when its
   `backupCount` is 0 (its documentation: "if either maxBytes or backupCount is zero, rollover never occurs"), so
   the file would grow without end; the subclass handles 0 itself by emptying the current file when it is full.
3. **Warnings still reach standard error.** Today they get there only through Python's fallback, which stops as soon
   as the `leafpeek` logger has any handler. So `Host.start` also adds a handler printing warnings and errors on
   standard error, unless the root logger already has one (`leafpeek host-process` sets one up with
   `logging.basicConfig`, `process.py:176`). `Host.start` sets the `leafpeek` logger's level to information, and
   `Host.stop` removes both handlers and puts the level back.
4. **Host-process sizes.** `Host` gains keyword arguments `log_file_kb=None, log_files_kept=None`; when given they
   are used instead of the settings (on a server the settings have no `local` values at all). `leafpeek host-process`
   passes `--log-file-kb` and `--log-files-kept` through, checked with the same limits as the settings.
5. **Where each plugin's log is.** `Plugins` and `Running` get a keyword argument `logs`, the folder of plugin logs
   (`<host folder>/logs/plugins`); the plugin's log is `<logs>/<name>.log`. Each `Running` keeps one handler for its
   log for as long as the host lives, shared by every run of the plugin, so the reader thread of each run and
   LeafPeek's own lines go through one lock.
6. **What the debug-picture line names.** `save_picture` is given reasons like `{"exp_text": "covered"}` (allowed:
   area names and reason codes), `{"item": <name>}` and `{"item_not_in_table": <name>}` (allowed: item names), and
   `{"gain_unread": <the unread lines joined>}` (`leafpeek/host/diagnostics.py:109`). The last may be read text, so
   the log line gives only how many lines were unread. The debug picture's own `.json` file keeps what it keeps now;
   it is not a log.
7. **The one function for "Open logs"** is `logs.where(owner, host=None) -> tuple[Path | None, str]`: with a host in
   the same program, the file (or the logs folder when the file does not exist yet) and an empty text; with no host
   (the core is elsewhere), None and "The logs are on the computer that runs LeafPeek's core.". `owner` is `"core"`
   or a plugin's name.

## Steps

### 1. The log file handler and the line format, on their own

- `leafpeek/host/logs.py` (new): the formatter (`2026-12-08 14:03:12.345 -0500 WARNING engine: …`, local time with
  its offset, traceback on the lines after); `shown(path)`, which writes the home folder as `~`; the handler of
  decision 2.
- `tests/test_logs.py` (new): the time format of criterion 1; a 10,000-character line is cut and says so; criterion
  4 for one handler (`log_file_kb` 10, `log_files_kept` 2, 100 KB written → the current file, `.1` and `.2`, none
  larger than 10 KB and one line); criterion 10 at this level (an unwritable folder: one message on standard error,
  nothing raised); criterion 11 (renaming replaced by one that fails: lines arrive until the file is twice the size,
  then one line says lines are dropped, then nothing; renaming working again begins a new file; nothing raises);
  `log_files_kept: 0`.
- Done when: the new tests pass; nothing uses the module yet.

### 2. The two settings

- `leafpeek/host/settings.yaml`: `log_file_kb` (integer, 1024, from 10 to 102400, restart, local) and
  `log_files_kept` (integer, 3, from 0 to 20, restart, local), with the descriptions of the spec's table.
- Tests (in the configuration item's settings tests, `tests/test_settings.py`, and the host-process test): both
  appear in a new `core.yaml` of a `local` host with their defaults and "(applies when LeafPeek next starts)"; a
  host-process `core.yaml` has neither; a `setting` message for `log_file_kb` to a host-process is answered with `E`
  (criterion 14, last sentence).
- Done when: those tests pass. Nothing reads the values yet.

### 3. The core's log in `Host.start` and `Host.stop`

- `leafpeek/host/host.py`: `_open_log()` makes `<host folder>/logs/` and returns the handler of step 1 for
  `core.log`, sized from `log_file_kb` and `log_files_kept` (from the arguments of decision 4 when given, otherwise
  from `core_settings`, otherwise the defaults). `Host.start` adds it and the standard-error handler of decision 3,
  then writes the "started" line with LeafPeek's version (`leafpeek.__version__`), Python's version and the operating
  system and its version, then the settings-and-data line (paths through `shown`), then `early.release(handler)`.
  `Host.stop` writes "shut down" after the plugins have ended, then removes the handlers.
- `tests/test_logs.py` (or `tests/test_host.py`): criterion 1 (the first line of the run; a warning through
  `logging.getLogger("leafpeek")` is in the file with the time format and still reaches standard error; after `stop`
  a warning is not in the file; a home-folder path appears as `~/…`), criterion 2 (a line logged before `start`,
  with `early.hold()` on, is printed on standard error at once and is in `core.log` after the "started" line, and is
  not printed on standard error a second time), criterion 16 (sizes from `core.yaml`), criterion 15 (with
  `data_folder` naming another folder, a host built as `leafpeek run` builds it puts `logs/core.log` there).
  The configuration item's in-memory test of its criterion 16 still passes: it replaces `_open_log()`.
- Done when: those tests pass.

### 4. Uncaught errors

- `leafpeek/host/logs.py`: `catch_uncaught()`, which sets `sys.excepthook` and `threading.excepthook` to log the
  error with its traceback through the `leafpeek` logger (and then call the previous hook, so the terminal still sees
  it).
- `leafpeek/tools/run.py` and `leafpeek/host/process.py`: call it at start, beside `early.hold()`.
- Tests: an error raised in a thread made after a host started reaches `core.log` with its traceback (criterion 12,
  in-process for `run`'s set-up); for `host-process`, a test that makes the process raise in a thread is not
  possible from outside without a test-only switch, so its half of criterion 12 is checked by calling the same
  set-up function in-process with a `Host` made as `host-process` makes it.
- Done when: those tests pass.

### 5. Each plugin's log, through a pipe

- `leafpeek/host/plugins.py`: `_Process` starts the plugin with `stderr=subprocess.PIPE` and `PYTHONUTF8=1` added to
  its environment; one reader thread per run reads the pipe in bytes, at most 2,000 characters a line (the rest read
  and dropped with a mark), decodes with `errors="replace"`, and writes `<time> | <line>` through the plugin's
  handler (decision 5); it always reads, even when the log cannot be written. `Running` writes `LeafPeek: started
  (LeafPeek <version>, protocol 1)` at each start. `plugin-data/<name>/log.txt` is no longer opened (the plugin's data
  folder is still made, for its own files).
- `leafpeek/host/host.py`: passes `logs=<host folder>/logs/plugins` to `Plugins`.
- `tests/plugins/talks/` (new: prints `hello` to standard error, then bytes that are not UTF-8, then a
  10,000-character line, then draws) and `tests/plugins/loud/` (new: writes 20 MB to standard error, then draws).
- `tests/test_plugins.py`: the `start` fixture passes `logs`; criterion 3 (`| hello` after `LeafPeek: started`, the
  time format, replacement marks, a cut line, still running, no `log.txt`), criterion 5 (the loud plugin's drawing
  arrives, its log stays within criterion 4's limits with small sizes, and a step loop every 0.1 s is not held up),
  criterion 4's plugin half.
- Done when: those tests pass.

### 6. What LeafPeek writes when a plugin crashes, hangs or is turned off

- `leafpeek/host/plugins.py`:
  - `crashed` works out the reason text (`stopped with exit code N`, `ended by signal N`, `read nothing for 10
    seconds, so it was ended`, `was too slow for its events`, `could not start: …`, `failed: …`) and the next line
    (`starting it again in N seconds`, or `turned off after 5 crashes in 10 minutes`), and **hands both to the run's
    reader thread**, which writes them once it reaches the end of the output or one second has passed, whichever is
    first; with no reader (the command could not start) a short-lived thread writes them. `crashed` itself returns at
    once; the restart time is not changed.
  - the core's warning names the plugin and `shown(<its log>)` instead of `log.txt`.
  - `turn(False)` writes `LeafPeek: stopped (turned off by the player)`; `Plugins.close` writes `LeafPeek: ended
    (shut down)`, or `LeafPeek: ended forcibly; it did not end within 2 seconds` when `end` had to kill it.
- `tests/plugins/crashes/main.py`: print one line to standard error before raising. (Its exit code changes from 3
  to 1 if it raises an error rather than `SystemExit(3)`; criterion 6 expects exit code 1, so it raises
  `RuntimeError`. Check `test_a_plugin_that_keeps_crashing_…` still passes.) `tests/plugins/forks/` (new: starts a
  child process that keeps the standard error open and sleeps, then crashes).
- `tests/test_plugins.py`: criterion 6 (the plugin's line, the traceback, then the crash line and "starting it again
  in 1 seconds"; the core's warning names the log; after 5 crashes in the test's clock both logs say it was turned
  off; the `forks` plugin is started again on time; the step on which the crash is noticed returns within 0.1 s),
  criterion 7 (the `deaf` plugin with a short `STUCK`: its log says it read nothing and was ended; the `stubborn`
  plugin at close: ended forcibly), and the "stopped (turned off by the player)" line.
- Done when: those tests pass.

### 7. What no log may keep

- `leafpeek/host/plugins.py:119-134`: `_text` and `_sound` raise errors naming the fault and the kind of value (`a
  text part is a list`, `a number cannot be drawn`), never the value; `:220`'s warning then quotes nothing read.
- `leafpeek/overlay.py:102`: "a button failed" with the plugin's name where known, not the button's text.
- `leafpeek/host/diagnostics.py`: nothing yet (step 9 adds its lines under decision 6).
- `tests/test_logs.py`: criterion 9 (a host with the bundled plugins and a test plugin that draws the sentinel in a
  wrong part, with a seller's name, a shop title and a chat line as sentinels in pushed values and events; afterwards
  no file under `logs/` holds a sentinel). The "search of `leafpeek/`" half of criterion 9 is done at review, by
  reading every logging call and `print` to a log against "What no log may keep".
- `tests/test_plugins.py:129` (what could not be drawn) keeps passing; adjust only if it checks the error's text.
- Done when: those tests pass.

### 8. A repeated traceback once, then a count

- `leafpeek/plugin.py`: `_safely` and the drawing's `except` print a traceback the first time; the same traceback
  again (same text) adds to a count, printed as `the same error again, N times` at most once a minute and when a
  different error comes.
- `tests/plugins/repeats/` (new: its click handler raises the same error each time).
- `tests/test_plugins.py`: criterion 8 (50 clicks → one traceback and a line with the count, in its log).
- Done when: those tests pass.

### 9. What else the core's log keeps

- `leafpeek/host/host.py`: subscribes to `game_window_found`, `game_window_lost` (and the window's size and display
  mode changes the engine reports; size and scale only), and logs each once per change; logs the engine's `problem`
  events it already polls (`host.py:96-97`).
- `leafpeek/host/diagnostics.py`: a line for each debug picture saved (its file name and what failed, under decision
  6) and for each failure to save.
- `leafpeek/frames/clips.py`: a line for each recording or capture saved (`:110`, `:125`) beside the failures it
  already logs (`:106`, `:134`).
- `leafpeek/host/plugins.py`: each plugin started, stopped by the player, ended at shut down, crashed, turned off
  after crashes, ended forcibly, as information or warning lines in the core's log too.
- Tests (in `tests/test_logs.py`, with the fakes of `tests/fakes.py`): a game window found and lost each give one
  line; a debug picture of an unread gain line logs a count, not the text; a capture saved gives a line; a plugin
  turned off and on gives both lines in the core's log.
- Done when: those tests pass.

### 10. `leafpeek host-process`

- `leafpeek/host/process.py`: `--log-file-kb` and `--log-files-kept` (decision 4; out-of-range values refused by
  argparse with the settings' limits); passed to `Host`. It keeps `logging.basicConfig(level=WARNING, stream=stderr)`
  so the operator still sees warnings.
- `tests/test_host_process.py`: criterion 14 (`player/logs/core.log` and `player/logs/plugins/*.log` exist after a
  run; with `--log-file-kb 10 --log-files-kept 1` and a plugin that writes much, each log has the current file and
  `.1` only, within the size).
- Done when: those tests pass.

### 11. `overlay.log`, and the answer for "Open logs"

- `leafpeek/tools/overlay.py`: `leafpeek overlay` (no core in the program) adds the step-1 handler for
  `<data folder>/logs/overlay.log`, with the defaults (it has no settings of its own), and removes it at the end.
- `leafpeek/host/logs.py`: `where(owner, host=None)` (decision 7).
- `tests/test_logs.py`: criterion 13 (`core.log` and `plugins/debugger.log` for a host, the folder when the file is
  missing; no path and the spec's text without a host); a `Connected` overlay run in a test writes `overlay.log` in
  the data folder.
- Done when: those tests pass.

### 12. Documents and records (one block, at the end)

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `AGENTS.md` nor `CLAUDE.md`
has the section). The documents below are those the spec's "Documents" section names.

- `docs/plugins.md`: where a plugin's log is now (and that the old `plugin-data/<name>/log.txt` is left as it was);
  the rule on what a log may keep, including that the player's own name may appear; what LeafPeek writes into a
  plugin's log; `PYTHONUTF8`; a repeated traceback printed once.
- `docs/displays.md`: `host-process` writes logs into `FOLDER/logs` and takes `--log-file-kb` and
  `--log-files-kept`; where `overlay.log` is.
- `docs/design.md` 12.5: "keep each app's log separately" says what is built.
- `README.md`: where the logs are, beside where recordings are kept.
- Capabilities: `tcw capabilities add host/logs` ("Find out what went wrong from LeafPeek's logs", the spec's
  wording); `tcw capabilities set` on `host/manage-apps` and `host/process` saying what was built.
- Taxonomy: `tcw taxonomy add host/log`, worded as in the spec.
- `tcw validate`.

## Verification (what the tests cannot check)

- The QA plan comment (20261208T203207Z) on the owner's Mac: `core.log` with the started line and the
  settings-and-data line; each bundled plugin's log from "started" to "ended (shut down)"; turning the Progression
  Tracker off and on; no other player's name, shop title or chat line in the logs after a few minutes in a busy town;
  no file much over 1 MB after normal use.
- Criterion 9's second half (no logging call formats read text) is a reading of the code at review.
- Windows: renaming a file another program holds open is tested on the Mac only by making renaming fail
  (criterion 11); a real Windows check waits for a Windows computer.
- Showing a log selected in Finder or Explorer belongs to the settings window item's QA; this item supplies the path
  only.

## Self-review against the spec

Every criterion has a step: 1 (steps 1, 3), 2 (3), 3 (5), 4 (1, 5), 5 (5), 6 (6), 7 (6), 8 (8), 9 (7; review),
10 (1, and step 5's reader keeps reading), 11 (1), 12 (4), 13 (11), 14 (2, 10), 15 (3), 16 (2, 3), 17 (every step,
12). The start-up order is the configuration item's, completed here by step 3.

## Risks

- **Several hosts in one program** (some tests make two) each add a handler to the same `leafpeek` logger, so each
  host's `core.log` also gets the other's lines while both run. In use there is one host per program (`run`,
  `host-process`, `browser-app`). Tests that check a `core.log`'s contents make one host at a time.
- **Step 6 is the riskiest**: it moves when crash lines are written onto another thread, beside the restart logic
  that the crash tests depend on. It comes after the reader thread exists and has its own tests (step 5).
- **Step 5 changes every plugin's standard error** from a file to a pipe. A reader that stopped reading would make
  a plugin block on writing; the reader never stops while the process runs, and criterion 5's test is the guard.
- **Tests with timing** (criterion 5's step loop, criterion 6's 0.1 s) must allow slack on a busy machine.

## Changes during implementation (round 1)

Where the code departed from the plan above; implement round 1 gives the reasons.

- Decision 5: `Plugins` takes `logs` (the folder) and `sizes`; each `Running` is given its log's handler (`log_file`), not the folder.
- Decision 3: `leafpeek host-process` keeps `logging.basicConfig(level=WARNING, …)` but with `logs.ToStandardError()` as its handler, so
  that the `leafpeek` logger's information lines (now logged) do not reach the operator's standard error, and a failure already printed
  is not printed twice.
- Step 4: `catch_uncaught` logs the error and does not call the previous hook (except for Ctrl+C): the `leafpeek` logger already prints
  it on standard error, so calling the hook would print it twice.
- Step 6: with no run to wait for ("could not start"), LeafPeek's lines are written at once (after any earlier lines still waiting), not
  on a short-lived thread: nothing is waited for, so the step is not held up.
- Step 7: `leafpeek/overlay.py`'s message is "a button of the overlay failed", without the plugin's name: `Button` does not know it.
  Beyond the three places named, every fault in a drawing is raised as `Wrong`, whose text never quotes what was sent (a wrong
  shape name, a wrong key, or a colour that is not one would otherwise be quoted by Python's own messages).
- Step 9: the debug-picture and capture lines are tested in `tests/test_clips.py`, beside the watcher's tests and fakes.
- The `~` rule is applied by the log's line format to every line it writes, tracebacks and plugins' lines included, not only to paths
  the core logs.
