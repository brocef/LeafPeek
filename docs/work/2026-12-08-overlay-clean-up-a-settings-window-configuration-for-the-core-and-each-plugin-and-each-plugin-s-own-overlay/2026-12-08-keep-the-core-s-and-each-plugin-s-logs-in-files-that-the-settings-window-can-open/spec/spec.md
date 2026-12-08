# Spec: the core's and each plugin's logs, in files kept to a size, that the settings window can open

Part of the epic `2026-12-08-overlay-clean-up-…`. The settings window (sibling item `…-a-movable-settings-window-…`)
draws the "Open logs" buttons and owns the one helper that shows a place on the computer; configuration (sibling item
`…-configuration-for-the-core-and-each-plugin-…`) provides the settings named here and the start-up order. This item
provides the log files, the rules for what goes in them, and the path of each log for "Open logs". The decisions on
its open questions and on its first review are at the end.

## Capability changes

- **New: `host/logs`**, "Find out what went wrong from LeafPeek's logs". As a player, I can find the log of
  LeafPeek's core and of each plugin in one logs folder, each kept to a set size; LeafPeek's own log and the logs of
  the plugins that come with LeafPeek keep no other players' names or chat (beyond the rare error message, below),
  and plugin authors are given the same rule.
- **Changed: `host/manage-apps`.** Each plugin's log moves from `plugin-data/<name>/log.txt` to the logs folder, gets
  the time on every line and a line from LeafPeek at every start, stop and crash, and is kept to a set size.
- **Changed: `host/process`.** `leafpeek host-process FOLDER` writes the player's core log and plugin logs in
  `FOLDER/logs`, and takes `--log-file-kb` and `--log-files-kept`.
- **Taxonomy, new: `host/log`** (Vocabulary): a file of lines, each with its time, that the core or one plugin writes
  while it runs, kept to a set size by moving the oldest part to older files and deleting the oldest of those.

## Problem

What exists now, from the code:

1. **The core's log goes only to the terminal, and is lost.** Every part of the core logs through one logger,
   `logging.getLogger("leafpeek")` (for example `leafpeek/host/plugins.py:27`, `leafpeek/engine/loop.py:24`,
   `leafpeek/overlay.py:18`). `leafpeek run` never sets up logging (`leafpeek/tools/run.py`, whole file; no
   `basicConfig` or handler anywhere but `leafpeek/host/process.py:176`), so Python's fallback prints warnings and
   errors, without a time, to standard error. A player who started LeafPeek another way, or closed the terminal, has
   nothing. `leafpeek host-process` sends warnings to standard error (`leafpeek/host/process.py:176`), which on the
   planned server would be the operator's log, mixed across players, and not the player's.
2. **Each plugin's log grows without end, with no times.** The host opens `plugin-data/<name>/log.txt` in append mode
   at every start and hands it to the plugin as its standard error (`leafpeek/host/plugins.py:154-156`). Nothing ever
   shortens it. A plugin's `print` goes there too (`leafpeek/plugin.py:128`), as do the tracebacks of its failing
   handlers (`leafpeek/plugin.py:182`, `:192`). No line has a time, and no line says when the plugin started, ended
   or crashed: the host says that only in its own log (`leafpeek/host/plugins.py:317`), which is the terminal.
3. **The logs are not in one place.** Each plugin's file is in its own data folder; the core has no file. The settings
   window's "Open logs" needs a file to show, for the core and for each plugin.
4. **Nothing says what a log may keep.** Today no log line of the core or of the bundled plugins writes other players'
   names or chat on purpose (checked: no `print` or logging call in `leafpeek/plugins/`), but a few of the core's lines
   quote text that came from a plugin's drawing, which may be a seller's name: `leafpeek/host/plugins.py:121` and
   `:133` raise errors quoting the value, which `:220` logs; `leafpeek/overlay.py:102` quotes a button's text. And
   the Market Analyzer handles sellers' names and shop titles (`leafpeek/plugins/market_analyzer/store.py:2`), so an
   error message in its log could carry one.

