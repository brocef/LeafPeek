# Plan: host and shipped plugins without threads or programs

The spec is `../spec/spec.md`; "C1" is its criterion 1. The tests pass after each step, and each step is one commit. After each: the named test files,
`.venv/bin/python -m leafpeek check-rules leafpeek/` with the main tree's Python, and `tests/test_os_boundary.py`. Each new test is first seen failing.

**Order:** first the small changes to code that programs use (steps 1 to 4), each proven by today's tests, which stay as they are. Then the new way (5 to 7). The riskiest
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

- As in the spec's section 7: catch the `AttributeError` of `os.link` itself, reserve the name with `O_CREAT | O_EXCL`, `os.replace`, and remove the reserved file if that fails.
- *Proof (C7):* a fixture `no_link` (`monkeypatch.delattr(os, "link")`). With it: the first free name; a companion; a name taken between the look and the move; a rename
  that fails leaves the old file and no empty one. One test each for learned items, settings and the database. The tests that replace `os.link` stay as they are.

**3. The engine can take one picture without waiting.** `leafpeek/engine/inputs.py`, `leafpeek/engine/loop.py`; `tests/test_engine.py`.

- `PushInput._one(wait)` is the body of today's `next`. `next` calls it with 0.1 in its loop; `poll()` with no wait.
- `Engine._take(find)` is the body of `_run`'s loop, with its errors: `True` read, `False` failed, `None` nothing there. `_run` calls it with `next`, and waits after `False`.
- *Proof:* `poll()` gives a waiting picture, `None` without one, and "stream lost" after 3 seconds on a clock of the test's own; `_take` reports one error once, as `_run` does.
  Unchanged: `test_engine.py`, `test_subscriptions.py`, `test_parts_engine.py`.

**4. The bridge can use another kind of run.** `leafpeek/host/plugins.py`. No behaviour changes, so no new test: today's prove it.

- `_Process._prepare(…)`: what a run needs before its program starts, out of `__init__`.
- `_Process._their_line(chunk, cut)`: one line of the plugin's output into its log, out of `_read_errors`.
- `_Process.aside(work, name)`: does work on a thread and returns it. `Running._say` and `Running.turn` use it when they have a run.
- `Running` and `Plugins` take `run`, a kind of run. `None` means `_Process`, looked up when a run starts, since `tests/test_host.py` replaces it there.
- *Proof, unchanged:* `test_plugins.py` with `-m timing -n 0` too, `test_host.py`, `test_host_process.py`, `test_host_process_server.py`, `test_ui_parts_host.py`, `test_logs.py`.

**5. A plugin runs in the host's own Python.** New: `leafpeek/host/driven.py` with `SamePython(_Process)`. `tests/test_plugins.py`, `pyproject.toml` (the mark), new
`tests/test_same_python.py`.

- Load: refuse any command but `[python, <file>.py]`; call `started()`; `runpy.run_path(…, run_name="__main__")` with `_take` set and an empty `sys.stdin`; refuse a file that
  handed no plugin over; send `hello`.
- One method calls into the plugin: output replaced, `Exception` and `SystemExit` caught, the traceback into its log, the run marked as over with its number.
- `send` and `send_state` pass a message through JSON. The plugin's `_out` is a text in memory, whose lines go to `_read_line`, cut at `LONGEST`. `send_state` then checks once.
- `running`, `stuck` (never), `how_it_ended`, `aside` (does the work at once), `ask_to_end` (calls `finish()`), `end` (lets the plugin go, then `gc.collect()`).
- What is printed: a binary file that keeps at most `LINE_BYTES` of an unfinished line and calls `_their_line`, with the real `sys.stderr` back meanwhile. `sys.stderr.buffer`
  works too, as the test plugin `talks` uses it.
- **Both ways in one set of tests (C4):** the fixture `start` gets two parameters, `program` and `same python`. The mark `needs_a_program("why")` leaves the second out, chosen in
  `pytest_generate_tests` so that nothing is reported as skipped; without a reason the run stops. It goes on the tests whose plugins read standard input themselves, start
  threads or programs, never return, or collect. A new test runs both ways unless somebody writes down why not.
