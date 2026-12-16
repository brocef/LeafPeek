# Plan: `leafpeek run` shows the web page by default, and draws the overlay only with `--overlay`

Work item: `leafpeek.work/2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay`.
Written 2026-12-16 at the plan stage, from the spec as accepted (comment 20261216T183840Z). "Criterion N" means the spec's
acceptance criterion N. "Decision N" means the spec's design decision N; "Plan decision N" means one made here.

## Summary

- Steps 1 and 2 add what the new default needs, while `leafpeek run` still behaves exactly as today:
  - Step 1: the page's server can be bound to its port before anything else starts.
  - Step 2: `play()` can run without the overlay.
- Step 3 flips the command: `--overlay`, `--port`, a hidden `--page`, and a one-line message for a port in use. This is the
  change a player sees, so it comes after what it depends on exists and is tested.
- Step 4 rewrites the capability records. Step 5 is the documentation block. Step 6 runs every check.
- The tests pass after each step.

## Plan decisions

Each was open after the spec. The owner asked for autonomous work, so each is settled here with its reason.

### Plan decision 1: `play()` keeps the overlay by default; `leafpeek run` passes `overlay=False`

- `play(record=False, started=..., font_set=None, overlay=True)`. Only the command (`_run`) passes `overlay=args.overlay`.
- **Why:**
  - `examples/web_page.py` calls `play(started=serve)` and must still draw the overlay (criterion 12). With this default it
    needs no change.
  - The existing tests that call `run.play()` and expect an overlay (`tests/test_run.py`, `tests/test_settings_window_tools.py`)
    keep working unchanged, which keeps this item's difference small while other items are merging.
  - `play()` is not one of the names the `leafpeek` package exports, so its default is not a player-facing choice.

### Plan decision 2: `play()` does not serve the page itself; `_run` does, through `started`

- The page is served by the `started` callback, as `--page` does today. `play()` stays a function that runs the host and,
  optionally, the overlay.
- **Why:** the example already passes `serve` as `started`. If `play()` also served, the example would bind port 8770 twice.

### Plan decision 3: the port is taken before anything starts

- `_run` binds the page's port first, before `play()` builds the host. If binding fails, `_run` prints one line and returns 1.
  No plugin is started, so none can be left running (criterion 11).
- The server starts answering only once the host has started, through `started`.
- **Why:** the spec leaves before-or-after to the plan. Before is simpler to reason about: nothing to stop, and the
  "Running with …" line is never printed for a run that then fails.
- To allow this, `leafpeek/host/web_page.py` splits `serve` into `listen(port)` and `start(server, host)`. `serve(host, port)`
  stays, does both, and behaves as today, so `leafpeek browser-app` and the example need no change.

### Plan decision 4: on Windows the page's port is bound exclusively

- The standard library's `HTTPServer` sets `SO_REUSEADDR` (`allow_reuse_address = True`). On Windows that option lets a second
  program bind a port another program is already listening on, so a second `leafpeek run` would start without error and the
  two would share the port. Criterion 11 would then fail on Windows only.
- So the page's server sets `allow_reuse_address = False` on Windows and sets `socket.SO_EXCLUSIVEADDRUSE` before binding. On
  the Mac it keeps today's behaviour: there `SO_REUSEADDR` only allows reusing a port left in the closing state by an earlier
  run, which is wanted.
- This also reaches `leafpeek browser-app` on Windows, which uses the same `serve`: a second one now fails with an error
  instead of sharing the port. That is a fix, not a change in what it does when it works, so criterion 13 still holds.
- **Corrected at implement (round 1):** the choice cannot be made with `sys.platform` in `web_page.py`, because
  `tests/test_os_boundary.py` allows no system-specific code outside `leafpeek/platform/`. It is two functions there,
  `platform.reuse_closing_ports()` and `platform.bind_alone(sock)`, which `_PageServer` calls. So step 1 also changes
  `leafpeek/platform/__init__.py`.
- **Why here and not in `QuietServer`:** `QuietServer` is also `leafpeek browser-share`'s server, which this item does not
  touch.

### Plan decision 5: the loop without the overlay waits a tenth of a second between steps with `time.sleep`

- Without the overlay, the main thread runs `while not until(): between_steps()`, where `until` is the same condition the
  overlay's loop uses today minus `screen.shut_down`, and `between_steps` waits `STEP = 0.1` seconds (the overlay's own rate,
  `overlay.py:265`).
