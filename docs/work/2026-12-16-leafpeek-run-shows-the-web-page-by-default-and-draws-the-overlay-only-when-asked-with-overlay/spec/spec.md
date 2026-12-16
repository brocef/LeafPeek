# Spec: `leafpeek run` shows the web page by default, and draws the overlay only with `--overlay`

Work item: `leafpeek.work/2026-12-16-leafpeek-run-shows-the-web-page-by-default-and-draws-the-overlay-only-when-asked-with-overlay`.
Written 2026-12-16 at the spec stage. The owner asked for autonomous work, so every open question is settled below, each with
its reason. Points that rest on something not checked in the code are marked **(assumption)**.

## Capability changes

- **New: `leafpeek.capabilities/tools/plugins-web-page`** ("See the plugins on a web page while LeafPeek runs").
  - As a player, I start `leafpeek run` and open http://127.0.0.1:8770 in a browser on the same computer. There I see each
    plugin's panel, turn each plugin on or off, and use its buttons. Nothing is drawn on the game.
  - `--port` picks another port. A port already in use is reported, and LeafPeek does not start.
  - `--overlay` adds the overlay on top of the game, and the page is still served.
  - Today this behaviour is one sentence at the end of `tools/overlay` ("With `--page` …"). It becomes the default, so it gets
    a record of its own.
- **Changed: `leafpeek.capabilities/tools/overlay`.** The overlay, the dock and the settings window's Capture are drawn only
  with `leafpeek run --overlay`. The last sentence about `--page` is replaced by a link to the new record. What is saved by
  itself (recordings of moments, debug pictures, `--record`) is saved with or without the overlay, and the description says so.
- **Changed: `leafpeek.capabilities/tools/settings-window`.** The window exists only with `--overlay` (or `leafpeek overlay`).
  Without it, settings are changed in the files (`host/settings`), and plugins are turned on and off on the page.
- **Changed: `leafpeek.capabilities/tools/development-tasks`.** The Development panel shows on the web page, and also on the game
  with `--overlay`. It no longer says the panel is "on the game" only.
- **Changed: `leafpeek.capabilities/tools/development-reports`.** A report can be filed from the panel on the page or on the
  overlay. The 5-second countdown is the time to go back to the game and put the mouse in place.
- **Taxonomy: no change.** The `overlay` term describes the windows drawn on the game, which do not change. The `host` term
  ("the program a player runs …") does not say what it shows. No term is added for the page, because the item "Redesign
  LeafPeek's web pages from scratch" is about to replace it with a web app, and the new name belongs there.

## Problem

- Today a plain `leafpeek run` always draws the overlay. Its only display is the overlay, and the web page is added with `--page`
  (`leafpeek/tools/run.py:26-29`, `:101-108`).
- The owner wants the overlay to be opt-in: "Let's also make the default LeafPeek run params not include the overlay and the
  overlay is opt-in via a flag." Asked what a plain `leafpeek run` should show, they chose the web page.
- This also matches the project's web-first direction (`docs/design.md`, section 12.5, "Three ways of deploying").

### How `leafpeek run` works today (from the code)

- `play()` makes the `Overlay` before the plugins start (`run.py:79-83`). On a system without an overlay this raises
  `RuntimeError`, and `leafpeek run` ends with exit code 1 (`run.py:84-86`; `leafpeek/overlay.py:271-272`).
- The program's main loop **is** the overlay's loop: `overlay.run(until=lambda: watcher.step() or screen.shut_down or
  bool(asked))` (`run.py:94`). So the `Watcher`, which saves recordings of moments, debug pictures and `--record`
  (`leafpeek/host/diagnostics.py:120-140`), runs only as often as the overlay draws (10 times a second,
  `overlay.py:265`, `:283-288`).
- The startup line names the settings window's Shut down (`run.py:87`). The overlay's Shut down sets `screen.shut_down`
  (`leafpeek/host/screen.py:238-240`).
