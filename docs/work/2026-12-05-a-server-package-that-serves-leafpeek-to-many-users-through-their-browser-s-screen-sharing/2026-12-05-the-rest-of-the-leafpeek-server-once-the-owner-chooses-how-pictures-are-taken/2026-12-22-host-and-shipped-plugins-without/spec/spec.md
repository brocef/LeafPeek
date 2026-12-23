# Spec: host and shipped plugins without threads or programs

Written on 2026-12-22. It is child 2 of the official web app; "the parent" is `../../spec/spec.md`, "the findings" are `../../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`.

**What was tried first.** A throw-away prototype of this design (outside the repository) ran the real host with the three plugins in Pyodide 314.0.8, the Python that the browser will use, started by
Node on a Mac. Lines marked *(tried)* come from it. It shows that the design works, not that it is finished. A real browser was not used.

## Capability changes

| | Capability | What it says |
|---|---|---|
| new | `apps/drive-host` | As a developer, I can drive one player's host step by step from my own program, also where Python has no threads and cannot start programs. |
| changed | `host/isolation` | Gap added: a plugin that runs in the host's own Python and never returns stops the host too. |

Nothing changes for players: `leafpeek run` and `leafpeek host-process` keep their threads and programs.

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

| Call | What it does | Gives back, or raises |
|---|---|---|
| `start()` | Opens the core's log and the picture input. Reads no picture and starts no plugin. | Nothing. `RuntimeError` a second time. |
| `step()` | One step, in the order below. | Nothing. `view()` then has everything new. |
| `send(message)` | Checks a display's message and queues it, as today. | Nothing. `ValueError` for a wrong one, which is not queued. |
| `stop()` | Handles the messages still queued, lets each plugin save (`on_end`), closes the logs. | Nothing. |

- **The picture** goes in as today, through the input: `frames.submit(pixels)`, or `again=True` for the last one once more. `submit` raises `ValueError` for a picture it refuses, before anything has changed.
- **`begin()` keeps its meaning,** which is the end of the checking (`Host(checking=True)`). That is why the first call is not named "begin".
- `view()`, `page()` and `core_settings` stay as they are.

**One step, in this order:**

1. The next waiting picture is read, if there is one: at most one. With `PushInput(most_waiting=1)` it is always the newest. Without one, the input may say that pictures stopped (after 3 seconds, as today).
2. The queued messages, in the order they came.
3. The settings files, at most once a second, as today.
4. The engine's news for the notices and the log.
5. Each plugin in turn: its events, then the state, then its new drawing, which is checked at once.

**A message between two pictures** is only queued by `send`. The owner then calls `step()` without a new picture, and the answer is in `view()` when it returns: the plugins get the last values again with the new
time. An owner who does not step gets the answer with the next picture. This is today's behaviour, where a message wakes the host's thread for a step of its own.

**The rules for the owner:**

- Call `start`, `step` and `stop` from one thread. `send`, `submit` and `view` may come from any, as today.
- While no picture comes, step at least once a second. Otherwise the notice "no pictures", ages, and the restart of a crashed plugin come late.
- Between two calls nothing of the host runs. So that is the moment to save files (parent, section 9).

### 2. After an error

| What fails | What happens |
|---|---|
| Reading a picture | Logged once, and shown as a notice. The step goes on with point 2; the next picture is tried. |
| A message, while it is handled | Logged. The other messages are handled. |
| A plugin's function (`on`, `on_click`, `draw`…) | As today: the traceback once in its log, a failed `draw` as a red row. The plugin goes on. |
| The plugin itself: an error that would end its program | Its run is over and `on_end` is not called, as for a program that crashes. The next step shows the problem; it starts again after 1, 2, 4 and 8 seconds, and is off after 5 crashes in 10 minutes. |
| Anything else in a step | Logged as "the host failed". The next step works. |
| `step()` before `start()` or after `stop()`, or a second `start()` | `RuntimeError`. |
| `stop()` a second time | Nothing happens. |

Only what is not an `Exception`, such as Ctrl+C on a desktop, leaves `step()`.

### 3. Every thread, wait, program, signal and link on this path

The parent's table names some of these. This is the whole list, from the code, for `Host`, the engine, the bridge to the plugins, the plugin library, the logs, the settings and the three plugins.