- **Why not something the stop handler can end early:** the spec asks for that only "if the platform allows it without a
  lock". A plain `time.sleep` already gives it on the Mac (a signal interrupts the sleep and the handler runs at once; the
  sleep then finishes its tenth of a second). On Windows Ctrl+C also interrupts it. A wake-up pipe through
  `signal.set_wakeup_fd` would cut at most a tenth of a second from a stop, for platform code on two systems. The overlay's
  loop has the same tenth of a second today.
- This is a steady rate, which is the behaviour (the Watcher polls the engine), not a wait for something to happen, so the
  project's rule against fixed sleeps does not apply (Decision 4 says so too).
- `between_steps` is a module-level function in `run.py`, so the tests replace it and drive each step themselves. No test
  sleeps.

### Plan decision 6: the wording of the console lines

- Without `--overlay`: `Running with <plugins>. Ctrl+C stops it.` Then `start` prints its existing line, `The plugins are at
  http://127.0.0.1:<port>`.
- With `--overlay`: today's line unchanged (`run.py:87`), then the same address line.
- Port in use, on standard error, one line:
  `LeafPeek cannot show its page on port <port>: <the system's reason>. Another program, perhaps another LeafPeek, is using it; start with --port and another number, for example --port <port + 1>.`
  The system's reason is `error.strerror`, or `str(error)` when that is empty.
- A failed save without the overlay, on standard error: `LeafPeek: <the Watcher's notice text>`, printed once each time the
  failure text changes (Decision 5).

### Plan decision 7: no blocker on the Development panel item

- This item and `2026-12-16-development-plugin-panel-wrap-long-text-…` share documents and one capability record, but
  neither needs the other to work. So no `--blocked-by` is recorded.
- The order of the steps keeps the shared files to the last two steps, so that whichever lands second has a small, local
  merge (see "Files, and what is shared").

## Steps

### Step 1: the page's server can be bound before the host starts

**Changes:**
- `leafpeek/host/web_page.py`:
  - Move the `Handler` class out of `serve` to module level. It reads the host from `self.server.host` instead of from the
    enclosing function.
  - Add a server class `_PageServer(QuietServer)`: `allow_reuse_address = sys.platform != "win32"`; on Windows its
    `server_bind` sets `socket.SO_EXCLUSIVEADDRUSE` to 1 before calling the parent's `server_bind` (Plan decision 4).
  - Add `listen(port: int) -> QuietServer`: makes `_PageServer(("127.0.0.1", port), Handler)`. It binds and listens but
    answers nothing yet. Raises `OSError` when the port cannot be used.
  - Add `start(server, host: Host) -> None`: sets `server.host = host`, starts the `serve_forever` thread (daemon, as today),
    and prints `The plugins are at http://127.0.0.1:{server.server_port}`.
  - `serve(host, port=8770)` becomes `server = listen(port); start(server, host); return server`. Same signature, same
    printed line, same return value.
  - The module docstring adds `leafpeek run` to the commands that use the page.

**Creates:**
- `tests/test_web_page.py`:
  - `listen(0)` then `start(server, host)` with a started `leafpeek.Host(PushInput(), tmp_path)`: GET `/view` answers 200
    with `host.view()`. The test shuts the server down and closes it at the end, so no thread is left (the conftest's
    thread check).
  - A second `listen(port)` on the port of a first `listen(0)` raises `OSError`. On Windows this checks Plan decision 4.
  - `listen(port)` on a port held by a plain listening socket (bound to `127.0.0.1:0` by the test) raises `OSError`.

**Done when:** `.venv/bin/pytest tests/test_web_page.py tests/test_host.py tests/test_ui_parts_host.py` passes, including
`test_the_example_web_page` and the page tests in `test_ui_parts_host.py` unchanged. The whole suite passes.

### Step 2: `play()` can run without the overlay

**Changes:** `leafpeek/tools/run.py`:
- Add `STEP = 0.1` and `def between_steps() -> None: time.sleep(STEP)`, with a comment giving Plan decision 5's reason.
- Add `watch(watcher: Watcher, until: Callable[[], bool]) -> None`, the loop without the overlay:
  - `while not until(): told = _tell(watcher.notice, told); between_steps()`, calling `watcher.step()` inside `until` as the
    overlay's loop does today.
  - `_tell(notice, told)`: when the notice's tone is `bad` and its text differs from `told`, print
    `LeafPeek: <text>` to standard error and return the text. When the tone is not `bad`, return `""`. Prints nothing else.
