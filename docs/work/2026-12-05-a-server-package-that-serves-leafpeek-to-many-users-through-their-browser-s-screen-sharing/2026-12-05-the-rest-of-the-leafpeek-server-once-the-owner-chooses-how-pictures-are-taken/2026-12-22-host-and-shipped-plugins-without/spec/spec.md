# Spec: host and shipped plugins without threads or programs

Written on 2026-12-22. It is child 2 of the official web app; "the parent" is `../../spec/spec.md`, "the findings" are `../../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`.

**What was tried first.** A throw-away prototype of this design (outside the repository) ran the real host with the three plugins in Pyodide 314.0.8, the Python that the browser will use, started by
Node on a Mac. Lines marked *(tried)* come from it. It shows that the design works, not that it is finished. A real browser was not used.

**Corrected on the same day** after a review by three readers: `review-round-1.md` says what was accepted, narrowed and rejected.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new, partial | `apps/drive-host` | As a developer, I can drive one player's host step by step from my own program, also where Python has no threads and cannot start programs. Gap: no page uses it yet, so its names may still change. |
| changed | `host/isolation` | Gap added: a plugin that runs in the host's own Python and never returns stops the host too. |

`leafpeek run` and `leafpeek host-process` keep their threads and programs. One thing changes for players: a plugin that does not end when asked, and was turned off just before LeafPeek stops,
is now ended too (section 4). No capability record says otherwise today.

## Problem

- **Python in a browser starts no thread and no program** (`can't start new thread`; `emscripten does not support processes`) *(tried)*.
- **A wait is worse than an error there:** `Event.wait`, `Condition.wait` and `time.sleep` work, and hold up the whole reader while they last *(tried)*. So each wait must be found; none will report itself.
- Today the host has a thread (`leafpeek/host/host.py:138`), the engine has one (`leafpeek/engine/loop.py:116`), and each plugin is a program with four (`leafpeek/host/plugins.py:253`).

## Goals

1. A program drives the host with four calls. None starts a thread or a program, and none waits.
2. The three shipped plugins run in the host's own Python, and draw and save the same as programs do.
3. One set of tests holds both ways of running a plugin together.

## Non-goals

The browser's worker and its messages (child 4); saving in the browser (child 9); a player's own plugins in their closed frame (child 19); ending a plugin that never returns (child 7); making anything faster.

## Design

### 1. The four calls

`DrivenHost` in `leafpeek/host/driven.py` is a `Host` whose owner does the stepping. It keeps `Host`'s names, so a program that knows one knows the other; only `step` is new.
It is imported from there, and is not one of the names of the `leafpeek` package: its first user, child 4, has not tried it yet.

| Call | What it does | Gives back, or raises |
|---|---|---|
| `start()` | Opens the core's log and the picture input. Reads no picture and starts no plugin. | Nothing. `RuntimeError` a second time, and after `stop()`. |
| `step()` | One step, in the order below. | Nothing. `view()` then has everything new. |
| `send(message)` | Checks a display's message and queues it, as today. | Nothing. `ValueError` for a wrong one, which is not queued. |
| `stop()` | Handles the messages still queued, lets each plugin save (`on_end`), closes the logs. | Nothing. Allowed before `start()`. |

- **The picture** goes in as today, through the input: `frames.submit(pixels)`, or `again=True` for the last one once more. `submit` raises `ValueError` for a picture it refuses, before anything has changed.
- **`begin()` keeps its meaning,** which is the end of the checking (`Host(checking=True)`). That is why the first call is not named "begin".
- `view()`, `page()` and `core_settings` stay as they are.
- **After `stop()`,** as with `Host` today: `send` and `submit` still check what they get, and take it, but nothing handles it. A picture that still waits at `stop()` is not read.

**One step, in this order:**

1. The next waiting picture is read, if there is one: at most one. With `PushInput(most_waiting=1)` it is always the newest. Without one, the input may say that pictures stopped (after 3 seconds, as today).
2. The queued messages, in the order they came.
3. The settings files, at most once a second, as today.
4. The engine's news for the notices and the log.
5. Each plugin in turn: its events, then the state, then its new drawing, which is checked at once.

**A message between two pictures** is only queued by `send`. The owner then calls `step()` without a new picture, and the answer is in `view()` when it returns: the plugins get the last values again with the new
time. An owner who does not step gets the answer with the next picture.

Today a message wakes the host's thread for a step of its own, while the engine's thread goes on reading. Here one thread does both, so a message waits until a picture that is being read, or that waits for
this step, is done.

**What a plugin gets when it starts:**

