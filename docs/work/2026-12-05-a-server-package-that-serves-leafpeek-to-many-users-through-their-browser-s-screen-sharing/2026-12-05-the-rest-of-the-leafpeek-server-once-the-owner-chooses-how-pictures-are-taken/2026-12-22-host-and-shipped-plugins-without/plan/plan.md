# Plan: host and shipped plugins without threads or programs

The spec is `../spec/spec.md`; "C1" is its criterion 1. The tests pass after each step, and each step is one commit. After each: the named test files,
`python -m leafpeek check-rules leafpeek/` with the main tree's Python, and `tests/test_os_boundary.py`. Each new test is first seen failing.

Corrected on 2026-12-22 after `../spec/review-round-1.md`: the old step 5 is now steps 5 to 7, and step 4 has a test of its own.

**Order:** first the small changes to code that programs use (steps 1 to 4), each proven by today's tests, which stay as they are. Then the new way (5 to 9). The riskiest
part, running plugins in the host's Python, so stands on parts that are tested already.

## Steps

**1. The plugin library can end and be handed over.** `leafpeek/plugin.py`; new tests in `tests/test_plugins.py`.

- `_Errors` moves from the module into each `Plugin` (`_errors`, `_web_errors`), and `_safely` becomes its method.
- `Plugin.finish()` takes the end out of `run()`: the `on_end` functions, then both counts. A second call does nothing.
- A module variable `_take`, `None` unless a host is loading a plugin. When it is set, `run()` calls it with the plugin and returns.
- *Proof:* two plugins that fail alike each print their own traceback and count; `finish()` twice saves once (C3); `run()` hands over and reads no input. Unchanged:
  `test_plugins.py`, `test_web_panel.py`, `test_ui_parts_kit.py`, `test_market_page.py`, `test_progression_tracker.py`, `test_development.py`.

**2. A damaged file is moved aside without `os.link`.** `leafpeek/plugin.py` (`_move`); `tests/test_plugins.py`, `tests/test_settings.py`, `tests/test_items.py`,
`tests/test_market_analyzer.py`.

- As in the spec's section 7: catch only the look-up of `os.link`; make the new name with `O_CREAT | O_EXCL` and close it; `os.replace`; remove the empty file if that fails, and
  raise the rename's own error also when removing it fails too.
- *Proof (C7):* a fixture `no_link` (`monkeypatch.delattr(os, "link")`). With it: the first free name; a companion; a name taken between the look and the move; a rename
  that fails leaves the old file and no empty one. An `AttributeError` raised *inside* `os.link` is passed on. One test each for learned items, settings and the database. The tests
  that replace `os.link` stay as they are.

**3. The engine can take one picture without waiting.** `leafpeek/engine/inputs.py`, `leafpeek/engine/loop.py`; `tests/test_engine.py`.

- `PushInput._one(wait)` is the body of today's `next`. `next` calls it with 0.1 in its loop; `poll()` with no wait.
- `Engine._take(find)` is the body of `_run`'s loop, with its errors: `True` read, `False` failed, `None` nothing there. `_run` calls it with `next`, and waits after `False`.
- *Proof:* `poll()` gives a waiting picture, `None` without one, and "stream lost" after 3 seconds on a clock of the test's own; `_take` reports one error once, as `_run` does.
  Unchanged: `test_engine.py`, `test_subscriptions.py`, `test_parts_engine.py`.

**4. The bridge can use another kind of run.** `leafpeek/host/plugins.py`; `tests/test_plugins.py`.

- `_Process._prepare(…)`: what a run needs before its program starts, out of `__init__`.
- `_Process._their_line(chunk, cut)`: one line of the plugin's output into its log, out of `_read_errors`.
- `_Process.aside(work, name, daemon)`: does work on a thread and returns it. `Running._say` and `Running.turn` use it when they have a run. **Each says its kind of thread:** `daemon=True`
  for `_say`, as today, and `daemon=False` for `turn`, since Python waits for the second before it exits, and so the plugin is ended. For a player's click the second is a change: today that thread takes
  its kind from the host's, a daemon.
- `Running` and `Plugins` take `run`, a kind of run. `None` means `_Process`, looked up when a run starts, since `tests/test_host.py` replaces it there.
- *Proof (C3):* a small owner program sends a running `Host` the click that turns off a plugin that ignores its goodbye, and ends at once; the plugin is gone. It must fail with today's line. Unchanged:
  `test_plugins.py` with `-m timing -n 0` too, `test_host.py`, `test_host_process.py`, `test_host_process_server.py`, `test_ui_parts_host.py`, `test_logs.py`.