- `play()` gains `overlay: bool = True` (Plan decision 1):
  - With `overlay`, everything as today.
  - Without it, no `Overlay` is made, `screen.measure` and `screen.pointer` are left at their defaults, and the loop is
    `watch(watcher, until=lambda: watcher.step() or bool(asked))`.
  - The "Running with" line follows Plan decision 6: today's line with the overlay, `… Ctrl+C stops it.` without.
  - The `try`/`finally` around the loop stays as it is: `host.stop()` then `requests.ignore()` on both paths.
  - The docstring says that `overlay` draws the overlay and that without it the program's own loop steps the Watcher.
- The comment on `tidy(host)` at `run.py:91` says "before the loop", not "before the overlay's loop".
- `_run` is unchanged in this step. It still calls `play()` with the overlay, so the command behaves as today.

**Changes:** `tests/test_run.py`, new tests (each replaces `run.LocalCapture` with `PushInput`, `run.platform.stop_requests`
with `FakeStopRequests`, and `run.Overlay` with a class whose constructor fails the test, so that making an overlay is
caught):
- `play(overlay=False)` makes no `Overlay`, starts every plugin, and the `started` callback receives the running host
  (criterion 1, the play half).
- The first printed line has "Ctrl+C" and no "Settings" or "Shut down" (criterion 2, the play half).
- With `run.between_steps` replaced by a function that counts its calls and calls `requests.ask()` on the third: `Watcher.step`
  ran at least three times; `play` returns 0; `Host.stop` was called once; `requests.calls == ["handle", "ignore"]`
  (criteria 4 and 5).
- With `play(record=True, overlay=False)` and `Clips.save` spied: `save("run", until_closed=True)` is called (criterion 4,
  `--record`).
- With `record_moments` on and the Watcher's `_moments.of` replaced to answer one moment on the first step: `Clips.save` is
  called with that moment (criterion 4, moments).
- With the `Watcher.notice` property replaced to answer, step by step, `("", "info")`, `("saved capture-1", "info")`,
  `("could not save X", "bad")` three times, then `("", "info")`: standard error holds `LeafPeek: could not save X` exactly
  once and nothing about "saved capture-1" (criterion 6).

**Done when:** the new tests pass, and the existing `play()` tests in `tests/test_run.py` and
`tests/test_settings_window_tools.py` pass unchanged (they use the default `overlay=True`). The whole suite passes.

### Step 3: the command: `--overlay`, `--port`, the hidden `--page`, and a port in use

This is the step a player sees. It depends on steps 1 and 2.

**Changes:** `leafpeek/tools/run.py`:
- `_arguments`:
  - `--overlay` (`store_true`): "also draw on top of the game what the plugins draw, with the Settings and Hide buttons".
  - `--port` (`int`, default `PAGE_PORT`): "the port of the plugins' page on this computer (default 8770)", worded as
    `browser-app`'s.
  - `--page` (`store_true`, `help=argparse.SUPPRESS`): still accepted, does nothing (Decision 2). A comment says why it stays.
  - `--record` and `--font-set` unchanged.
- `_run(args)`:
  - Imports `leafpeek.host.web_page` inside the function, as today, so that importing `leafpeek.cli` still imports nothing heavy
    (`tests/test_cli_openblas.py`).
  - `server = web_page.listen(args.port)`. On `OSError`, print Plan decision 6's line to standard error and return 1.
  - `started(host)` calls `web_page.start(server, host)` and notes that the server is serving.
  - `return play(args.record, started, args.font_set, overlay=args.overlay)` inside `try`, with a `finally` that calls
    `server.shutdown()` only if it is serving (`shutdown` waits for `serve_forever`, so on a server that never started it
    would wait forever), then `server.server_close()` always. This matters on the `--overlay` path where the overlay cannot
    be made: `play` returns 1 before `started` is called.
- `COMMAND`'s help: "Read the running game, run the plugins and show them on a web page on this computer; --overlay also draws
  on top of the game". The module docstring says the same.