- `--page` calls `serve(host, 8770)` after the plugins start (`run.py:104-108`). `serve` prints "The plugins are at
  http://127.0.0.1:8770" (`leafpeek/host/web_page.py:112-115`). If the port is taken, binding raises `OSError`, which today
  is not caught and ends `leafpeek run` with a traceback (`web_page.py:112`; `run.py:90-97` has only `finally`).
- What the Watcher has to say (a capture saved, a recording being saved, or failed) reaches only the overlay
  (`run.py:81`, `diagnostics.py:109-118`). The page shows only the host's own notices (`web_page.py:52`;
  `leafpeek/host/host.py:211-223`).

### What only the overlay offers today

| Control or feature | Where it is | On the web page today |
|---|---|---|
| Settings window (text size, Capture and its delay, each plugin's settings, Configure, Open logs, View screenshots, Report issue, Shut down) | `screen.py:481-492` | No. The page has only a checkbox per plugin (`web_page.py:26-37`). |
| Hide and Show | `screen.py:268-276` | Not needed: nothing is drawn on the game. |
| Capture (the core's, in the settings window) | `screen.py:242-251` | No. |
| The Development panel: Report, Capture, Start and Stop Recording, Discard Last, Previous and Next | rows and buttons (`leafpeek/devtools/development/menu.py:49-63`, `tasks.py`) | **Yes.** Every built-in plugin, the Development plugin included, draws only `Row` parts with buttons, and `panel.html` draws rows and passes their clicks on (`leafpeek/host/web/panel.html:30-58`). |
| Shapes drawn on the game: the Debugger's outlines, the Market Analyzer's green and red marks beside shop rows | the plugins' `shapes` | No, by nature. Their panels (what was read, the recent events) are on the page. |

- Settings files are read again while LeafPeek runs (`host.py:280-283`), so every setting can still be changed without the
  window, in `settings/core.yaml` and `settings/plugins/<name>.yaml`.
- Mac capture does not need the overlay's loop: ScreenCaptureKit answers on its own threads
  (`leafpeek/platform/mac/capture.py:10-11`). `leafpeek browser-app` already runs a host with no overlay, on both systems
  (`leafpeek/tools/browser_app.py:32-50`).

## Goals

1. A plain `leafpeek run` reads the game, runs the plugins, serves the web page, and draws nothing on the game.
2. `leafpeek run --overlay` does what `leafpeek run --page` does today: the overlay **and** the page.
3. Everything `leafpeek run` saves by itself works the same with and without the overlay.
4. Existing commands keep working: `--page` is still accepted.
5. Every document that tells someone how to run LeafPeek says the new thing, on the Mac and on Windows.
6. The owner's routine (development mode whenever they play, reports from the panel) keeps working, and the documents say
   which command to use.

## Non-goals

- **Settings, Capture and Shut down on the web page.** Part 1 of the web redesign
  (`2026-12-15-redesign-leafpeek-s-web-pages-from-scratch/2026-12-15-the-web-app-and-its-ui-parts-served-on-the-player-s-computer-replacing-the-local-page-and-panel-html`,
  at request) puts every setting on the page and replaces `panel.html`. Building a second settings form here would be thrown
  away there.
- **Redesigning the web page**, or changing what the overlay draws (the request's own out of scope).
- **Opening the browser by itself.** The request asks only that `leafpeek run` say where the page is. Opening a browser tab at
  every start would be a new habit to test on both systems, and would annoy a player who keeps the tab open. See Decision 6.
- **A way to run with the overlay and without the page.** Serving the page costs one local thread. Nobody asked to turn it off.
- **`leafpeek overlay`, `leafpeek browser-app`, `leafpeek host-process`.** None of them changes (Decision 8).

## Design

### Decision 1: the page is always served; `--overlay` adds the overlay

- `leafpeek run` always serves the page. `--overlay` also draws the overlay, exactly as today's `leafpeek run --page`.
- **Why:** the request says `leafpeek run --overlay` "also draws the overlay", so the page stays. Keeping one shape for both
  (page always, overlay optional) means one code path to test, not three.

### Decision 2: `--page` stays accepted, does nothing more, and is hidden from `--help`

- `leafpeek run --page` and `leafpeek run --page --overlay` behave exactly like the same command without `--page`.
- `--page` is not listed by `leafpeek run --help`. The README's command table says once that it is still accepted.
- **Why:** old commands in notes, shell history and earlier work items keep working (`tests/test_cli_openblas.py:61` already
  runs `run --page`). Listing a flag that does nothing would confuse players.

### Decision 3: `--port`, and a clear message when the port is taken

- `leafpeek run --port N` serves the page on port N. The default stays 8770.
- When the port cannot be used, `leafpeek run` prints one line naming the port and suggesting `--port`, and exits with code 1.
  There is no traceback, and no plugin program is left running.
- **Why:** with the page always on, a taken port (a second `leafpeek run`, or `leafpeek browser-app`, which also defaults to
  8770, `browser_app.py:22`) becomes a common way to fail. Today it ends in a traceback (Problem, above). `browser-app`
  already has `--port`, so the two commands match.
- Whether the port is taken before or after the plugins start is the plan's choice. The criterion is only what the player sees
  and that nothing is left running.

### Decision 4: without the overlay, the program's own loop steps the Watcher

- Without `--overlay`, the main thread runs a loop that calls the Watcher's step about 10 times a second, as the overlay does
  now, until a stop request (Ctrl+C, SIGTERM, Ctrl+Break, another program asking).
- The loop reads the stop flag at each step. It takes no lock in the stop handler, as `StopRequests.handle` requires
  (`leafpeek/platform/base.py:290-299`).
- This is a steady rate, not a wait for something to happen, so it is not a "fixed sleep" in the sense of the project's rule.
  The plan should still wait on something the stop handler can end early, if the platform allows it without a lock.
- **Why:** recordings of moments, debug pictures and `--record` must keep working (Goal 3), and they hang off that step today.

### Decision 5: a failed save is told on the console when there is no overlay

- Without the overlay, when the Watcher's notice turns to a failure (its `bad` tone, `diagnostics.py:110-118`), the same
  text is printed once on the console.
- It is already in `logs/core.log` (`leafpeek/frames/clips.py:247`). Saves that work stay quiet, as on a console they would
  only be noise.
- **Why:** a `--record` run whose recording cannot be written would otherwise fail with nothing visible. Putting it on the
  page instead would mean adding it to the host's view, which the overlay also shows, so it would be shown twice there.

### Decision 6: the startup message

- Without `--overlay`, it names the page's address and says Ctrl+C stops LeafPeek. It does not mention the Settings button or
  Shut down, which do not exist then.
- With `--overlay`, it is today's message (`run.py:87`) plus the page's address.
- The page is not opened by itself (Non-goals). Most terminals make the printed address clickable.

### Decision 7: no setting to make the overlay the default again

- No `settings/core.yaml` setting is added.
- **Why:**
  - A setting and a flag for the same thing are two sources of truth: which one wins has to be explained, and a player who set
    it and forgot would find `--overlay` meaningless.
  - The owner asked for opt-in by flag.
  - Anyone who always wants the overlay can write `--overlay` in the command or script they start LeafPeek with. The
    documents give the owner's commands in full (Decision 9).
- This can be added later without breaking anything.

### Decision 8: the other commands

- **`leafpeek browser-app`**: no change. It already draws no overlay and serves the page (`browser_app.py:3`).
- **`leafpeek overlay`**: no change. It is the overlay for a host elsewhere and has nothing else to show.
- **`examples/web_page.py`**: it must still draw the overlay and serve the page, as its docstring says
  (`examples/web_page.py:1`). It calls `play(started=serve)`, so the plan either keeps `play()`'s default as drawing the
  overlay or changes the example. Either is fine; the criterion is the behaviour.
- **Windows**: the same flags and the same behaviour. The README's "On Windows" notes about the overlay apply with
  `--overlay`, and say so.

### Decision 9: what this means for the owner

- **The command changes.** A plain `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run` no longer draws anything on the game. The
  Development panel, with Report, is then on the page at http://127.0.0.1:8770.
- **The documented routine adds `--overlay`.** `CONTRIBUTING.md` and `docs/recordings.md` ("Collection tasks" and "Reports")
  give the owner's command as:
  - Mac: `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay`
  - Windows (PowerShell): `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run --overlay`
- **Why `--overlay` for the owner:**
  - Reports are filed while playing, often with the mouse over an item. The overlay's panel is on the game itself, and the
    game may be full screen, which hides a browser window.
  - Their routine then works exactly as before.
- Both routes still work. The documents say the panel is also on the page, where the 5-second countdown is the time to go
  back to the game.
- The orchestrator should tell the owner this in one line when the item is done: the old command still runs, but without
  `--overlay` its panel is on the page, not on the game.

### Decision 10: documents

Every place that says how to run LeafPeek, found by
`grep -rn "leafpeek run\|--page" README.md CONTRIBUTING.md docs/*.md docs/capabilities examples leafpeek`:

- `README.md`: Quick start (lines 204-209), "On Windows" (211-216), the Market Analyzer's page (233), the commands table (268).
  The diagram text at 105 stays true.
- `CONTRIBUTING.md`: 139-144.
- `docs/recordings.md`: 9 (Capture is the overlay's), 64-65, 91, 227-229.
- `docs/plugins.md`: 5 (the dock is drawn with `--overlay`), 332.
- `docs/displays.md`: 5, 118, 123.
- `docs/design.md`: 12.5 at 1526 ("`leafpeek run` adds an overlay"), 1679 (Shut down only with the overlay), 1707-1709 (the
  table and "served by `leafpeek run --page`"). Dated decisions earlier than 2026-12-16 stay as written; they are history.
- `docs/compatibility.md`: its "Keeping this current" (lines 225-230) does not require a change, since no system, size or
  reader limit changes. The "Overlay on the game" rows (87, 148) get a note, "with `leafpeek run --overlay`", so that a
  reader does not expect it by default.
- The `run` command's own help (`run.py:111`, "show on top of it what the plugins draw") and module docstring (`run.py:1`).

### Overlap with other work

- **`2026-12-16-development-plugin-panel-wrap-long-text-…`** (at plan):
  - Both items change the record `tools/development-tasks`. Whichever lands second rewrites the description so that both
    changes are in it.
  - Both edit `docs/plugins.md`: that item the overlay paragraph and the parts table, this one line 5 and 332.
  - Its Decision 7 adds one style rule to `panel.html` so that a wrapped row stays readable on the page. After this item, the
    page is where the owner sees the panel without `--overlay`, so that rule matters more. It should not be dropped in its plan.
- **The web redesign, part 1** (at request): it replaces the page and `panel.html` and adds settings to the page. It names
  `leafpeek run --page` as what serves the app; after this item that is plain `leafpeek run`. Its spec should be told.
- **`2026-12-15-ready-to-run-downloads-…`** (at request): it names "today's `leafpeek run`" as all local with the overlay.
  After this item, all local means `leafpeek run --overlay` when the player wants drawings on the game.

## Acceptance criteria

Each is checked by a test with the fakes `tests/test_run.py` already uses, unless it says "by the owner".

1. `leafpeek run` with no flags makes no `Overlay`, starts every plugin, and serves the page at http://127.0.0.1:8770: a GET
   of `/view` there answers 200 with the host's view.
2. Its first lines on the console give http://127.0.0.1:8770 and say Ctrl+C stops it. They do not contain "Settings" or
   "Shut down".
3. A click sent through the page's `/send` (`{"type": "click", "plugin": …, "id": …}`) reaches that plugin, as it does today
   with `--page`.
4. Without the overlay, the Watcher's step runs repeatedly while LeafPeek runs. With `--record`, a recording starts (as
   `diagnostics.py:133-134` does today). A moment found while `record_moments` is on is saved.
5. Without the overlay, a stop request ends `leafpeek run` with exit code 0, `host.stop()` is called, and the stop requests are
   ignored afterwards (as `run.py:95-97` does today).
6. Without the overlay, when the Watcher's notice turns to a failure, its text is printed once on the console. A notice that
   is not a failure prints nothing.
7. `leafpeek run --overlay` makes the `Overlay` before the plugins start, serves the page, and its settings window's Shut down
   (two clicks) ends it with exit code 0, as `tests/test_settings_window_tools.py:95` checks for `play()` today.
8. `leafpeek run --overlay` on a system with no overlay prints the existing error and exits with code 1, before any plugin
   starts.
9. `leafpeek run --page` behaves as `leafpeek run`, and `leafpeek run --page --overlay` as `leafpeek run --overlay`.
   `leafpeek run --help` lists `--overlay`, `--port` and `--record`, and does not list `--page`.
10. `leafpeek run --port 8771` serves the page at http://127.0.0.1:8771.
11. With the port already taken, `leafpeek run` exits with code 1, prints one line naming the port and `--port`, prints no
    traceback, and leaves no plugin program running.
12. `examples/web_page.py` still draws the overlay and serves the page.
13. `leafpeek browser-app` and `leafpeek overlay` behave as before: their existing tests pass unchanged.
14. `grep -rn -- "--page" README.md CONTRIBUTING.md docs/displays.md docs/plugins.md docs/recordings.md docs/compatibility.md`
    finds only the README's line that says `--page` is still accepted. In `docs/design.md`, no line written on or after
    2026-12-16 says `--page` is needed for the page.
15. `CONTRIBUTING.md` and `docs/recordings.md` ("Collection tasks" and "Reports") give the owner's commands with `--overlay`,
    for the Mac and for Windows, and say the Development panel is also on the page without it.
16. The capability records named under Capability changes are written as described there. `tcw validate`,
    `.venv/bin/pytest` and `.venv/bin/leafpeek check-rules leafpeek/` all pass.
17. **By the owner, on the Mac and on Windows**, with the game open:
    - `leafpeek run`: nothing is drawn on the game; the page shows the plugins and their buttons work; Ctrl+C stops it
      (on Windows Ctrl+Break too).
    - `leafpeek run --overlay`: the overlay is drawn as before, and the page is served too.
    - In development mode without `--overlay`, a report filed from the page is saved.

## Risks

- **The owner keeps typing the old command.** In development mode the panel then appears on the page, not the game, and it can
  look as if the panel is gone. Decision 9's one-line note to the owner, and the startup message naming the page, address
  this.
- **A port taken by a program that is not LeafPeek** makes `leafpeek run` refuse to start, where before (without `--page`)
  it would have started. The message names `--port`, which is the way out.
- **Windows' main thread without the overlay.** On Windows the overlay's loop also takes the thread's window messages
  (`tests/platform_contract/test_win_overlay.py:113`). Without the overlay nothing on the main thread needs them
  **(assumption: nothing besides the overlay creates a window on the main thread in `leafpeek run`)**. `browser-app` already
  runs this way. The owner's Windows check (criterion 17) covers it.
- **Tests built around the overlay.** `tests/test_run.py` and `tests/test_settings_window_tools.py` call `run.play()` and expect
  the overlay. The plan decides whether `play()` keeps a parameter for the overlay. This spec fixes only the behaviour of the
  command and the example.
- **Two items editing the same record and file at once** (Overlap, above). Reviewing the combined difference of this item and
  the Development panel item is worth doing if they land close together.
