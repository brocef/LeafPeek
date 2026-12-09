# Implement round 1

First round; it answers no rejection. It answers these comments: the note asking for a public `Host.settings_file(owner)`
(2026-12-09T01:41:28Z), and the note that `tests/test_mac_overlay.py` already exists (2026-12-09T04:09:24Z). The Windows
note (2026-12-09T00:28:43Z) is for milestone 6 and is left as it is.

Every step is done. Steps 1 to 7 and the `leafpeek/tools/overlay.py` part of step 8 were done first. The `leafpeek/tools/run.py`
part of step 8, one fix to `tests/test_host_settings.py`, and the documents on the screenshot-limit agent's list were at first
written out, because other items held those files; once those items were committed (the screenshot limit, a1af176), they were
applied to the files as they are now, under "Applied after the other items were committed" below. Nothing was advanced,
committed or pushed.

## Names taken from the earlier items, checked against the landed code before step 1

All match the plan, so nothing new was added beside them:

- logs (a282a75): `logs.where(owner, host=None) -> tuple[Path | None, str]` (`leafpeek/host/logs.py:286`): with a host, the log,
  or the logs folder while the log does not exist yet; with none, `None` and `logs.ELSEWHERE`, "The logs are on the computer that
  runs LeafPeek's core." `logs.shown(path)` writes the home folder as `~` (`:45`). `leafpeek overlay` logs to
  `data.data_folder() / "logs" / "overlay.log"` (`leafpeek/tools/overlay.py`, `Connected.run`).
- configuration (c52861a): the message `{"type": "setting", "owner", "name", "value"}` with owner `"core"` for the core
  (`Host.send`, `_check_setting`); the view's `settings` and each plugin's `started` and `shown` (`Host.view`);
  `Host.settings_folder`, already absolute (`host.py:46`); `Screen` with the configuration item's step 8 (`_value`, `_sent`,
  `SENT_KEPT`, `Shown.shown`); `data.leafpeek_folder()`.
- deal labels (8520494): `Text.background`, drawn solid; kept, and drawn by the new shared `_draw` in `mac/overlay.py`.
  `shape_message` and `SHAPES` in `leafpeek/plugin.py` are unchanged. `tests/test_mac_overlay.py` and its `_drawn` helper and
  two tests are kept; the file was extended, not made again.
- Debugger (aa708e3) and Tracker (892e505): nothing of theirs is used by name. Their screen tests in `tests/test_debugger.py`
  and `tests/test_host_settings.py` use `test_host.Display`, which still works for them (one exception, under "Edits waiting").

## Steps

1. **The helper that opens a place.** `leafpeek/desktop.py` (new): `Target(kind, where, missing="", make=False)`, which
   refuses a kind other than `show`, `folder`, `edit`, `web`; `open(target, report, system=None)`; `_start` (always
   `Popen(command, stdin=DEVNULL, stdout=PIPE, stderr=STDOUT)`, never a shell); `_startfile`; and a daemon thread named
   `THREAD` that waits `WAIT` (10) seconds. Mac, Windows and other systems as the plan says. Every failure, from either thread,
   is logged as a warning ("could not open a place: …") and given to `report`. A missing file is reported before anything is
   started; a folder with `make` is made first. `webbrowser` is not used. `tests/test_desktop.py` (new, 19 tests): every
   sentence of criterion 15.
2. **The new shape and `Button.detail`.** `leafpeek/overlay.py`: `Button.detail` (after `drag`), `Dialog(x, y, width, height,
   contents)` with its two rules, `Shape` includes it, and `Overlay._shapes` refuses a second `Dialog` and names `Dialog` in its
   message for a wrong shape. The module docstring says clicks inside a `Dialog` do not reach the game, and the `Canvas`
   docstring in `leafpeek/platform/base.py` gives the new contract (the orchestrator allowed this file). Tests in
   `tests/test_overlay.py` (criterion 17) and `tests/test_plugins.py` (criterion 18: `Drawing.of` refuses the shape, `SHAPES` is
   unchanged, and a running plugin that sends a drawing holding a `Dialog` has it refused whole, its earlier drawing staying; both
   went red when the bridge was changed to drop the shape quietly).