**Changes:** `tests/test_run.py`, new tests that go through `leafpeek.cli.build_parser().parse_args([...])` and `run._run`,
with the same replacements as step 2, and `--port 0` so the system picks a free port:
- `run --port 0`: no `Overlay` made; inside `between_steps`, the test reads the port from the printed address line, GETs
  `/view` (200, the host's view), and POSTs `/send` with `{"type": "click", "plugin": "progression_tracker", "id": "Start session"}`
  and the page's own `Origin`, then waits for the tracker's buttons to change, as `tests/test_host.py`'s `until` helper does;
  then asks to stop. Exit code 0 (criteria 1, 3 and 5 through the command).
- The printed lines before the loop give `http://127.0.0.1:` and "Ctrl+C", and no "Settings" or "Shut down" (criterion 2).
- `run --overlay --port 0`: the fake `Overlay` is made before `Host.start` (spied order), the page answers `/view`, and the
  fake overlay's `run` presses Settings and Shut down twice, as `tests/test_settings_window_tools.py:95` does; exit code 0
  (criterion 7).
- `run --overlay --port 0` with `run.Overlay` raising `RuntimeError("drawing over the game is not supported on this system yet")`:
  exit code 1, the message on standard error, `Host.start` never called, and no server thread left (criterion 8).
- `run --page` gives `args.overlay is False`; `run --page --overlay` gives `True`; and each runs as its counterpart (one
  parametrized test through `_run`, criterion 9).
- The `run` subparser's `format_help()` contains `--overlay`, `--port` and `--record`, and not `--page` (criterion 9).
- With `run.web_page.listen` spied, `run --port 8771` calls it with 8771, and the address line names 8771 (criterion 10).
  The test answers the spy with `listen(0)`, so it binds no fixed port.
- A plain socket listening on `127.0.0.1:0`, then `run --port <that port>`: exit code 1; standard error is one line holding the
  port and `--port`, and no "Traceback"; `Host.start` never called (criterion 11).

**Changes:** `tests/test_cli_openblas.py:61`: none needed. `["run", "--page"]` still parses. It is checked, not changed.

**Done when:** the new tests pass, the existing `browser-app` and `overlay` tests pass unchanged (criterion 13), and the whole
suite passes.

### Step 4: the capability records

Use the `capabilities-create` skill for each record, as `capabilities.yaml` declares (criterion 16). The taxonomy does not
change.

- **New** `docs/capabilities/tools/plugins-web-page/` (`description.md`, `tcw-capability.yaml`): name "See the plugins on a web
  page while LeafPeek runs"; Status Supported; Subject the same taxonomy term as `tools/overlay` uses for showing plugins (the
  skill checks which). The description follows the spec's "Capability changes": the page at http://127.0.0.1:8770, each
  plugin's panel, turning plugins on and off, using their buttons, nothing drawn on the game, `--port`, a port in use, and
  `--overlay` adding the overlay while the page stays.
- **Changed** `docs/capabilities/tools/overlay/description.md`: the overlay, the dock and the settings window's Capture are drawn
  only with `leafpeek run --overlay`. What is saved by itself (recordings of moments, debug pictures, `--record`) is saved with
  or without the overlay. The last sentence ("With `--page` …") is replaced by a pointer to the new record.
- **Changed** `docs/capabilities/tools/settings-window/description.md`: the window exists only with `--overlay` (or
  `leafpeek overlay`). Without it, settings are changed in the files, and plugins are turned on and off on the page.
- **Changed** `docs/capabilities/tools/development-tasks/description.md`: the Development panel shows on the web page, and on
  the game with `--overlay`. **Shared with the Development panel item**, which also rewrites this record: write on top of
  whatever main holds then, so both changes are in it.
- **Changed** `docs/capabilities/tools/development-reports/description.md`: a report can be filed from the panel on the page or
  on the overlay; the 5-second countdown is the time to go back to the game and put the mouse in place.

**Done when:** `tcw validate` passes, and `tcw capabilities` shows the new record.

### Step 5: Documentation Sync

One block, done with the `documentation-sync` skill. Before starting, rebase on main and re-run the spec's grep, since three
other items edit the same documents:
`grep -rn "leafpeek run\|--page" README.md CONTRIBUTING.md docs/*.md docs/capabilities examples leafpeek`.
Every line found that says how to run LeafPeek, or that the overlay is there by default, is checked. The lists below are what
the grep finds on main today (6c56dafd).