- A plugin is started at point 5 of a step. A click, a text or a page for a plugin that has not started yet is lost, as today: also in the same step as the message that turns it on, and right after
  `begin()`. The owner steps once in between.
- After `begin()`, a plugin's first events are those of the first picture read in a *later* step. The picture read in the same step it sees only in the state, since point 1 comes before point 2.
- Without the checking, a plugin that is on gets every event from the first picture on, as today.

**The rules for the owner:**

- Call `start`, `step` and `stop` from one thread. `send`, `submit` and `view` may come from any, as today.
- Hand over a picture just before the step that should read it, so that a click does not wait for a picture that nobody asked for yet.
- While no picture comes, step at least once a second. Otherwise the notice "no pictures", ages, and the restart of a crashed plugin come late.
- Between two calls nothing of the host runs. So that is the moment to save files (parent, section 9).

### 2. After an error

| What fails | What happens |
|---|---|
| Reading a picture | Logged once, and shown as a notice. The step goes on with point 2. That picture is not tried again; the next one is. |
| A message, while it is handled | Logged, and not tried again. The other messages are handled. |
| A plugin's function (`on`, `on_click`, `draw`…) | As today: the traceback once in its log, a failed `draw` as a red row. The plugin goes on. |
| The plugin itself: an error that would end its program | Its run is over and `on_end` is not called, as for a program that crashes. The next step shows the problem; it starts again after 1, 2, 4 and 8 seconds, and is off after 5 crashes in 10 minutes. |
| Anything else in a step | Logged as "the host failed". The next step is tried. What the failed step had not come to yet (later settings files, notices, plugins) is done then; what it was in the middle of is not done again. |
| `step()` before `start()` or after `stop()`; `start()` a second time or after `stop()` | `RuntimeError`. |
| `stop()` a second time | Nothing happens. |

Only what is not an `Exception`, such as Ctrl+C on a desktop, leaves `step()`. The next step is tried then too. When it comes in a plugin's code during `stop()`, it is raised at the end: every plugin has
saved by then, and the logs are closed.

### 3. Every thread, wait, program, signal and link on this path

The parent's table names some of these. This is the whole list, from the code, for `Host`, the engine, the bridge to the plugins, the plugin library, the logs, the settings and the three plugins.

| Where | Today | In a driven host |
|---|---|---|
| `host.py:204`, `_run` (426) | the host's thread; waits up to 0.1 s between steps | `step()` |
| `loop.py:137`, `_run` (319) | the engine's thread; waits 0.1 s after an error | `step()` takes one picture through the same code as `_run` |
| `inputs.py:262` and `264`, `PushInput.next` | asks `stopped.wait(0.0)`, then waits up to 0.1 s for a picture | new `PushInput.poll()`: the picture that is there, or none; `next` uses the same code |
| `loop.py:139`, `Engine.wait` | waits for the engine's thread to end | not called: it is for a program that reads a recording |
| `host.py:234`, `stop` | waits up to 5 s for the thread | no thread was started, so the wait is never reached |
| `host.py:256`, `_finish_report` | waits for a report being saved | no collector (section 6) |
| `loop.py:148` to `153`, `stop` | waits for the engine, for `Engine.on()` functions and for samples | nothing to wait for. `Engine.on()` still starts a thread: the owner uses `subscribe()` and `poll()` |
| `plugins.py:242`, `253` | starts the program and its four threads | the plugin is loaded and called (section 4) |
| `plugins.py:535`, `540`, `end` | looks every 0.02 s until the program ends; then up to 5 s more | the run is over when the call returns |
| `plugins.py:537`, `end_all`; `511` | ends the program's group with a signal; tells which signal ended it | nothing to end |
| `plugins.py:625` to `633`, `_say` | a thread (one that Python does not wait for at its end) waits for the program's last output, then writes the log's last lines | written at once: all output is in the log already |
| `plugins.py:671`, `turn` | a thread waits for the program to end. After a player's click it is one that Python does not wait for (section 4) | done at once |
| `plugins.py:648`, `finish` | waits for the thread of `_say` | there is none |
| `settings.py:573`, `File._save` | sleeps half a second, twice, when a file cannot be replaced | the same three tries without a pause |
| `settings.py:541`, `plugin.py:134` | `os.link`, to move a damaged file aside | section 7 |
| `plugin.py:250`, `Plugin.run` | reads standard input until it closes | the host calls `receive()` |
| `store.py`, SQLite's `busy_timeout` | waits up to 5 s while another program holds the file | unchanged: nobody else can hold it |
| `samples.py:54` | a thread writes a sample of letters | only in development mode (section 6) |