3. **The Mac canvas.** `leafpeek/platform/mac/overlay.py`: the body of `OverlayView._draw` became the module function
   `_draw(shape, s, dx, dy)`, which keeps the deal labels' `background`; `ButtonView` draws `text` at the left and `detail` at the
   right when there is a detail; `DialogView` (new) draws the window's fill (`#202830` at 0.92), border and its boxes, lines and
   texts, and takes every mouse-down, drag, mouse-up and wheel turn and drops it; `MacCanvas` keeps one dialog window and a list of
   windows for the dialog's buttons, orders them on every `show()` after the ordinary buttons (decision 8), puts them away when
   there is no dialog, and includes them in `hide` and `close`. `_show_buttons` now takes the list of windows and the window they
   go above, so the same function places the dialog's buttons. Tests in `tests/test_mac_overlay.py` (five new).
4. **Targets.** `leafpeek/host/targets.py` (new): `ISSUES`, `Targets.where(what, owner)`, `LocalTargets(host)` and
   `RemoteTargets()`. `Host.settings_file(owner)` (new, `leafpeek/host/host.py`) gives a settings file's path, as the comment of
   2026-12-09T01:41:28Z asked; `LocalTargets` uses it. `tests/test_targets.py` (new).
5. **The window's layout.** `leafpeek/host/settings_window.py` (new): `SettingsWindow` (open, chosen, first; `toggle`, `close`,
   `choose`, `scroll`, `dialog`), `Controls`, `height(capture)`, `cut`, `wrap`, `state`. First half of
   `tests/test_settings_window.py`.
6. **`Host.stop` handles the queued messages.** `_handle_messages()` (each message in its own `try`), called by `_step` and by
   `stop()` after the thread is joined and before the plugins are closed. The logs item's "LeafPeek shut down" line is where it
   was. Tests in `tests/test_host.py` (criterion 13, with a host never started and one started; and one failing message not
   stopping the rest). Both failed before the change, the started case too, which shows the race was real.
7. **The toolbar and `Screen`.** `leafpeek/host/screen.py`: `Screen(send, file, capture, *, targets=None, opener=None)`
   (`targets` defaults to `RemoteTargets()`, `opener` to `desktop.open`); the toolbar is the handle, `Settings` and `Hide`/`Show`,
   all three kept while hidden; `Settings` while hidden shows everything and opens the window; the report queue is emptied at every
   drawing, before the hidden state returns; the window is drawn last at its `core` place or 22 below the toolbar's left end,
   kept inside the picture; the actions as the plan says. `_handle`'s drag function is now `_dragged(group, x, y)`, used by the
   handles and the title bar. `tests/test_host.py`: `Display` takes `targets` (a local stand-in, `Here`, by default) and records
   what it would open; `press` looks inside the window and opens it first when the button is not found without it; `flat` gives
   the window's own shapes. The six toolbar tests were replaced. The other criteria of step 7 are the second half of
   `tests/test_settings_window.py`.
8. **`leafpeek overlay`.** `leafpeek/tools/overlay.py`: `Connected` makes its `Screen` with `targets=RemoteTargets()`, written out.
   `tests/test_settings_window_tools.py` (new): criterion 12's `play` half, criterion 16 (Report issue on a `Connected` overlay
   starts `["open", ISSUES]` with `stdin=DEVNULL` and output captured, writes nothing to its message stream, and the failure
   reaches the `leafpeek` log and `overlay.log` from the waiting thread), and criterion 12's remote half. `leafpeek run`: see
   "The run.py change" below.
9. **Documents and records**, those not on the other agent's list: `docs/plugins.md` (its opening paragraph),
   `docs/displays.md` ("The overlay for a host somewhere else"), `docs/capabilities/host/manage-apps/description.md`, a new
   capability `tools/settings-window` (Partial: Mac only), and a new taxonomy term `settings-window` (Vocabulary). The rest are
   under "Document edits waiting".