**Sweep for the same fault (files in the data folder that grow without end).** Searched every write in `leafpeek/`
(`open(... "ab")`, `write_text`, `imwrite`): the plugin logs above; `debug/` pictures (`leafpeek/frames/debug.py`,
whole file, which never deletes; 150 files and 217 MB in the owner's data folder on 2026-12-08); manual captures (the
sibling item `…-keep-at-most-a-set-number-of-manual-screenshots-…` covers them, and takes up whether `debug/` needs a
limit too); the Progression Tracker's `sessions.jsonl` (`leafpeek/plugins/progression_tracker/main.py:182`) and the
Market Analyzer's database, which are the plugins' data, kept on purpose. Only the logs are this item's.

## Goals

1. The core and each plugin each write one log, in one logs folder, with the time on every line.
2. Each log is kept to a set size, with a hard ceiling even when a file cannot be renamed; the total for all logs is
   bounded by the settings.
3. LeafPeek's own log and the bundled plugins' logs follow written rules on what they keep, and keep no other
   players' names, shop titles or chat (beyond the one exception stated below, error messages). Plugin authors get the
   same rules in `docs/plugins.md`; LeafPeek cannot enforce them on another author's plugin.
4. A plugin that crashes, hangs or is turned off leaves in its own log, and in the core's, what happened and why.
5. Each log has a known path that the settings window's "Open logs" shows; when the core runs on another computer,
   "Open logs" says where the logs are.
6. Nothing about logging can stop the core or a plugin: a full disk, a log folder that cannot be written, or a plugin
   that writes very much.

## Non-goals

- The "Open logs" buttons, the settings window, and the helper that shows a file in Finder or Explorer (the sibling
  settings-window item, which shares that helper among Configure, View screenshots and Open logs).
- Designing configuration: its file, format, how changes are noticed (the sibling configuration item). This item
  declares the two settings it needs, with defaults, and works with the defaults until configuration exists.