**5. A plugin is loaded in the host's own Python, and ends.** New: `leafpeek/host/driven.py` with `SamePython(_Process)`, and `tests/test_same_python.py`.

- Load: refuse any command but `[python, <file>.py]`, before `started()`; then `runpy.run_path(…, run_name="__main__")` with `_take` set. `_take` is put back to what it was, also
  after an error; a second `run()` in one file is refused with an error. A file that never calls `run()` has stopped, and its log says why. Send `hello`.
- One method calls into the plugin: standard output and error go to its log and standard input is empty; `Exception` and `SystemExit` are caught; the traceback, or the text given to
  `sys.exit`, goes into its log; the run is marked as over with its number.
- What is printed: a binary file that keeps at most `LINE_BYTES` of an unfinished line and calls `_their_line`. `sys.stderr.buffer` works too, as the test plugin `talks` uses it.
- Ending: `running`, `stuck` (never), `how_it_ended`, `aside` (does the work at once, gives back nothing), `ask_to_end` (calls `finish()`), `end`. Every end of a run goes through one
  place: it writes the unfinished line, sets `output_ended`, and lets go of the plugin and the error. Then `end` calls `gc.collect()`.
- *Proof (C3, C6):* `on_end` after turning off, at the end and after a crash; the words and numbers of an end; names, `import helper`, standard input, the handover after an error and a second one, code after
  `run()`; a crash inside an SQLite transaction, and a file that fails inside one while it is loaded, can write again at the next start.

**6. Messages, output and drawings.** `leafpeek/host/driven.py`, `tests/test_same_python.py`.

- `send` and `send_state` pass a message through JSON. The plugin's `_out` is a text in memory, whose lines go to `_read_line`, cut at `LONGEST`. `send_state` then always checks the last drawing
  (`_check_once(last=True)`), whatever the limits say. `settled` is true.
- While a line goes into the log, the real standard output and error are back. A line that arrives on the same thread while a line of the same run is being written is dropped.
- Python's root logger gets the plugin's own level and handlers for each call, and the owner's back after it. A run begins with none, at the level of a new program.
- *Proof (C6):* one test for each row left of the spec's section 5; a plugin that changes a value it was given changes nothing for the next; two steps in a row that renew no limits both
  show their drawing; a log that cannot be written is reported on the real standard error, also by a plugin that uses `logging.basicConfig()`, within a time limit.
- The small plugins of steps 5 and 6 are written into the test's temporary folder.

**7. Both ways in one set of tests (C4).** `tests/test_plugins.py`, `pyproject.toml` (the mark).

- The fixture `start` gets two parameters, `program` and `same python`. The mark `needs_a_program("why")` leaves the second out, chosen in `pytest_generate_tests` so that nothing is
  reported as skipped; without a reason the run stops.
- It goes on the tests whose plugins read standard input themselves, start threads or programs, never return, or collect, and on those that look inside the program or its threads. A new test runs both ways
  unless somebody writes down why not.
- *Proof:* a test counts the tests that run both ways (17 or more) and compares the marked ones with a list of their names.

**8. The host is driven.** `leafpeek/host/driven.py` (`DrivenHost`), `leafpeek/host/host.py`; new `tests/test_driven_host.py`, `tests/like_a_browser.py` and
`tests/driven_walk.py`.

- `Host`: the last two lines of `start()` become `_begin_running()`; the guarded step of `_run` becomes `_one_step()`; the kind of run, and the `sleep` given to each settings
  `File`, come from attributes of the class.
- `DrivenHost`: `_begin_running()` opens the picture input; `step()`; the `RuntimeError`s, and a second `stop()` that does nothing; refuses `icons`, `collector`, `development`
  (`ValueError`), and any input but a `PushInput` (`TypeError`). It is not exported by `leafpeek/__init__.py`.
- `tests/like_a_browser.py`: the fixture `like_a_browser` makes `Thread.start`, `Thread.join`, `Condition.wait`, `time.sleep` and `subprocess.Popen` raise on the test's own thread, and removes `os.link`.
  **It writes down each refused call with its stack, and fails the test at its end if there was one.** Sleeps, threads and programs are noticed through what Python itself reports (an audit hook), since
  `settings.py` keeps `time.sleep` under a name of its own.