Every new test was seen failing first: by the missing module (steps 1, 4), by failing assertions (steps 2, 6), or, where a test
passed on its first run, by breaking the code it names and watching it go red: in step 1 (no `stdin=DEVNULL`; Explorer's path
without quotes; Explorer's code checked), step 3 (the dialog ordered above the drawing instead of the highest button; the text
always centred), step 4 (logs always `show`; screenshots without `make`), step 5 (five breaks; two went unnoticed at first, the
problem rows' places and the Capture button's width, so two tests were added and then caught them; the third unnoticed one, the
clamp in `scroll`, is harmless because the drawing clamps the first row again), step 7 (six breaks: a delayed capture not closing
the window, a sentence not reported, Settings not unhiding, the remote button's text, reports not taken while hidden, the window
not drawn last), and step 8 (a failure sent as a message; no `stdin=DEVNULL`).

## Departures from the plan, and what the plan got wrong

1. **The notice has three rows, not one, so the window is 428 high locally and 408 remotely (the plan: 388 and 368).** One row
   holds 42 letters at the window's text size, and the spec's own sentence for a missing settings file is about 115 with the
   default path, so a one-row notice would have shown only its first third. The notice is wrapped by words like the problem rows,
   the third row ending in `…` when something is left out (the whole text is in the log). It still fits a game of 800 × 600. The
   plan's decision 6 is wrong on this; `settings_window.NOTICE_ROWS` is the number.