- **Locks stay.** `submit`, `send` and `view` may come from other threads, which then hold one for a moment, as today: a step can wait for that moment, and for no longer, since nothing waits while it holds one.
- **One thread could wait for itself,** for ever, at one place: the lock around a line of a plugin's output (`plugins.py:491`). If the log cannot be written, that is said through Python's logging, and a
  plugin that sends the logging to its own output brings the line back to the same lock. So a line that arrives while a line of the same run is being written is dropped, on the same thread. The failure
  itself is on the real standard error by then.
- **The logs need no change.** They have no thread: each line is written and flushed at once, and `os.replace` works there *(tried)*.
- **Not on this path:** the stop signals and threads of `leafpeek host-process`, `leafpeek run`, the web server and the overlay.

### 4. Two ways to run a plugin

`Running` (on, off, crashes, restarts, events) stays the only one of its kind. It talks to a run through `_Process`. The second way is a subclass, `SamePython(_Process)`, also in `leafpeek/host/driven.py`.

- **Inherited, so the same code:** reading a drawing's line, the one place in which only the newest drawing waits, checking it, refusing it, hiding folders' names, and silencing.
- **Its own:** loading the plugin, handing it a message, and ending.
- **Why a subclass and not a common base class:** `tests/test_plugins.py` looks for these methods inside `_Process` by name and builds one without a program. A base class would change tests that must pass unchanged.
- **How much:** about 130 lines new, and about 135 added in the files there are *(tried)*. The existing tests of the bridge, the host, the settings, the logs and the plugins passed unchanged on the prototype *(tried, on a Mac only)*.
- **The desktop changes in one way** (found by the code review, 2026-12-22). A thread is of the kind of the one that starts it, unless told otherwise. A click is handled on the host's thread, a daemon, which
  Python does not wait for at its end. So today, a plugin that ignores its goodbye and is turned off just before LeafPeek stops goes on running. The thread that ends it is now one that Python waits for, and the plugin is gone.
  - **The price:** in that case alone LeafPeek takes 2 to 3 seconds to stop instead of 0 to 1, and at most about 8: 2 for the goodbye, 5 for the system to end it, 1 for its last output.
  - Every other piece of work aside keeps its kind of thread.

**What the inherited parts mean here:**

- **The limits on checking** (two drawings between two renewals) do not hold back the last drawing of a step: it is always checked, also in a step that renews nothing. A click's drawing is replaced by the
  state's in the same step and is not checked.
- **`output_ended` is set at every end of a run,** also when its file fails while it is loaded. By then all its output is in its log.
- **`aside` does the work at once** and gives back nothing, so nothing is joined later. **`settled` is always true:** between two calls nothing of the run goes on.

**Messages go through JSON in both ways,** also in the same Python. So the plugin can never change the host's values, nor the host's copy of a drawing afterwards; a tuple becomes a list in both; and what cannot be written as JSON ends the run in both.

| Step in a plugin's life | As a program | In the same Python |
|---|---|---|
| Loading | Python runs `main.py` | `runpy.run_path` runs the same file as `__main__`. `Plugin.run()` notices this, hands the plugin to the host and returns at once. A second `run()` in one file is refused with an error, which ends the run |
| Code after `plugin.run()` | runs at the end, after `on_end` | **runs at the start,** when the file is loaded. A file that closes something there closes it too early: `on_end` is the place for it. This limit stays |
| A message | a line on standard input | `Plugin.receive()`, before `send` returns |
| A drawing | a line on standard output | the same line, written into memory; only the last of a step is checked |
| What it prints | standard error, read by a thread | goes to its log, line by line, under the same rules (2,000 letters, broken letters replaced). Also what it prints to `sys.stdout` before `run()`, which a program's host refuses as an unreadable drawing |
| Goodbye | `run()` calls the `on_end` functions | `Plugin.finish()`, taken out of `run()`, calls them; a second call does nothing |
| Turned on again, or after a crash | a new program | the file is run anew, so it begins with nothing remembered |
| How it ended, in the log | `stopped with exit code 1` | the same words: 1 for an error, or the number as it was given to `sys.exit`, where a system may keep only a part of a program's (-1 is 255 on a Mac). A text given to `sys.exit` is written to the log first, as Python does |
| `sys.exit(plugin.run())` | the exit comes when the plugin is over | the exit comes while the file is loaded, right after the handover. With 0 or nothing it only means "loaded"; any other ends the run |

**What can run this way:** a plugin whose command is `[python, <file>.py]` and whose file calls `Plugin.run()` of `leafpeek.plugin`. Any other command gets "could not start" with the reason, before anything of it
runs. A file that ends without calling `run()` has stopped, as its program would have, and its log says that `run()` was never called.