- The walk of C1 is a file of its own without pytest, `driven_walk.py`, so that Pyodide runs the same one by hand.
- *Proof:* C1 with that fixture: the three plugins run, each interaction changes what it should, and no log holds an unexpected error. The fixture is shown to catch an ordinary `Host.start()`, and a thread
  started inside a step, where the host catches the error. C5: one test for each row of sections 1 and 2, with generated pictures. Unchanged: `test_host.py`, `test_host_settings.py`, `test_settings.py`.

**9. The same drawings.** New `tests/test_same_drawings.py`, `tests/both_ways.py` (what the by-hand comparison uses too) and `tests/moved_clock/sitecustomize.py`.

- A made-up sequence of 40 steps or more, as C2 names it, built with the shops of `tests/test_market_analyzer.py`. No picture and no real name is in it.
- **When a program has answered:** each state is answered by one drawing, and so is each click once a state was given. After each step the test waits, on the run's own condition and for a limited time, until that
  many lines are read *and* the newest drawing is checked. `lines_read` alone is not enough: it counts a line before its check.
- **The wall clock moves with each step,** the same in both ways: the test writes the time to a small file before each step. For the programs, `sitecustomize.py` on `PYTHONPATH`, which Python loads at its start,
  reads it there; in the host's own Python the same names are replaced. One visit ends by time, and one that stays open is written again.
- *Proof (C2):* equal drawings and problems after each step; equal files at the end, the database as SQL text; no `-journal` or `-wal` between steps. The shop, the gains, the death, the click and what is
  saved are looked for by themselves. To see it fail, let the second way leave out one message that matters.

**10. Documents and records,** below, and the by-hand checks.

## Documentation Sync

| Document | Entry | What changes |
|---|---|---|
| `docs/displays.md`, "The host" | Public-Display-API | A part "Without threads": the four calls, the order of a step, the rules for the owner, `early.hold()`, what is left out, that a folder of plugins given to it is trusted, and that it is not used by a page yet. |
| `docs/plugins.md` | Public-Plugin-API | A short part "In the host's own Python": the same `main.py`; no files imported from beside it; the working folder; prints and `sys.exit`; code after `plugin.run()` runs at the start; no pickling of the main file's classes; what is not kept apart. `set_aside` where there is no `os.link`. |
| `docs/design.md`, 12.5 and 15 | Design-Decision | The decision with what was turned down: a common base class, "look, then rename", asking which system it is. `driven.py` in the package layout. A dated line in the review history. |
| `CONTRIBUTING.md` | Development-Workflow | The mark `needs_a_program`, in one line. |
| `docs/release-notes/upcoming/2026-12-22-host-and-shipped-plugins-without.md` | User-Visible | For developers: a host that is driven without threads. |
| `docs/capabilities/` | | New `apps/drive-host` (Partial: not used by a page yet); the gap in `host/isolation`. Then `tcw validate`. |

Looked at, and not fired: `README.md` (the names of the `leafpeek` package do not change), `examples/` and `examples/web_page.py` (nothing they use changes), `docs/compatibility.md` (no reader, system or way
of pictures changes; child 4), `docs/recordings.md`, `docs/items.md`, `docs/game-data.md`, `AGENTS.md`.

## Verification

- **Pyodide by hand (C9):** the walk of C1 under Node, with Pyodide 314.0.8 and its NumPy, OpenCV and PyYAML, in a temporary folder, with four damaged files and
  `TZ=America/New_York`. No standing test: the project has no such files until child 3.
- **Kept pictures by hand (C9):** the sequence test's comparison over the states that the engine reads from the kept pictures in the owner's data folder, which is only read.
  Counts and differences go into the implement round, no names and no pictures.
- **The full suite,** on the Mac and on the Windows PC, before the merge (the orchestrator).
- **What no test can show:** a wait inside C code on this path. The review reads each `get` and `acquire` in the changed files.

## Coverage

| Criterion | Step | Criterion | Step |
|---|---|---|---|
| 1 | 8 | 6 | 1, 5, 6 |
| 2 | 9 | 7 | 2 |
| 3 | 1, 4, 5 | 8 | each step; the full suite |
| 4 | 7 | 9 | 10 |
| 5 | 8 | | |

**Blockers:** none. Children 4 and 19 build on this one. **Review by a person:** not needed, as `leafpeek/platform/` and the dependencies stay as they are.