2. **The order of the Mac windows is read with `NSWindow.windowNumbersWithOptions_(0)`, not `orderedIndex()`.** `orderedIndex()`
   answers "not found" for these panels (the program's window list leaves them out). The class method lists only this program's
   own windows, front to back, so no other program's window, the game's included, is looked at. The plan's decision 9 named the
   wrong call.
3. **View screenshots opens `host.folder / "recordings"`, not `data.recordings_folder()`.** In `leafpeek run` they are the same
   folder (`play` gives `Host` `data.data_folder()`), and the host's own folder does not read the settings again and keeps the
   tests in temporary folders. The screenshot limit item has not given captures a folder of their own: `keeping.py` works inside
   the recordings folder.
4. **`Host.settings_file(owner)` was added** (the comment of 2026-12-09T01:41:28Z), and `LocalTargets` uses it rather than
   building the path from `host.settings_folder` (plan decision 3).
5. **`choose`, `scroll` and `close` are the window's own methods**, not functions `Controls` carries from `Screen`: they change
   only the window's own state. `Controls` carries the rest.
6. **Remotely, the last button reads `Click again to close` after the first click** (the spec names only `Close overlay`).
7. **Criterion 13's tests are in `tests/test_host.py`**: `tests/test_host_settings.py` is the other agent's.
8. **Step 7's screen tests are mostly in `tests/test_settings_window.py`, and step 8's in a new
   `tests/test_settings_window_tools.py`**: `tests/test_host.py` is past 400 lines, and `tests/test_run.py` was the other agent's
   at the time. One test of `build` was added to `tests/test_run.py` afterwards (below).
9. **The full suite was run after steps 3, 6, 7 and at the end**, not after each of steps 1, 4 and 5, which only added modules
    nothing used yet; their own tests and `check-rules` were run at each of them.
10. **`leafpeek run` builds its `Screen` with `LocalTargets(host)`** now that the `run.py` change is applied (below). Before it,
    `leafpeek run` behaved like the remote overlay (remote sentences, a last button reading `Close overlay`); both tests below go
    red if `targets=LocalTargets(host)` is taken out again.

## Applied after the other items were committed

### The run.py change (was "Waiting for run.py")

Applied to `leafpeek/tools/run.py` as it is after the screenshot limit (a1af176), whose changes are all kept: `clips.kept`
reading `screenshots_kept` in `build` (`run.py:35`), `tidy` (`:39-44`), and `play` calling `tidy(host)` before the overlay's loop
(`:60`). The two changes touch different lines, so nothing had to be chosen between them:

- `run.py:17`: `from leafpeek.host.targets import LocalTargets`.
- `run.py:36`: `build` gives `Screen(..., targets=LocalTargets(host))`. No `opener` is given, so it is `desktop.open`, which
  really opens things.
- `run.py:58`: the first line printed says `Ctrl+C, or Shut down in the settings window (the Settings button at the top of the
  game), stops it.`
- `tests/test_settings_window_tools.py:94-98`: the `play` test now checks the last button reads `Shut down`, then
  `Click again to shut down`, before the second press ends `leafpeek run`.
- `tests/test_run.py:209` (new), `test_build_s_window_is_local_shuts_down_and_opens_with_the_real_opener`: replaces
  `desktop.open` with a recorder before calling `build`, so nothing is really opened; checks the screen's targets are
  `LocalTargets` for that host, that the window's last button reads `Shut down`, and that the core's Configure and View screenshots
  reach the opener `Screen` took by default, as `Target("edit", <host.settings_file("core")>)` and
  `Target("folder", <host.folder>/recordings, make=True)`. That last check shows the default opener is `desktop.open` itself.

Both tests were seen failing with `targets=LocalTargets(host)` taken out of `run.py:36`, and passing with it.

### tests/test_host_settings.py (was "Edits waiting")

`test_a_hidden_plugin_still_gets_states_and_clicks` looked for `"counter: on"`, the old toolbar's on/off button, which is now a row
of the settings window. Applied as written out: `flat` imported (`:297`), a nested `row(view)` that opens the window and finds the
counter's row (`:307-310`), and the check `row(view).detail == "on, hidden"` (`:326`). The nested `row` hides the module's
`row(host, name, start)` only inside this test, which does not use that one.

### Documents (was "Document edits waiting")

Applied to the files as they are now; the screenshot limit's and the deal labels' text is kept in each.

- `docs/capabilities/tools/overlay/description.md:1`: Capture is "in the settings window"; the closing "and a button shuts
  LeafPeek down" became the sentence on what is at the top of the game (handle, Settings, Hide). The screenshot limit's sentence
  on `screenshots_kept` and `debug_pictures_kept` is unchanged. `tcw capabilities set` cannot write a description, so the file
  was edited directly.
- `docs/design.md:1202` (12.5): the settings window opens the settings files.
- `docs/design.md:1338` (12.8): the toolbar's handles, and `Button.detail`. The new paragraph on the toolbar and the settings
  window is at `:1341`, after the line "Only Mac has one so far. …" rather than before it as written out: placed before it, that
  line would have read as being about the settings window instead of the overlay. The deal labels' `Text.background` sentence at
  the start of 12.8 is unchanged.
- `README.md:124`: the sentence on the buttons, keeping the screenshot limit's "the newest 1000 captures without a category are
  kept unless the `screenshots_kept` setting says otherwise".

The spec's "Documents" list is now all done: design 12.8, `docs/plugins.md`, the README, `docs/displays.md`, and the records.

## Records changed

- New: `docs/capabilities/tools/settings-window/` (Partial; Gaps: Mac only, Windows commands tested with stand-ins, no settings
  edited inside the window; Subject: `settings-window`, `setting`), and `docs/taxonomy/settings-window/` (Vocabulary).
- Changed: `docs/capabilities/host/manage-apps/description.md` (one sentence: started, stopped, shown and hidden from the settings
  window, its settings file and log opened from there).
- Changed afterwards: `docs/capabilities/tools/overlay/description.md` (above). `apps/overlay` is not changed, as the spec says.
- The project declares no Documentation Sync entries (`tcw work docs`: none), so the documents changed are those the spec's
  "Documents" names.

## Results (run just now, after everything above was applied)

- `.venv/bin/pytest -q`: 1598 passed, 4 skipped, no failures, in 615.78 s. Before any change of this item, the suite was 1521
  passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The guard in `tests/conftest.py` refused nothing: no test failed on it and it printed nothing at the end. Nothing in
  `~/LeafPeekData` is newer than the start of the run. Nothing was opened in Finder, an editor or a browser: `subprocess.Popen`,
  `_start`, `desktop.open` and the screens' openers were recorders in every test. The Mac canvas tests put windows on the screen
  for a moment, over a made-up game window, and close them.

## For review

- The combined change of this item and the deal labels item to `leafpeek/overlay.py` and `leafpeek/platform/mac/overlay.py`
  (spec, Risks) is the orchestrator's to have reviewed.
- Known effect noted by the plan, kept: a `started: true` still queued at shut down writes the file and may start that plugin only
  for it to be ended at once.
- Unchecked until QA: whether a mouse-down on a non-activating panel brings it in front of the others for one frame (plan,
  Risks); the window's look on the real screen; clicks and wheel turns over the game.