- Anything on the web: log pages, `leafpeek overlay --web`, and whether a server reads the log files or asks the host
  for them. Remotely, "Open logs" only says where the logs are (the owner's decision 5); the pages belong to the server
  item (`2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`, noted there),
  as does what a hosted log shows a player of the operator's machine.
- A command to find or open the logs (`leafpeek logs`): dropped; until the settings window exists, a player opens the
  logs folder.
- Limiting `debug/` pictures, recordings, or the plugins' own data (see the sweep).
- Sending logs anywhere: LeafPeek never uploads a log. "Report issue" attaches nothing (settings-window item).
- A setting for how much detail the core logs. It logs at one fixed level (information and above).
- Logs of the developer tools (`leafpeek record`, `collect`, `doctor`, …), which print to the terminal as now.
- Ending plugin processes on Windows (today `os.killpg`): the Windows work's.

## Design

### Where the files are

- One **logs folder**: `logs` in the folder the host writes in, which is the data folder for `leafpeek run`
  (`~/LeafPeekData/logs`, or `<data_folder setting>/logs` when the configuration's `data_folder` names another
  folder), `FOLDER/logs` for `leafpeek host-process FOLDER` (so on a server each account has its own, beside its
  plugin data), and `<data folder>/browser-app/logs` for `leafpeek browser-app`. It is not a setting: it follows
  `data_folder`, with one set of path rules (the configuration part's).
- In it: `core.log`, the core's; `plugins/<plugin name>.log`, one for each plugin (the plugin's folder name, as now);
  and `overlay.log` for `leafpeek overlay` when it runs without a core in the same program (in the data folder of the
  computer the overlay runs on). The settings window cannot reach `overlay.log` through "Open logs" when the core is
  remote; `docs/displays.md` says where it is.
- Older parts of a log are beside it as `core.log.1`, `core.log.2`, … (`.1` is the newest of them).
- Plugins no longer write `plugin-data/<name>/log.txt`. Files there are left as they are (they are the player's);
  docs/plugins.md says where the logs are now.

### Settings this needs (declared by this part in the core's settings)

| Core setting | Type, default, limits | Meaning |
|---|---|---|
| `log_file_kb` | integer, 1024, from 10 to 102400; restart; local | When a log would grow past this many kilobytes, its lines so far become the `.1` file and a new one is begun. |
| `log_files_kept` | integer, 3, from 0 to 20; restart; local | Older parts kept for each log; the oldest beyond this is deleted. |

So one log takes at most (1 + old files kept) × largest file: 4 MB by default, 20 MB for the core, the three bundled
plugins and the overlay. The current file has a hard ceiling of twice the largest size (below). Until the configuration
part exists these defaults are used.

Both are `local` core settings: a server leaves them out of each player's settings and refuses them if sent, so
players cannot change them. A server's operator uses the defaults, or passes `--log-file-kb N` and
`--log-files-kept N` to `leafpeek host-process`. There is no kind of setting that only an operator may change.

### Start-up order

The same as in the configuration part. When a host starts:

1. `leafpeek run` and `leafpeek host-process` begin holding, before the `Host` is made, every settings problem and
   any line logged before the log file opens (`Host.__init__` already logs, for example `bridge.find`'s line about a
   plugin that cannot be used, `leafpeek/host/plugins.py:67`). Held lines are also printed at once on standard error.
2. The LeafPeek folder is found, and the configuration part's `data_folder()` gives the data folder.
3. The host reads `core.yaml` (with the two log sizes) and each plugin's settings file. Every problem found is held,
   as in step 1.
4. `Host.start` adds the core's log handler (`<the host's folder>/logs/core.log`, with the sizes from step 3) and
   writes the "started" line, the line saying where the settings and data are, then the held lines. Held lines already
   printed on standard error are not printed there a second time. `Host.stop` removes the handler after the shut-down
   lines.
5. The engine and the plugins start.

`leafpeek run` and `leafpeek host-process` also install a catch-all for uncaught errors in threads
(`threading.excepthook`) and in the main program (`sys.excepthook`), which logs them with their tracebacks.

### What every line looks like

`2026-12-08 14:03:12.345 -0500 WARNING engine: the engine could not handle a picture`, then any traceback on the
lines after it. Local time with its offset from UTC, so that lines from two computers or a hosted server can be put
side by side. UTF-8, one line per message, at most 2,000 characters a line (a longer one is cut and says so). The home
folder is written as `~` in every path the core logs (for example `~/LeafPeekData/logs/plugins/debugger.log`), so a
pasted log does not show the computer's user name in LeafPeek's own lines.

In a plugin's log, the plugin's own output keeps the plugin's words after the time:
`2026-12-08 14:03:12.345 -0500 | Traceback (most recent call last):`. Lines that LeafPeek writes into a plugin's log
are marked as its own: `2026-12-08 14:03:12.345 -0500 LeafPeek: started (LeafPeek 0.x, protocol 1)`.

### What the core's log keeps

Information and above, from the logger every part already uses, plus:

- at start: LeafPeek's version, Python's, the operating system and its version, and where the settings and the data
  folder are;
- the game window found, lost, or changing size or display mode (size and scale only), once per change;
- the `problem` events the engine reports (`leafpeek/engine/loop.py:144`, no pictures arriving, and `:161`, a picture
  the engine could not handle);
- each plugin started, stopped by the player, ended at shut down, crashed (below), and turned off after crashes;
- a debug picture saved (its file name and which reader failed with what reason), a recording or capture saved or
  failed;
- settings problems (the configuration part);
- warnings and errors as now, with their tracebacks, and any uncaught error in the core's threads or main program
  (today these reach only the terminal);
- shut down, and any plugin that had to be ended because it did not end in time.

Warnings and errors still also go to standard error, so a developer at a terminal sees them as now. `leafpeek
host-process` keeps sending warnings to standard error as well (`process.py:176`), so the operator still sees them.

### What no log may keep

The rule, for the core and the bundled plugins, and stated in docs/plugins.md for every plugin author:

- **Never** other players' names, sellers' names, shop titles, chat or any other line of text another person wrote
  in the game. Never pictures, and never the whole state or all values at once.
- **May** keep: item names and ids, map names (fixed game data); reader and area names and their reason codes;
  numbers such as sizes, scales and times; plugin names; file names in the data folder. **The player's own character
  name may appear** (decision 4): this is allowed on purpose, not an oversight.
- **The core never quotes text that came from a plugin's drawing or from the screen** other than item and map names
  and the player's own name. Where it reports a plugin's wrong drawing it names the fault and the kind of value
  (`a text part is a list`), not the value. This changes the three places in Problem 4.
- **The one exception: error messages.** A traceback keeps its error's message, because that is often the only clue to
  a fault, and that message may, rarely, quote a value it failed on, which could be read text. This is accepted for
  now (decision 3); the log stays on the player's computer (or in their account), is kept to a size, and is never
  sent anywhere by LeafPeek. If a message is ever found quoting another player's name or chat, a later change may
  scrub them. The bundled plugins write nothing to their logs but such tracebacks.

### How a plugin's log is written

- The host gives each plugin's standard error a pipe instead of the file, and a thread of the host reads it line by
  line and writes each line, with its time, to the plugin's log. It reads at most 2,000 characters a line (the rest of
  a longer line is read and dropped, with a mark), and decodes as UTF-8 with `errors="replace"`, so no output can stop
  it. The thread always reads, even when the log cannot be written, so a plugin never waits on its standard error.
- Plugins are started with `PYTHONUTF8=1` in their environment, so a Python plugin writes UTF-8 on Windows too.
- **One writer per log**: each log file is written through one handler with a lock (the standard library's
  `RotatingFileHandler`, or one like it), so the reader thread's lines and LeafPeek's own lines in a plugin's log never
  interleave inside a line, and only one of them begins a new file.
- The size limit is kept the same way as the core's (Goal 2): a plugin that writes very much can push its own older
  lines out of its log, but cannot fill the disk.
- **A repeated traceback is printed once.** The Python plugin library (`leafpeek/plugin.py:182`, `:192`) prints a
  handler's traceback once; when the same traceback comes again it prints only a count from time to time
  (`the same error again, 120 times`), like the engine's rule of saying a thing once.

### When a plugin crashes, hangs or is turned off

What the host does now is kept (started again after 1, 2, 4, … seconds, turned off after 5 crashes in 10 minutes,
`leafpeek/host/plugins.py:37`, `:307-317`); what it writes is new:

- In the **plugin's log**, after whatever it wrote last: `LeafPeek: crashed: <why>`, where why is "stopped with exit
  code N" (or "ended by signal N" on the Mac), "read nothing for 10 seconds, so it was ended", "was too slow for its
  events", "could not start: <error>", or "failed: <error>"; then `LeafPeek: starting it again in N seconds`, or
  `LeafPeek: turned off after 5 crashes in 10 minutes`.
- The crash line is written after the reader thread has reached the end of the plugin's output, so the plugin's last
  lines come first, or after at most one second, whichever is sooner. The restart does not wait for the reader: a
  reader that never reaches the end (a child process still holding the pipe) does not delay it.
- **Never on the host's step** (review 2). Crashes are noticed on the host's step (`Host.step`,
  `leafpeek/host/host.py:100`, calls `Plugins.step`, which reaches `Running.crashed` at
  `leafpeek/host/plugins.py:287`, `:296`, `:302` and `:333`), which runs several times a second and must not wait up
  to a second for a reader. So `crashed` only hands the lines over: the crash line and the "starting it again" (or
  "turned off") line are written by that plugin's reader thread once it reaches the end of the output or its second
  is up, or by a short-lived thread when there is no reader. The step returns at once.
- In the **core's log**: the same, as a warning naming the plugin and where its log is (as `:317` does now, with the
  new path).
- Also written: `LeafPeek: started`, `LeafPeek: stopped (turned off by the player)`, `LeafPeek: ended (shut down)`,
  and `LeafPeek: ended forcibly; it did not end within 2 seconds`.
- What the player sees is unchanged: the plugin's `problem` in the view (`leafpeek/host/host.py:59`). The settings
  window's "Open logs" for that plugin then leads to the lines above.

### When a log cannot be written

The disk is full, the folder cannot be made or written, or (on Windows) the file cannot be renamed to begin a new one
because another program has it open. LeafPeek goes on: it says so once on standard error and once in the core's log
if that still works. When only the renaming failed, it keeps writing to the current file, trying the renaming again
at most once a minute, until the file reaches twice the largest size; past that ceiling it drops lines, with one line
saying so, until a renaming succeeds. Otherwise it drops the lines. A plugin's lines are still read and dropped, so
the plugin goes on too.

### "Open logs": what this part supplies

The settings window owns the button and the helper that shows a place on the computer (shared with Configure and View
screenshots). This part supplies one function, given which log (the core's, or a plugin's name), that answers either:

- **Core in the same program** (`leafpeek run`): the path of the current file (`<logs folder>/core.log` or
  `<logs folder>/plugins/<name>.log`), or of the logs folder when the file does not exist yet. The settings window
  shows it selected in Finder or Explorer (decision 1), so that its older parts are beside it.
- **Core somewhere else** (`leafpeek overlay`, or an overlay paired with a server): no path, and the text "The logs
  are on the computer that runs LeafPeek's core." for the settings window to show.

What the helper must do with that path, for the settings window's item: on the Mac `open -R <file>`; on Windows
`explorer /select,<file>` with the path passed so that spaces and commas in it survive, and Explorer's exit code
ignored (it is 1 even when it worked). None of this touches the game: it starts the system's file browser, which
design section 2 allows ("drawing its own windows … writing its own logs").

On a server (decision 6), a player is to see both their host's core log and their plugins' logs; how they see them is
the server item's.

### Documents

docs/plugins.md (where the logs are; the rule on what a log may keep, including that the player's own name may
appear; what LeafPeek writes into a plugin's log; `PYTHONUTF8`), docs/displays.md (`host-process` writes logs into its
folder and takes `--log-file-kb` and `--log-files-kept`; where `overlay.log` is), design section 12.5 ("keep each app's
log separately" becomes what is built), and the README's mention of where things are kept, if any.

## Acceptance criteria

Each is checked by a test unless it says QA.

1. **Core log file.** Starting a `Host` with a folder makes `<folder>/logs/core.log`, whose first line of that run
   contains `started`, LeafPeek's version, the Python version and the operating system. A warning logged through
   `logging.getLogger("leafpeek")` appears in it with a time matching `\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} [+-]\d{4}`.
   A test also shows the warning still reaches standard error. After `Host.stop` the handler is gone (a warning
   logged then is not in the file). A path under the home folder appears in the file as `~/…`.
2. **Start-up order.** A line logged before `Host.start` (for example a settings problem) is printed on standard
   error at once and is in `core.log` after the "started" line once the host starts.
3. **Plugin log file.** A test plugin that prints `hello` to standard error gives `<folder>/logs/plugins/<name>.log`
   with a line ending `| hello` and starting with the time format of criterion 1, after a `LeafPeek: started` line.
   `plugin-data/<name>/log.txt` is not created. A plugin that writes bytes that are not UTF-8, and a 10,000-character
   line, gives a log with replacement marks and a cut line, and goes on running.
4. **Size limit.** With `log_file_kb` set to 10 and `log_files_kept` to 2, writing 100 KB to the core's log and
   100 KB from a plugin leaves, for each log, exactly the current file, `.1` and `.2`, none larger than 10 KB plus one
   line.
5. **A loud plugin does not block.** A test plugin that writes 20 MB to standard error and then draws: its drawing
   arrives, its log stays within criterion 4's limits, and the host's step time is not held up by it (the test's step
   loop keeps running every 0.1 s).
6. **Crash.** A test plugin that prints a line and then raises an error at start: its log holds that line and the
   traceback, then `LeafPeek: crashed: stopped with exit code 1` and `LeafPeek: starting it again in 1 seconds`; the
   core's log holds a warning naming the plugin and its log's path. After 5 crashes in the test's clock, both logs say
   it was turned off. A plugin that starts a child process which keeps its standard error open and then crashes is
   started again on time (the restart does not wait for the reader). The host's step on which the crash is noticed
   returns within 0.1 s, even when the reader has not reached the end of the output (the crash line is not written on
   the step).
7. **Hang and forced end.** A test plugin that stops reading: its log says it read nothing for 10 seconds and was ended.
   A plugin that does not end within 2 seconds of goodbye: its log says it was ended forcibly.
8. **Repeated traceback.** A test plugin whose click handler raises the same error 50 times has one traceback in its
   log and a line with the count.
9. **Privacy.** A test runs the host with a sentinel seller name, shop title and chat line in the values and events it
   passes on (a pushed state, or generated pictures if the readers are used), with the bundled plugins running and with
   a test plugin that sends a drawing containing the sentinel in a wrong part; afterwards no file in the logs folder
   contains the sentinel. A search of `leafpeek/` finds no logging call or `print` to a log that formats a read value
   other than item and map names and the player's own name (checked in review against "What no log may keep").
10. **Unwritable logs.** With the logs folder made unwritable, the host starts, plugins run and draw, one message about
    it reaches standard error, and nothing raises.
11. **Ceiling.** With renaming made to fail (the test replaces it), lines keep arriving in the current file until it is
    twice `log_file_kb`; after that lines are dropped, with one line saying so, and nothing raises. When renaming works
    again, a new file is begun.
12. **Uncaught errors.** An error raised in a thread of the core reaches `core.log` with its traceback, in `leafpeek run`
    and in `leafpeek host-process`.
13. **The log's path.** The function gives `<logs folder>/core.log` and `<logs folder>/plugins/debugger.log` for a
    host in the same program (the folder when the file is missing), and no path with the text in Design for an overlay
    whose core is elsewhere.
14. **Hosted folder.** `leafpeek host-process FOLDER` writes `FOLDER/logs/core.log` and `FOLDER/logs/plugins/*.log`
    (the host-process tests); with `--log-file-kb 10 --log-files-kept 1` the limits of criterion 4 apply with one older
    file. A `setting` message for `log_file_kb` is refused there.
15. **Data folder.** With the configuration's `data_folder` naming another folder, the logs are in its `logs` folder.
16. **Settings.** `log_file_kb` and `log_files_kept` are read from `core.yaml` when the configuration part exists;
    until then the defaults in the table apply, and a test can set them.
17. **Documents** listed under Design say what is built. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and
    `tcw validate` pass.

## Risks

- **Error messages may carry read text** (the exception above). Scrubbing them would hide the clue they are for. If
  it is wanted later, the plugin side (`leafpeek/plugin.py:182`, `:192`) and the core's tracebacks would write only the
  error's kind and where it happened.
- **Paths in tracebacks** show where LeafPeek is installed, which often includes the computer's user name; Python
  writes them, so the `~` rule does not reach them. Not personal to other players, but worth a look before pasting a
  log in a public issue; the "Report issue" part could say so.
- **Windows keeps files that are open in another program from being renamed**, so a log that a player has open in an
  editor may grow up to twice its size, and then lose lines, until the editor lets go (covered in Design). Tested on
  the Mac by making renaming fail; on Windows only when a Windows computer is available.
- **Two LeafPeeks on one data folder at once** write to the same `core.log` from two processes; the lock is per
  process, so their lines may interleave and either may begin the new file. Rare (the engine already warns about a
  second LeafPeek), and it loses nothing worse than order.
- **A plugin that writes in a tight loop** costs the host a thread's reading time. Rotation keeps the disk safe; the
  plugin's own CPU is its own.
- **Another author's plugin can break the rule** on what a log may keep; LeafPeek can only state it, which is why the
  capability promises it for LeafPeek's own log and the bundled plugins only.

## Decisions (2026-12-08)

Decided by the owner, in chat, except where it says otherwise.

1. **Open logs locally: show the file in Finder or Explorer, or open it in the text editor?** Show the file, selected,
   in Finder or Explorer.
2. **Sizes: 1 MB a file and 3 older files per log?** Left to the orchestrator: kept as written (now the settings
   `log_file_kb` 1024 and `log_files_kept` 3).
3. **Error messages: keep them, or scrub them?** Keep them for now. They may be scrubbed in a later change if a
   message is found quoting another player's name or chat.
4. **The player's own character name in logs?** It may appear. This is allowed on purpose, not an oversight.
5. **`leafpeek overlay --web <address>` now, or leave the remote case?** It waits. The remote "Open logs" is noted on
   the server work (`2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`)
   instead of being built now.
6. **On a hosted server, should a player see their host's core log?** Yes: both their host's core log and their
   plugins' logs.
7. **`debug/` pictures:** the owner does not mind other players' names in them, so no privacy item for the debug
   folder. Whether it needs a size limit is taken up in the screenshots part.

Later, the configuration part's first review decided that the logs folder is not a setting (logs live in
`<data folder>/logs`), which replaces the "logs folder" setting this spec first proposed and that decision 2 had
kept.

## Changes after spec review 1

The first review (adversarial-spec-reviewer) said NOT DONE. The orchestrator's decisions on it, applied above:

- The log size settings are `local` core settings, named `log_file_kb` and `log_files_kept`, left out on a server,
  where the operator uses the defaults or `host-process` arguments; the logs folder is no longer a setting, and
  follows `data_folder` (finding 1, with the configuration review).
- Lines logged before the log file opens are held and written once it opens, and also go to standard error; the
  start-up order is written out, the same as in the configuration part (finding 2).
- A hard ceiling of twice the largest size when a file cannot be renamed (finding 3; criterion 11).
- One writer per log, with a lock; the crash line waits for the reader to reach the end of the output for at most one
  second, and a reader that never ends does not delay the restart (finding 4).
- The plugin library prints a repeated traceback once, then a count (finding 7).
- The core's handler is added in `Host.start` and removed in `Host.stop`; `run` and `host-process` install the
  catch-all for uncaught errors (finding 8).
- The capability promises the rule only for LeafPeek's own log and the bundled plugins' logs, plus a rule for plugin
  authors (finding 9).
- The home folder is written as `~`; standard error is read with a limit per line and decoded with
  `errors="replace"`; plugins start with `PYTHONUTF8=1`; `host-process` keeps echoing warnings to standard error;
  Explorer's quoting and exit code are stated for the shared helper.
- Narrowed or moved: `--web` and the web pages are dropped (the server item's, findings 5 and 6); `leafpeek logs` is
  dropped (QA opens the folder); the "open this place" helper belongs to the settings-window part, and this part
  supplies the path; ending plugin processes on Windows belongs to the Windows work.

## Changes after spec review 2

The second review said DONE apart from these, applied above:

- The crash line and the "starting it again" line are written by the plugin's reader thread (or a short-lived
  thread), never on the host's step (`leafpeek/host/host.py:100` reaches `crashed` at `leafpeek/host/plugins.py:287`,
  `:296`, `:302` and `:333`); criterion 6 checks that the step on which a crash is noticed is not held up (finding S2).
- The start-up order matches the configuration part: holding begins in `run` and `host-process` before the `Host` is
  made (`bridge.find` logs during `Host.__init__`, `leafpeek/host/plugins.py:67`), every problem and every line
  logged before the log opens is held, and held lines already on standard error are not printed there twice (note 1).