- *Proof in `test_same_python.py` (C3, C6):* one test for each row of the spec's section 5; `on_end` after turning off, at the end and after a crash, both ways; a plugin that
  changes a value it was given changes nothing for the next; a log that cannot be written is reported on the real standard error. Its small plugins are written into the
  test's temporary folder.

**6. The host is driven.** `leafpeek/host/driven.py` (`DrivenHost`), `leafpeek/host/host.py`, `leafpeek/__init__.py` (exported as `leafpeek.DrivenHost`); new
`tests/test_driven_host.py` and `tests/like_a_browser.py`.

- `Host`: the last two lines of `start()` become `_begin_running()`; the guarded step of `_run` becomes `_one_step()`; the kind of run, and the `sleep` given to each settings
  `File`, come from attributes of the class.
- `DrivenHost`: `_begin_running()` opens the picture input; `step()`; the `RuntimeError`s, and a second `stop()` that does nothing; refuses `icons`, `collector`, `development`
  (`ValueError`), and any input but a `PushInput` (`TypeError`).
- `tests/like_a_browser.py`: the fixture `like_a_browser` makes `Thread.start`, `Thread.join`, `Condition.wait`, `time.sleep` and `subprocess.Popen` raise, and removes `os.link`.
- *Proof:* C1 with that fixture; it is also shown to catch an ordinary `Host`, whose `start()` must fail under it. C5: one test for each row of sections 1 and 2, with
  generated pictures. Unchanged: `test_host.py`, `test_host_settings.py`, `test_settings.py`.

**7. The same drawings.** New `tests/test_same_drawings.py` and `tests/still_clock/sitecustomize.py`.

- A made-up sequence of 40 steps or more, as C2 names it, built with the shops of `tests/test_market_analyzer.py`. No picture and no real name is in it.
- After each step the test waits, on the run's own condition, until the program has answered every message (`lines_read`), so nothing depends on speed.
- The wall clock stands still in both ways: for the programs through `sitecustomize.py` on `PYTHONPATH`, which Python loads at its start; for the host's own Python by replacing the same two names.
- *Proof (C2):* equal drawings and problems after each step; equal files at the end, the database as SQL text; no `-journal` or `-wal` between steps. To see it fail, let the
  second way leave out one message.

**8. Documents and records,** below, and the by-hand checks.

## Documentation Sync

| Document | Entry | What changes |
|---|---|---|
| `docs/displays.md`, "The host" | Public-Display-API | A part "Without threads": the four calls, the order of a step, the rules for the owner, `early.hold()`, what is left out, and that a folder of plugins given to it is trusted. |
| `docs/plugins.md` | Public-Plugin-API | A short part "In the host's own Python": the same `main.py`; no files imported from beside it; the working folder; prints and `sys.exit`; code after `plugin.run()` runs at the start. `set_aside` where there is no `os.link`. |
| `docs/design.md`, 12.5 and 15 | Design-Decision | The decision with what was turned down: a common base class, "look, then rename", asking which system it is. `driven.py` in the package layout. |
| `README.md`, "Using LeafPeek from Python" | Public-Engine-API | `DrivenHost` where `Host` is named, with a link to `docs/displays.md`. |
| `CONTRIBUTING.md` | Development-Workflow | The mark `needs_a_program`, in one line. |
| `docs/release-notes/upcoming/2026-12-22-host-and-shipped-plugins-without.md` | User-Visible | For developers: a host that is driven without threads. |
| `docs/capabilities/` | | New `apps/drive-host`; the gap in `host/isolation`. Then `tcw validate`. |

Looked at, and not fired: `examples/` and `examples/web_page.py` (nothing they use changes), `docs/compatibility.md` (no reader, system or way of pictures changes; child 4),
`docs/recordings.md`, `docs/items.md`, `docs/game-data.md`, `AGENTS.md`.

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
| 1 | 6 | 6 | 1, 5 |
| 2 | 7 | 7 | 2 |
| 3 | 1, 5 | 8 | each step; the full suite |
| 4 | 5 | 9 | 8 |
| 5 | 6 | | |

**Blockers:** none. Children 4 and 19 build on this one. **Review by a person:** not needed, as `leafpeek/platform/` and the dependencies stay as they are.