| Where | Today | In a driven host |
|---|---|---|
| `host.py:204`, `_run` (426) | the host's thread; waits up to 0.1 s between steps | `step()` |
| `loop.py:137`, `_run` (319) | the engine's thread; waits 0.1 s after an error | `step()` takes one picture through the same code as `_run` |
| `inputs.py:264`, `PushInput.next` | waits up to 0.1 s for a picture | new `PushInput.poll()`: the picture that is there, or none; `next` uses the same code |
| `host.py:234`, `stop` | waits up to 5 s for the thread | no thread was started, so the wait is never reached |
| `host.py:256`, `_finish_report` | waits for a report being saved | no collector (section 6) |
| `loop.py:148` to `153`, `stop` | waits for the engine, for `Engine.on()` functions and for samples | nothing to wait for. `Engine.on()` still starts a thread: the owner uses `subscribe()` and `poll()` |
| `plugins.py:242`, `253` | starts the program and its four threads | the plugin is loaded and called (section 4) |
| `plugins.py:535`, `540`, `end` | looks every 0.02 s until the program ends; then up to 5 s more | the run is over when the call returns |
| `plugins.py:537`, `end_all`; `511` | ends the program's group with a signal; tells which signal ended it | nothing to end |
| `plugins.py:625` to `633`, `_say` | a thread waits for the program's last output, then writes the log's last lines | written at once: all output is in the log already |
| `plugins.py:671`, `turn` | a thread waits for the program to end | done at once |
| `plugins.py:648`, `finish` | waits for the thread of `_say` | there is none |
| `settings.py:573`, `File._save` | sleeps half a second, twice, when a file cannot be replaced | the same three tries without a pause |
| `settings.py:541`, `plugin.py:134` | `os.link`, to move a damaged file aside | section 7 |
| `plugin.py:250`, `Plugin.run` | reads standard input until it closes | the host calls `receive()` |
| `store.py`, SQLite's `busy_timeout` | waits up to 5 s while another program holds the file | unchanged: nobody else can hold it |
| `samples.py:54` | a thread writes a sample of letters | only in development mode (section 6) |

- **Locks stay.** With one thread nobody else holds one, so none waits.
- **The logs need no change.** They have no thread: each line is written and flushed at once, and `os.replace` works there *(tried)*.
- **Not on this path:** the stop signals and threads of `leafpeek host-process`, `leafpeek run`, the web server and the overlay.

### 4. Two ways to run a plugin

`Running` (on, off, crashes, restarts, events) stays the only one of its kind. It talks to a run through `_Process`. The second way is a subclass, `SamePython(_Process)`, also in `leafpeek/host/driven.py`.

- **Inherited, so the same code:** reading a drawing's line, the one place in which only the newest drawing waits, checking it, refusing it, hiding folders' names, and silencing.
- **Its own:** loading the plugin, handing it a message, and ending.
- **Why a subclass and not a common base class:** `tests/test_plugins.py` looks for these methods inside `_Process` by name and builds one without a program. A base class would change tests that must pass unchanged.
- **How much:** about 130 lines new, and about 135 added in the files there are *(tried)*. The existing tests of the bridge, the host, the settings, the logs and the plugins passed unchanged on the prototype *(tried, on a Mac only)*.

**Messages go through JSON in both ways,** also in the same Python. So the plugin can never change the host's values, nor the host's copy of a drawing afterwards; a tuple becomes a list in both; and what cannot be written as JSON ends the run in both.

| Step in a plugin's life | As a program | In the same Python |
|---|---|---|
| Loading | Python runs `main.py` | `runpy.run_path` runs the same file as `__main__`. `Plugin.run()` notices this, hands the plugin to the host and returns at once |
| A message | a line on standard input | `Plugin.receive()`, before `send` returns |
| A drawing | a line on standard output | the same line, written into memory; only the last of a step is checked |
| What it prints | standard error, read by a thread | goes to its log, line by line, under the same rules (2,000 letters, broken letters replaced) |
| Goodbye | `run()` calls the `on_end` functions | `Plugin.finish()`, taken out of `run()`, calls them; a second call does nothing |
| Turned on again, or after a crash | a new program | the file is run anew, so it begins with nothing remembered |
| How it ended, in the log | `stopped with exit code 1` | the same words: 1 for an error, or the number given to `sys.exit` |

**What can run this way:** a plugin whose command is `[python, <file>.py]` and whose file calls `Plugin.run()`. Any other gets "could not start" with the reason, and `leafpeek.plugin.Plugin` is needed. The host does not
choose which folders are safe: whoever gives `DrivenHost` a folder of plugins trusts them as their own code. The guide says so.

### 5. How three plugins in one Python stay apart

| Shared | What keeps them apart |
|---|---|
| **Module names** | Each main file has names of its own, and its module is not kept in `sys.modules`. The Market Analyzer's other files are imported by their full names (`leafpeek.plugins.market_analyzer.…`) and hold no data of a run. A plugin's folder is not on the import path, so two files `helper.py` cannot be mixed up: `import helper` fails with "could not start". |
| **`sys.stdout`, `sys.stderr`** | Replaced only while a plugin's code runs, and put back also after an error. While a line goes into the log, the real ones are back, so that a log which cannot be written is still reported. |
| **`sys.stdin`** | Empty while a plugin is loaded, so one that reads it does not hold up the host. |
| **Count of repeated errors** | One for each `Plugin`. Today `_errors` and `_web_errors` belong to the module (`plugin.py:357`), and two plugins would mix their counts. |
| **Errors** | Caught around every call into a plugin, `SystemExit` too. |
| **Open files and databases** | A program's are closed when it ends. Here the run is let go and Python's memory is cleaned (`gc.collect()`) after each end. Without that, a plugin that crashed inside a transaction found its own database locked at its next start; with it, not *(tried)*. |
| **Working folder** | Not changed, so it is the owner's and not the plugin's folder. The three plugins use only `data_folder`. The guide says so. |
| **Data folders, settings, logs** | One for each plugin, as today. |
| **LeafPeek's own log** | A warning by LeafPeek's code that a plugin calls goes to the plugin's log, as today, and to the core's log too. |