| Entry | Fires? | What changes |
|---|---|---|
| `README.md` [Public-CLI-API] | Yes | Quick start (lines 204-209): `leafpeek run` shows the page and prints its address; `leafpeek run --overlay` draws on the game, where the Settings and Hide buttons are. The "On Windows" notes (211-216) apply with `--overlay` and say so. The commands table (268): `leafpeek run` reads the game, starts the plugins and serves the page; `--overlay` draws on the game; `--port`; `--record`; and once, "`--page` is still accepted and changes nothing". |
| `README.md` [Public-API] | Yes | The Market Analyzer's line (233): its web page is plain `leafpeek run`'s; its green and red marks need `--overlay`. Line 105 and the list at 252 stay true and are left. |
| `README.md` [Public-Engine-API] | No | The package's exported names do not change. `play()` is not exported. |
| `examples/` [Public-Engine-API] | No | Same reason. |
| `examples/web_page.py` [Public-Display-API] | Checked, no change | It still draws the overlay and serves the page (Plan decision 1). Run it by hand once (Verification). |
| `docs/displays.md` [Public-Display-API] | Yes | Line 5: `leafpeek run` serves the page, and draws the overlay with `--overlay`. Line 118: "`leafpeek run --page` serves" becomes "`leafpeek run` serves". Line 123: the example runs LeafPeek with the overlay, as `leafpeek run --overlay` does. Lines 30, 176 and 198 are checked; they stay true. |
| `docs/plugins.md` [Public-Plugin-API] | Yes | Line 5: `.venv/bin/leafpeek run` starts the core and every plugin and shows them on the page; the dock described next is drawn with `--overlay`. Line 332: "`leafpeek run --page` shows the plugins on a web page" becomes "`leafpeek run` …". Line 245 stays. |
| `docs/design.md` [Design-Decision] | Yes | Section 12.5 at 1526: `leafpeek run` serves the page and adds the overlay with `--overlay` (decided 2026-12-16, with the reason: the owner's request, and the web-first direction). Line 1679: Shut down exists only with the overlay; without it, Ctrl+C or another program asking. Lines 1707-1709: the "All local" row is `leafpeek run` (add `--overlay` for drawings on the game), and the web app "is served by `leafpeek run`". Dated decisions before 2026-12-16 stay as written. Lines 1536, 1542, 1598, 1662, 1863, 1949, 2073 and 2319 are checked; they stay true. No review history line: this came from the owner, not a review. |
| `CONTRIBUTING.md` [Development-Workflow] | Yes | Lines 139-144: the owner's commands with `--overlay` (Mac `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay`; Windows `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run --overlay`), and one sentence: without `--overlay`, the Development panel is on the page at http://127.0.0.1:8770 (criterion 15). |
| `docs/recordings.md` [Recordings] | Yes | Line 9: Capture is in the settings window of `leafpeek run --overlay`. Lines 64-65 ("Collection tasks") and 227-229 ("Reports"): the same two commands with `--overlay`, and that without it the panel is on the page, where the 5-second countdown is the time to go back to the game (criterion 15). Line 91: "inside `leafpeek run --overlay`". Lines 7, 57 and 296 stay true (what is saved by itself does not depend on the overlay). |
| `AGENTS.md` [Agent-Rules] | No | It names no command for development mode; it points to docs/recordings.md, which changes. |
| `docs/compatibility.md` [Compatibility] | Yes, a note only | Its "Keeping this current" does not require a change (no system, size or reader limit changes). The two "Overlay on the game" rows (lines 87 and 148) get the note "with `leafpeek run --overlay`" (Decision 10). |
| `docs/game-data.md`, `docs/items.md` | No | Not touched. |
| `docs/release-notes/upcoming/2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay.md` [User-Visible] | Yes | New file. `## Changed`: `leafpeek run` now shows the plugins on a web page at http://127.0.0.1:8770 and draws nothing on the game; add `--overlay` to draw on the game as before; `--port` picks another port; `--page` is no longer needed. No plugin-author heading: the plugin interface does not change. |

Also in this step, criterion 14's check: `grep -rn -- "--page" README.md CONTRIBUTING.md docs/displays.md docs/plugins.md docs/recordings.md docs/compatibility.md`
finds only the README's line that says `--page` is still accepted.

**Done when:** the grep above gives that one line; `tcw validate` passes; `.venv/bin/pytest` passes (some tests read
documents).

### Step 6: all checks

- `.venv/bin/pytest`
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate`

**Done when:** all three pass (criterion 16).

## Files, and what is shared

| File | Step | Shared with |
|---|---|---|
| `leafpeek/host/web_page.py` | 1 | None of the three items changes it (their plans check `examples/web_page.py` only). The web redesign, part 1, will replace it later. |
| `tests/test_web_page.py` (new) | 1 | None. |
| `leafpeek/tools/run.py` | 2, 3 | None. |
| `tests/test_run.py` | 2, 3 | None. New tests are added at the end of the file. |
| `docs/capabilities/tools/plugins-web-page/` (new) | 4 | None. |
| `docs/capabilities/tools/overlay`, `settings-window`, `development-reports` | 4 | None (the Development panel item changes `apps/overlay`, a different record). |
| `docs/capabilities/tools/development-tasks` | 4 | **Development panel item.** Same record; write on top of main. |
| `README.md` | 5 | **Digit 9 item** (line 45) and **EXP item** (the Python example): different sections from this item's 204-216, 233 and 268. |
| `CONTRIBUTING.md` | 5 | None of the three, by their plans. |
| `docs/recordings.md` | 5 | None of the three changes it, by their plans. |
| `docs/plugins.md` | 5 | **Development panel item**: it edits the same paragraph at line 5 (scrolling cards). Edit that paragraph on top of main; keep its sentence. Its other edits (lines 112, 177) are elsewhere. |
| `docs/displays.md` | 5 | **Development panel item**: "Reading the view", a different section from lines 5, 118 and 123. |
| `docs/design.md` | 5 | **Development panel item** (lines 463, 1855, 1859) and **EXP item**: different sections from 1526, 1679 and 1707-1709. |
| `docs/compatibility.md` | 5 | **Development panel item** adds a row right after each "Overlay on the game" row (lines 87 and 148), and **digit 9 item** changes a row. This item edits the "Overlay on the game" rows themselves: adjacent lines, so expect a small conflict if both are open at once; resolve by keeping both. |
| `docs/release-notes/upcoming/<this item's folder name>.md` (new) | 5 | None. |

This item does **not** touch `leafpeek/overlay.py`, `leafpeek/host/screen.py`, `leafpeek/host/overlay_layout.py`,
`leafpeek/host/web/panel.html`, the platform overlay files or `examples/web_page.py`.

**Merge order advice for the orchestrator:** steps 1-3 can be built and merged at any time. Steps 4 and 5 are best done after
the Development panel item has merged into main, since they share `development-tasks`, `docs/plugins.md` line 5 and the
compatibility rows. If this item is built first, the Development panel item's merge then carries those small conflicts
instead. Either way, review the combined difference of the two items once both have landed (spec, Risks).

## Criteria and steps

| Criterion | Step |
|---|---|
| 1, 2, 3 | 2 (the play half), 3 (through the command) |
| 4, 5, 6 | 2 |
| 7, 8, 9, 10, 11 | 3 (11 also 1) |
| 12 | Plan decision 1: no change to the example; `test_the_example_web_page` stays; Verification |
| 13 | 1 and 3: the existing tests pass unchanged |
| 14, 15 | 5 |
| 16 | 4, 6 |
| 17 | Verification (by the owner, at qa) |

## Verification beyond the tests

- **Windows, by the peer session on the Windows PC (`lp-win`), before review:** run `.venv\Scripts\pytest tests/test_web_page.py tests/test_run.py`.
  The second-`listen` test is the only check of Plan decision 4 on Windows, and the Mac cannot run it.
- **Windows, by hand, before review if `lp-win` is free:** `leafpeek run`, then Ctrl+C; then again with Ctrl+Break. Each stops
  within a second and the console comes back. This checks Plan decision 5's loop on Windows, where no test sends a real
  console event (the tests use `FakeStopRequests`).
- **Mac, by hand:** `.venv/bin/python examples/web_page.py` still draws the overlay and serves the page (criterion 12; needs the
  game open, so it goes with the owner's qa).
- **The owner, at qa, on both systems:** the QA plan's scenarios 1-5 (criterion 17).
- **After the item is done:** the orchestrator tells the owner in one line that the old command still runs, but without
  `--overlay` the Development panel is on the page, not on the game (Decision 9).