**Not possible this way,** one line each in the guide: pickling a class of the main file, since Python finds it by the name `__main__`, which is another file's by then. No shipped plugin does it.

**When a run ends or fails to load,** the host lets go of everything it holds of it: the plugin, its functions, its logging handlers, and the error with its traceback. Then it cleans Python's memory (section 5).

The host does not choose which folders are safe: whoever gives `DrivenHost` a folder of plugins trusts them as their own code. The guide says so.

### 5. How three plugins in one Python stay apart

| Shared | What keeps them apart |
|---|---|
| **Module names** | Each main file has names of its own, and its module is not kept in `sys.modules`. The Market Analyzer's other files are imported by their full names (`leafpeek.plugins.market_analyzer.…`) and hold no data of a run. A plugin's folder is not on the import path, so two files `helper.py` cannot be mixed up: with `import helper` the run stops with exit code 1, and its log names the missing module. |
| **`sys.stdout`, `sys.stderr`** | Replaced only while a plugin's code runs, and put back also after an error. While a line goes into the log, the real ones are back, so that a log which cannot be written is still reported. |
| **`sys.stdin`** | Empty while a plugin's code runs, so one that reads it does not hold up the host. |
| **Python's `logging`** | Each run has a level and handlers of its own for the root logger, which begin as in a new program. They are there, and the owner's are not, only while that plugin's code runs, and are dropped when its run ends. Otherwise the first plugin that calls `logging.basicConfig()` gets the lines of the others, and LeafPeek's; another one's level hides its lines; and `force=True` closes the owner's handlers. |
| **The handover** (`_take` in `leafpeek/plugin.py`) | Set only while a file is loaded, and put back to what it was, also after an error. |
| **Count of repeated errors** | One for each `Plugin`. Today `_errors` and `_web_errors` belong to the module (`plugin.py:357`), and two plugins would mix their counts. |
| **Errors** | Caught around every call into a plugin, `SystemExit` too. |
| **Open files and databases** | A program's are closed when it ends. Here the run is let go and Python's memory is cleaned (`gc.collect()`) after each end, also when its file fails while it is loaded. Without that, a plugin that crashed inside a transaction found its own database locked at its next start; with it, not *(tried)*. |
| **Working folder** | Not changed, so it is the owner's and not the plugin's folder. The three plugins use only `data_folder`. The guide says so. |
| **Data folders, settings, logs** | One for each plugin, as today. |
| **LeafPeek's own log** | A warning by LeafPeek's code that a plugin calls goes to the plugin's log, as today, and to the core's log too. |

**Not kept apart,** and written in the guide:

- Time and memory, and an endless loop.
- A plugin that changes LeafPeek itself or Python's own modules. One that hangs a reference on them keeps its data and its open files after its end; one that changes `sys.path` is on its own.
- What a plugin writes to `sys.__stderr__`: it goes past its log.
- On a desktop, what another thread prints or logs while a plugin's code runs: it goes to that plugin's log, or is not told by the owner's root handlers.
- `logging.config.dictConfig` and `fileConfig`, which close every handler there is, LeafPeek's logs too *(tried)*.

### 6. What is left out

| Left out | How the host behaves |
|---|---|
| **Item icons** (`icons`) | As a host without them today: names alone, no setting `item_icons`, the message `icons` is taken and passed over. |
| **Collecting and reports** (`collector`, `development`) | No Development plugin, no kept picture, no samples of letters. |
| **Debug pictures and recordings** | They belong to `leafpeek run`, not to the host. Their settings are `local` and do not exist here. |

- `DrivenHost` refuses `icons`, `collector` and `development` with `ValueError`: each starts threads. It takes no input but a `PushInput` (`TypeError`): the others wait for their pictures.
- **Learning items has no thread,** unlike what this item's brief assumed. It happens inside `Engine.process()`, so it works in both. With `browser=True` no picture is learned from; names from gain messages are kept in `items/seen.json`, as today.

### 7. Moving a damaged file aside without `os.link`

**The parent's table is not quite right:** in Pyodide `os.link` does not fail, it does not exist *(tried)*. Calling it raises `AttributeError`, and every place that moves a damaged file catches `OSError` only.

- **Where `os.link` exists, nothing changes.** It makes the new name only if that is free, in one step, so another program's file is never replaced. On a disk without links (FAT) the move still fails and the file stays, as today.
- **Where it does not exist,** `_move` first makes an empty file under the new name, in the mode that fails when the name is taken (`O_CREAT | O_EXCL`), closes it, and then renames the damaged file over that empty one. If the rename fails, the empty one is removed, and the rename's own error is raised.
- **Why not "look, then rename":** a name that is taken in between is noticed here. That is all it is claimed to do. Another program that takes the empty file away, or writes into it, before the rename is not noticed.
  This way runs only where Python has no `os.link`, which is in a browser, and there no other program shares the files.