**Not kept apart,** and written in the guide: time and memory, an endless loop, and a plugin that changes LeafPeek itself. On a desktop, what another thread prints while a plugin runs goes to that plugin's log.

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
- **Where it does not exist,** `_move` first makes an empty file under the new name, in the mode that fails when the name is taken (`O_CREAT | O_EXCL`), and then renames the damaged file over that empty one. If the rename fails, the empty one is removed.
- **Why not "look, then rename",** as the parent has it: that needs the belief that no other program is there. This way holds without it, but for one gap: something written into the empty file in the moment before the rename would be lost.
- **No question about the system:** `_move` catches the `AttributeError`. `tests/test_os_boundary.py` refuses `sys.platform` and `hasattr(os, …)` outside `leafpeek/platform/`, and a change there would need the owner's review.
- All four kinds of damaged file were set aside in Pyodide: learned items, settings, the Market Analyzer's and the Progression Tracker's *(tried)*. `leafpeek/frames/cutting.py` uses `os.link` too, but only for cutting recordings.

### 8. The player's time zone

**Python in the browser knows it, also in summer and winter time** *(tried with New York, Kolkata, Tokyo and Berlin, under Node; a browser asks the same JavaScript `Date`)*. The logs, the settings' copies and the plugins need nothing more. Named
zones (`ZoneInfo`) need Pyodide's `tzdata`; only the overlay's `clock_text` can take one, so the reader does without it.

## Acceptance criteria

*Without threads* means: in the test, starting a thread or a program, `Thread.join`, a `Condition.wait` and `time.sleep` all raise, and `os.link` is gone.

| | What must hold |
|---|---|
| 1 | **Without threads,** a `DrivenHost` with the three shipped plugins goes through start, checking, `begin()`, pictures, a click, a typed text, a page of a table, a plugin turned off and on, a changed setting, a settings file that cannot be written, and stop. |
| 2 | **The same drawings (the parent's criterion 2).** Over one made-up sequence of at least 40 steps, with shops, gains, a death, messages and a changed setting, the three plugins give equal drawings and problems after each step, as programs and in the same Python. At the end their files hold the same. No `-journal` or `-wal` file is left between two steps in the same Python. |
| 3 | `on_end` runs exactly once when a plugin is turned off and when the host stops, and not after a crash: in both ways. |
| 4 | Every test that uses the fixture `start` of `tests/test_plugins.py` runs both ways, unless it carries a mark that says why it needs a program. At least the 17 that the prototype passed run both ways. |
| 5 | The order of section 1 holds, a click followed by `step()` without a picture shows in `view()`, and each row of section 2 behaves as written. |
| 6 | Each row of section 5 has a test with two plugins that would disturb each other without it. A plugin that crashes inside an SQLite transaction can write again at its next start. |
| 7 | With `os.link` gone, a damaged file goes to the first free name, a companion file with it, and a name that is taken at the last moment is not replaced. With it, today's tests pass unchanged. |
| 8 | No existing test's body changes, and they pass on the Mac and on the Windows PC. Nothing changes under `leafpeek/platform/`, and there is no new dependency. |
| 9 | By hand: criterion 1's walk in Pyodide under Node, with all four damaged files, and the comparison of criterion 2 over the kept pictures of the owner's data folder. The results are written in the implement round. |

## Risks

| Risk | What is done |
|---|---|
| **A new thread or wait on this path later** | Criterion 1's test fails. It cannot see a wait inside C code, such as `SimpleQueue.get()` on an empty queue; today's one call first looks that something is there. |
| **Fewer steps:** 2 to 3 a second instead of 10 | The plugins count time by the state's time, not by steps. A drawing with a running clock moves in half seconds. |
| **A long `on_end`** holds up `stop()`, with no limit of 2 seconds | The shipped ones write one small file. Child 9 decides when to save. |
| **Cost of JSON for three plugins in the browser** | Assumption: small beside reading. A step without a picture took 0.4 ms with nearly empty values *(tried)*. Child 4 measures the pace with real shops. |
| **Lines logged before `start()`** (a damaged settings file, say) reach the core's log only if the owner calls `early.hold()` before making the host, as `leafpeek run` does | The guide says so. Child 4 does it in the worker. |