- **No question about the system:** `_move` catches the `AttributeError` of looking `os.link` up, and only that. An error raised by calling it is passed on. `tests/test_os_boundary.py` refuses `sys.platform` and `hasattr(os, …)` outside `leafpeek/platform/`, and a change there would need the owner's review.
- All four kinds of damaged file were set aside in Pyodide: learned items, settings, the Market Analyzer's and the Progression Tracker's *(tried)*. `leafpeek/frames/cutting.py` uses `os.link` too, but only for cutting recordings.

### 8. The player's time zone

**Python in the browser knows it, also in summer and winter time** *(tried with New York, Kolkata, Tokyo and Berlin, under Node; a browser asks the same JavaScript `Date`)*. The logs, the settings' copies and the plugins need nothing more. Named
zones (`ZoneInfo`) need Pyodide's `tzdata`; only the overlay's `clock_text` can take one, so the reader does without it.

## Acceptance criteria

*Without threads* means: in the test, starting a thread or a program, `Thread.join`, a `Condition.wait` and `time.sleep` all raise, and `os.link` is gone. The host catches most errors and logs them, so raising is not enough:
each refused call is also written down with where it came from, and fails the test at its end.

| | What must hold |
|---|---|
| 1 | **Without threads,** a `DrivenHost` with the three shipped plugins goes through start, checking, `begin()`, pictures, a click, a typed text, a page of a table, a plugin turned off and on, a changed setting, a settings file that cannot be written, and stop. All three plugins run, each of these changes what it should, and no log holds an unexpected error. The means of the test is shown to catch a thread that is started inside a step. |
| 2 | **The same drawings (the parent's criterion 2).** Over one made-up sequence of at least 40 steps, with shops, gains, a death, messages and a changed setting, the three plugins give equal drawings and problems after each step, as programs and in the same Python. The wall clock moves with each step, the same in both, so that one visit to a shop ends by time and one that stays open is written again. The shop, the gains, the death, the click and what is saved are also looked for by themselves, since two empty drawings are equal too. At the end their files hold the same. No `-journal` or `-wal` file is left between two steps in the same Python. |
| 3 | `on_end` runs exactly once when a plugin is turned off and when the host stops, and not after a crash: in both ways. On the desktop, a plugin that a click turned off just before the program ends is still ended. |
| 4 | Every test that uses the fixture `start` of `tests/test_plugins.py` runs both ways, unless it carries a mark that says why it needs a program. A test holds the number that run both ways at 17 or more, and the list of the marked ones as it was reviewed. |
| 5 | The order of section 1 holds, a click followed by `step()` without a picture shows in `view()`, what a plugin gets when it starts is as section 1 says, and each row of section 2 behaves as written. |
| 6 | Each row of section 5 has a test with two plugins that would disturb each other without it. A plugin that crashes inside an SQLite transaction, or whose file fails inside one while it is loaded, can write again at its next start. |
| 7 | With `os.link` gone, a damaged file goes to the first free name, a companion file with it, and a name that is taken at the last moment is not replaced. With it, today's tests pass unchanged. |
| 8 | No existing test's body changes, and they pass on the Mac and on the Windows PC. Nothing changes under `leafpeek/platform/`, and there is no new dependency. |
| 9 | By hand: criterion 1's walk in Pyodide under Node, with all four damaged files, and the comparison of criterion 2 over the kept pictures of the owner's data folder. The results are written in the implement round. |

## Risks

| Risk | What is done |
|---|---|
| **A new thread or wait on this path later** | Criterion 1's test fails, also when the host catches the error. It cannot see a wait inside C code, such as `SimpleQueue.get()` on an empty queue; today's one call first looks that something is there. |
| **Fewer steps:** 2 to 3 a second instead of 10 | The plugins count time and not steps: the Progression Tracker by the state's time, the Market Analyzer by the wall clock (`time.time`). A drawing with a running clock moves in half seconds. |
| **A long `on_end`** holds up `stop()`, with no limit of 2 seconds | The shipped ones write one small file. Child 9 decides when to save. |
| **Cost of JSON for three plugins in the browser** | Assumption: small beside reading. A step without a picture took 0.4 ms with nearly empty values *(tried)*. Child 4 measures the pace with real shops. |
| **Lines logged before `start()`** (a damaged settings file, say) reach the core's log only if the owner calls `early.hold()` before making the host, as `leafpeek run` does | The guide says so. Child 4 does it in the worker. |
