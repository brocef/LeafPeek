# Plan: a movable settings window on the overlay

Follows the spec beside this folder (`spec/spec.md`, with its Decisions and "Changes after spec review 1"). Criterion
numbers below are the spec's acceptance criteria.

## Before starting

- **This item starts only after both of these have landed** (both are already recorded as its blockers):
  - the **configuration** item (`…-configuration-for-the-core-and-each-plugin-files-made-with-their-defaults-at-start-per-user-on-a-hosted`,
    its `plan/plan.md`). This plan uses, by those names: the display message
    `{"type": "setting", "owner", "name", "value"}` (owner `"core"` for the core); the view's `settings` (with
    `text_size` and `capture_delay`) and each plugin's `shown` and `started`; `Host(..., settings_folder=...,
    local=True)` as `leafpeek run` builds it; `leafpeek_folder()` in `leafpeek/frames/data.py`; and its changes to
    `leafpeek/host/screen.py` (step 8 there: the text size and delay read from the view, the "remember the value last
    sent for a second" rule for quick clicks, plugins with `shown` false drawing nothing). The toolbar this plan shrinks
    is the toolbar as that item leaves it.
  - the **logs** item (`…-keep-the-core-s-and-each-plugin-s-logs-in-files-that-the-settings-window-can-open`, its
    `plan/plan.md`). This plan uses `leafpeek/host/logs.py`: `where(owner, host=None) -> tuple[Path | None, str]`
    (its decision 7: the log file, or the logs folder when the file does not exist yet, with an empty text; or None and
    "The logs are on the computer that runs LeafPeek's core." with no host) and `shown(path)` (the home folder written
    as `~`); and `<data folder>/logs/overlay.log`, which that item's step 11 opens for `leafpeek overlay`, so a warning
    on the `leafpeek` logger there lands in `overlay.log`.
- Before step 1, read both items' code as landed and check those names still hold. If one differs, use the landed name
  and say so in this item's implement notes; do not add a second way of doing the same thing.
- **Files shared with other items**, called out where each step changes them:
  - `leafpeek/overlay.py` and `leafpeek/platform/mac/overlay.py` (steps 2 and 3) are also changed by the **deal
    labels** item (`…-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-…`: `Text` gains `background`,
    drawn by `OverlayView._draw`). The logs item's step 7 also changes `leafpeek/overlay.py:102` (the message when a
    button fails). Do not change these files while another item is changing them; whichever lands second keeps the
    other's change (in particular, step 3's shared drawing function must draw the deal labels' `background` if that
    item is in). When both this item and the deal labels item have landed, the orchestrator has their combined change
    to these two files reviewed together (spec, Risks).
  - `leafpeek/host/host.py` (step 6: `Host.stop` handles the queued messages) is changed by the configuration item
    (the `setting` message in `_step`) and the logs item (`Host.stop` writes "shut down" and removes its handlers).
  - `leafpeek/tools/run.py` and `leafpeek/tools/overlay.py` (step 8) are changed by both earlier items.
  - `leafpeek/host/screen.py` (step 7) is changed by the configuration item's step 8 first.
- **Work going on elsewhere.** Another agent is changing `leafpeek/plugins/market_analyzer/` and
  `leafpeek/builtin/player_shop.py`. This plan changes neither; leave them and their tests alone and do not commit
  them with this item.
- After every step: `.venv/bin/pytest` passes, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Decisions this plan makes (the spec left them open)

1. **Where the code goes.**
   - `leafpeek/desktop.py` (new; the spec's proposal): the helper that opens a place. Holds `Target` (below) and
     `open(target, report, system=None)`.
   - `leafpeek/host/targets.py` (new): what each button opens, local or remote. Named "targets" because `Screen`
     already uses `_places` for where groups were dragged.
   - `leafpeek/host/settings_window.py` (new): the window's layout and its own state (open or closed, chosen plugin,
     first row shown). `leafpeek/host/screen.py` keeps the toolbar, the panels, the capture timing, the notices, and
     the saved places, and asks the window for its `Dialog`. `screen.py` is 267 lines today (after the configuration item's
     changes); the window would about double it.
2. **`Target`** is a frozen dataclass in `leafpeek/desktop.py`: `kind` (`"show"` a file selected in the file browser,
   `"folder"`, `"edit"` a file, `"web"` an address), `where` (an absolute path as text, or the address), `missing` (the
   sentence to report when the file or folder does not exist; empty means `<shown path> does not exist`), and `make`
   (true for a folder LeafPeek may make first, the screenshots folder).
3. **`Targets`** (in `leafpeek/host/targets.py`) has `local: bool` and one method,
   `where(what, owner) -> Target | str`, where `what` is `"configure"`, `"logs"`, `"screenshots"` or `"report"` and
   `owner` is `"core"` or a plugin's name; a `str` answer is a sentence to show instead. `LocalTargets(host)` (the
   settings folder is `host.settings_folder`, already absolute, `leafpeek/host/host.py:41`; no second path is passed)
   and `RemoteTargets()`. `ISSUES = "https://github.com/brocef/LeafPeek/issues"` is defined there once.
   `RemoteTargets` answers Configure with `"The settings are on the computer that runs LeafPeek's core."` and Open
   logs with the text of `logs.where(owner)` (no host), so the logs sentence is written in one place.
4. **`Screen`'s new arguments**, keyword-only so current callers keep working:
   `Screen(send, file=None, capture=None, *, targets=None, opener=desktop.open)`. `targets` defaults to
   `RemoteTargets()` (the safe answer: no paths); `leafpeek run` passes `LocalTargets`. `opener` is replaced by a
   recorder in tests (criterion 14). Whether Shut down reads `Shut down` or `Close overlay` comes from
   `targets.local`.
5. **Notices from the helper.** `Screen` owns a `queue.SimpleQueue`; its `put` is the `report` function given to the
   helper, from the main thread or the waiting thread. `Screen.shapes` empties it each time it draws, before its
   early return for the hidden state; the newest text is shown for 10 seconds, counted from when `shapes` takes it
   out of the queue (`report` is a bare `put(text)`, so no arrival time exists), in the window's notice row while the
   window is open, otherwise in the toolbar's notice line. A sentence answered by `Targets` goes through the same queue.
6. **The window's layout numbers**, all in pixels of the interface and multiplied by the view's `scale` (never by the
   text size): width 300; rows 20 high; letters 11 high; 4 of padding,
   inside each row (text starts 4 from a row's left edge and the 20 already includes it, so no padding is added between
   rows or at the window's edges); a separator 8 high. From the top: title bar,
   `Plugins`, 5 list rows, 3 problem rows, 2 plugin-button rows, separator, `LeafPeek`, text size, Capture (local
   only), View screenshots / Configure / Open logs (View screenshots local only), Report issue / Hide all drawings,
   Shut down, notice: 388 locally (12 rows to the separator, 240; the separator, 8; 7 rows after it, 140). Remotely
   368: the Capture row is not drawn; View screenshots is not drawn either, but it shares its row with Configure and
   Open logs, so that row stays. Text is cut to fit by counting letters at `LETTER` (0.62, `screen.py:23`) of the
   letter size, as `Screen._width` already does; nothing measures real fonts.
7. **Where it first opens**: at the toolbar's left end, 22 below its top (the toolbar is 18 high). Its place is saved
   under the group `core` in the same `_places` dictionary as the other groups, by the same drag function as the
   handles (step 7 makes `Screen._handle`'s drag function a method of its own so the title bar can use it).
8. **How the Mac canvas orders its windows.** Today each button window is put directly above the drawing window, so
   the first button in the list ends up highest. The `Dialog`'s window is put directly above the highest of those (the
   first button's window, or the drawing window when there are no buttons), and each of the `Dialog`'s button windows
   directly above the `Dialog`'s window. All stay on the drawing window's level, so when something covers the game
   the whole overlay lies below it as now (`mac/overlay.py:139-141`). No new level is used.
9. **How the Mac drawing is checked without the game.** The canvas is driven directly, not through `Overlay`:
   `tests/test_mac_overlay.py` (new) makes a `MacCanvas`, replaces `windows.window_info`, `windows.windows_above` and
   `windows.is_covered` (in `leafpeek/platform/mac/windows.py`) with stand-ins that say a made-up game window is on
   screen and uncovered, and calls `show` with a `GameWindow` placed on the main screen. It then reads the panels back
   (frames, `ignoresMouseEvents()`, `orderedIndex()`), and draws single views into a bitmap
   (`bitmapImageRepForCachingDisplayInRect_` and `cacheDisplayInRect_toBitmapImageRep_`) to look at pixels. The file
   is skipped off the Mac (as `tests/test_mac_windows.py:11` is) and when `AppKit.NSScreen.screens()` is empty (no
   window server, for example over SSH). It puts windows on the screen for a moment while it runs; they are closed at
   the end of each test. How it looks over the real game, and clicks reaching or not reaching the game, stay QA
   (Verification).

## Steps

### 1. The helper that opens a place

- `leafpeek/desktop.py` (new):
  - `Target` (decision 2).
  - `open(target, report, system=None)`; `system` defaults to `sys.platform` (`"darwin"`, `"win32"`, anything else).
    It returns at once in every case.
  - **Before opening**: for `show` and `edit`, a file that does not exist is reported with `target.missing` (or
    `"<shown path> does not exist"`) and nothing is started; for `folder` with `make`, the folder is made
    (`mkdir(parents=True, exist_ok=True)`) and an `OSError` is reported as `"<shown path> could not be made: <reason>"`;
    a `folder` without `make` that does not exist is reported like a missing file.
  - **Commands.** Mac: `["open", "-R", file]`, `["open", folder]`, `["open", "-t", file]`, `["open", address]`.
    Windows: `show` is the single command line `explorer /select,"<file>"` (a `str`, passed to `subprocess` without a
    shell); `folder`, `web` and `edit` call `os.startfile`; for `edit` an `OSError` falls back to
    `["notepad.exe", file]`; for the others an `OSError` is reported with its reason. Other systems: report
    `"Opening files is not supported on this system yet."`.
  - **Starting.** One module function `_start(command)` returns
    `subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)` (never
    `shell=True`); `_startfile` is `getattr(os, "startfile", None)`. Tests replace both. An `OSError` from `_start` is
    reported with its reason.
  - **Waiting.** A daemon thread calls `communicate(timeout=10)`; on `TimeoutExpired` it stops waiting and reports
    nothing. A code other than 0 from `open` reports the first line of what it printed (or `"open stopped with code
    N"` when it printed nothing). Explorer's code is ignored. The thread logs each failure itself with
    `logging.getLogger("leafpeek").warning`, paths written with `logs.shown`; `report` is only ever a queue's `put`.
  - `webbrowser` is not imported.
- `tests/test_desktop.py` (new): criterion 15, every sentence of it, with `_start` and `_startfile` replaced by
  recorders and `system` set to `"darwin"`, `"win32"` and `"linux"` in turn:
  - the four Mac commands, each a list, and `shell` never given;
  - Windows: `explorer /select,"C:\Users\A B\Logs, old\core.log"` exactly, as one `str`, for that path (the test
    passes the path as text, so it runs on the Mac); `os.startfile` for a folder, a file to edit and an address;
    `["notepad.exe", path]` when the stand-in `startfile` raises `OSError` for a file to edit;
  - every `_start` call made with `stdin=DEVNULL`, `stdout=PIPE`, `stderr=STDOUT` (the recorder checks the real
    `_start`'s arguments by replacing `subprocess.Popen` instead, in one test);
  - a stand-in process exiting with 1 for `explorer` reports nothing; one exiting with 1 for `open`, printing
    `"The file /x does not exist.\nmore"`, reports `"The file /x does not exist."` (wait for the thread with a
    timeout in the test) and logs it (`caplog`);
  - a missing file to edit with `missing` set reports that sentence and starts nothing; a missing folder with `make`
    is made and then opened; a folder that cannot be made (its parent a file) is reported;
  - a stand-in process whose `communicate` blocks until the test releases it: `open` returns in under 0.5 seconds;
  - `"linux"` reports the "not supported" sentence;
  - a path with a space, a quote and `$` reaches the Mac recorder unchanged as one list item.
- Done when: those tests pass. Nothing uses the module yet. Design section 2 check: `.venv/bin/leafpeek check-rules
  leafpeek/` still exits 0 (the helper starts the player's own programs and posts no events).

### 2. The new shape and `Button.detail` (shared file: `leafpeek/overlay.py`)

- `leafpeek/overlay.py`:
  - `Button` gains `detail: str = ""` (checked as text, like `text`), after `drag` so that no positional call changes.
  - `Dialog(x, y, width, height, contents: tuple = ())`, a frozen dataclass beside `Box`, `Line`, `Text`, `Button`:
    numbers checked as the others' are; `contents` turned into a tuple; each item must be a `Box`, `Line`, `Text` or
    `Button` (a `Dialog` among them raises `ValueError("a Dialog cannot hold another Dialog")`, anything else
    `TypeError`). Its docstring says it takes every click inside its rectangle, is drawn above every other shape, and
    is for LeafPeek's own overlay.
  - `Shape = Box | Line | Text | Button | Dialog`.
  - `Overlay._shapes`: the wrong-shape message becomes `"… is not a Box, Line, Text, Button or Dialog"`; a list with
    more than one `Dialog` raises `ValueError("only one Dialog can be drawn at a time")`, drawn as the one red line and
    logged once, as today.
  - The module docstring: clicks on buttons and dialogs do not reach the game.
- `leafpeek/platform/base.py:139`: the `Canvas` docstring says what the spec's "The canvas contract changes" says
  (clicks through except on `Button` and `Dialog` shapes; never takes the keyboard; a `Dialog` and its contents above
  everything else, its background first, then its boxes, lines and text, then its buttons; a `Button`'s `detail` at
  its right).
- `tests/test_overlay.py`: criterion 17 (a `Dialog` holding a `Dialog` raises `ValueError`; an `Overlay` whose
  drawing returns two `Dialog`s draws one red line naming the rule and logs once over two steps; a shape of another
  kind gives the line naming `Box, Line, Text, Button or Dialog`; `Button(...)` without `detail` has `""`).
- `tests/test_plugins.py`: criterion 18 (a plugin's drawing message with `{"shape": "dialog", "x": 0, "y": 0,
  "width": 10, "height": 10}` is refused by `Drawing.of`, and through a running test plugin nothing of that drawing
  reaches the view; `SHAPES` in `leafpeek/plugin.py:33` is unchanged).
- Done when: those tests pass. Nothing draws a `Dialog` yet, so the Mac canvas is not reached with one.

### 3. The Mac canvas draws the `Dialog` and `detail` (shared file: `leafpeek/platform/mac/overlay.py`)

- `leafpeek/platform/mac/overlay.py`:
  - The body of `OverlayView._draw` becomes a module function `_draw(shape, scale, dx=0, dy=0)` used by both views
    (with the deal labels' `background` if that item is in). `OverlayView` draws every shape that is not a `Button`
    or a `Dialog`.
  - `ButtonView.drawRect_`: with `detail`, `text` is drawn 4 × scale from the left and `detail` 4 × scale from the
    right, both centred in height; without it, as today.
  - `DialogView` (new `NSView`): flipped; draws its rectangle filled `#202830` at 0.92 with a `#a0b0c0` border, then
    its contents' boxes, lines and text placed relative to its own corner; `acceptsFirstMouse_` true; `mouseDown_`,
    `mouseDragged_`, `mouseUp_` and `scrollWheel_` do nothing (so a click on the background or a wheel turn is taken
    and dropped).
  - `MacCanvas`: one `Dialog` panel (made on first use, `_panel(DialogView…, clicks=True)`) and a second list of
    button panels for the `Dialog`'s buttons. `show` splits the shapes: the `Dialog` (at most one; step 2 refuses
    more), ordinary buttons, and the rest. The `Dialog`'s panel gets its rectangle in screen points (as button panels
    are placed today), the drawing window's level, and is ordered by decision 8; its buttons are placed and ordered
    above it. This ordering is done on **every** `show()`, after `_show_buttons`: that function puts every ordinary
    button panel back directly above the drawing panel each frame (`mac/overlay.py:150-163`), so ordering the `Dialog`
    once would be undone on the next frame. With no `Dialog`, its panel and its button panels are ordered out. `hide`
    and `close` include them.
- `tests/test_mac_overlay.py` (new; decision 9):
  - a `Dialog` with a title `Button`, a `Text` and two `Button`s, shown with three ordinary `Button`s whose places lie
    under it: the `Dialog`'s panel takes the mouse, has the `Dialog`'s rectangle on the screen, and its
    `orderedIndex()` is smaller (nearer the front) than every ordinary button panel's; each of its button panels is
    nearer the front than it; the drawing panel still ignores the mouse; and the same order holds after `show` is
    called a second time with the same shapes;
  - shown again with no `Dialog`: its panel and button panels are not visible; `hide` and `close` leave none visible;
  - `DialogView`: `acceptsFirstMouse_` is true, and `mouseDown_`, `mouseUp_` and `scrollWheel_` with `None` raise
    nothing and call nothing;
  - drawing into a bitmap: a `DialogView` 100 × 60 shows its dark fill in the middle and its border colour at the
    edge; a `ButtonView` 200 × 20 for `Button(text="Debugger", detail="on")` has white pixels in its right-hand fifth
    and none in the middle tenth, and without `detail` it has white pixels in the middle (the centred text as today).
- Done when: those tests pass on the Mac (and are skipped elsewhere). Nothing sends a `Dialog` yet.

### 4. What each button opens: local and remote targets

- `leafpeek/host/targets.py` (new; decision 3):
  - `LocalTargets(host)`, `local = True`, reading the settings folder from `host.settings_folder`:
    - `configure`: `Target("edit", <host.settings_folder>/core.yaml)` for `core`, `<host.settings_folder>/plugins/<name>.yaml`
      for a plugin, with `missing` = `"<shown path> does not exist; LeafPeek writes it within a few seconds, or the
      log says why it cannot"`;
    - `logs`: `logs.where(owner, host)`: a file gives `Target("show", file)`, a folder `Target("folder", folder)`;
    - `screenshots`: `Target("folder", data.recordings_folder(), make=True)`. If the screenshot limit item has
      landed by then and gives captures a folder of their own (look in `leafpeek/frames/` for its function), use that
      folder instead, and say so in the implement notes;
    - `report`: `Target("web", ISSUES)`.
  - `RemoteTargets()`, `local = False`: `report` as above; `configure` the settings sentence; `logs` the text of
    `logs.where(owner)`; `screenshots` is never asked (the button is not drawn) and answers the logs-style sentence
    `"The captures are on the computer that runs LeafPeek's core."` if it is.
- `tests/test_targets.py` (new): each answer above for `core` and a plugin, with a `Host` made in a temporary folder
  (its `settings_folder` and logs paths); a remote answer is never a `Target` except for `report`, and
  no remote answer holds a path.
- Done when: those tests pass. Nothing uses the module yet.

### 5. The window's layout, on its own

- `leafpeek/host/settings_window.py` (new):
  - `SettingsWindow`: state `open` (false), the chosen plugin's name, the first row shown; `toggle()`, `close()`,
    `choose(name)`, `scroll(by)` (never past either end).
  - `dialog(left, top, scale, plugins, controls) -> Dialog`, where `plugins` are the screen's `Shown` plugins (with
    `shown` read as true when the view leaves it out) and `controls` is a small frozen dataclass from `Screen` holding
    what the window shows and the functions its buttons call: text size, delay, whether Capture is drawn, the Capture
    button's text (`Capture` or `Cancel capture`), the Shut down button's text, the notice text, and the functions for
    close, drag (the title bar's), choose, scroll, start/stop, show/hide, open (with `what` and `owner`), resize,
    capture, set delay, hide all, shut down. The window decides layout and texts only; `Screen` decides what happens.
  - Layout by decision 6, the plugin rows by the spec's table (`on`, `on, hidden`, `off: ` and the problem cut with
    `…` to fit the row beside the title, `off`), `▸ ` before the chosen title, ▴ and ▾ at the list's right only with
    more than five plugins, `No plugins are running.` and no plugin buttons with none, the chosen plugin's problem in
    red (`RED`) wrapped by words into at most three rows, the third ending in `…` when cut, the percentage
    `round(text_size × 100)%`, the delay `N s`. When the chosen plugin is gone from `plugins`, the first is chosen.
- `tests/test_settings_window.py` (new), calling `dialog` directly with recorded functions:
  - criterion 3's layout half: every content shape inside the `Dialog`'s rectangle; width 300 × scale at scales 1 and
    2; the `Dialog`'s height and the place of every button from Configure to Shut down equal for 0, 1, 5 and 7 plugins
    and for a chosen plugin with no problem, a one-row problem and a five-row problem; the five-row problem shown in
    three rows, the last ending in `…`; nothing depends on a text size (the function is not given one except to print
    the percentage: 0.6 and 2.5 give the same rectangles);
  - criterion 5 (the four states' `text` and `detail`, the first chosen, `choose` moves `▸`, the chosen problem under
    the list);
  - criterion 6 (seven plugins: five rows, ▴ and ▾; ▾ twice shows the third to the seventh; a third ▾ changes nothing;
    ▴ goes back one; five plugins: neither; none: the sentence and no plugin buttons; the `Dialog` has no wheel
    function, since the shape has none);
  - criterion 9's drawing half (plugins without `shown` or `started`, `on` true → `on`, `Stop`, `Hide`; `on` false →
    `off`, `Start`);
  - the window's height is 388 × scale locally and, with Capture not drawn (remote), 368 × scale: the Capture row and
    View screenshots are absent, Configure and Open logs keep their row, and both heights hold whatever the plugins.
- Done when: those tests pass. `Screen` does not use the window yet.

### 6. `Host.stop` handles the messages still queued (shared file: `leafpeek/host/host.py`)

- `leafpeek/host/host.py`: the loop that empties `self._messages` at the start of `_step` (with the configuration
  item's `setting` branch) becomes a method of its own, `_handle_messages()`, called by `_step` and by `stop()` after
  the thread has been joined and before `self._plugins.close()`. Each message is handled as `_step` handles it, each in
  its own `try` so one failure is logged and the rest still handled. Keep the logs item's lines in `stop` where they
  are (its "shut down" line after the plugins end).
- `tests/test_host_settings.py` (the configuration item's file) or `tests/test_host.py`: criterion 13 (a `Host` with a
  test plugin, sent `{"type": "setting", "owner": <plugin>, "name": "shown", "value": False}` and stopped without
  ever being started, has `shown: false` in that plugin's file when `stop()` returns; and the same with a started host
  whose `send` and `stop` follow each other at once).
- Done when: those tests pass. Known effect, noted for review: a `started: true` still queued at shut down writes the
  file and may start that plugin only for it to be ended at once; the spec asks for every queued message to be handled
  as `_step` handles it.

### 7. The toolbar shrinks and `Screen` draws the window (`leafpeek/host/screen.py`)

- `leafpeek/host/screen.py`:
  - the new arguments of decision 4, the queue of decision 5, and a `SettingsWindow`;
  - the toolbar: handle, `Settings` (toggles the window), `Hide`/`Show`; when hidden, the handle and `Settings` stay
    beside `Show`; the notice line as today plus the helper's notice while the window is closed;
  - pressing `Settings` while everything is hidden shows everything again (the same as `Show`) and opens the window;
  - `shapes` empties the report queue before its early return for the hidden state, so reports never pile up while
    hidden;
  - the window drawn last (`found + [dialog]`) when open and not hidden, placed at its saved `core` place or decision
    7's, kept inside the picture with `_inside` on both axes (which puts the top-left corner at 0 when the picture is
    smaller);
  - the actions: Start/Stop and Show/Hide send `setting` messages for `started` and `shown` (value `not on` and
    `not shown`); − and + send the core's `text_size` worked out as the configuration item does (its decision 6) and
    clamped to `SIZES`; ▾, ▴ and the delay send `capture_delay`; Capture keeps today's timing and, with a delay above
    0, closes the window; Hide all drawings is `_toggle` to hidden and closes the window, as the toolbar's Hide now
    also does; Shut down keeps `_shut_down`'s two clicks with the text from `targets.local`; Configure, Open logs, View
    screenshots and Report issue call `targets.where(...)` and then `opener(target, queue.put)`, or put the sentence
    in the queue;
  - every button that used to send `turn` or `text_size` from the toolbar is gone; no `turn` message is sent.
- `tests/test_host.py`: the `Display` helper gains a `press` that also looks inside a `Dialog`'s contents, and takes
  `targets` and `opener`. Replace the tests the change makes wrong (`:48` shutting down, `:61` hide/text size/turning
  off, `:184` buttons not moving, `:228` text size remembered, `:337` the capture button, `:348` the delayed capture;
  line numbers as of the configuration item's version, re-find them by name) with tests of the new behaviour, and
  add:
  - criterion 1 (closed: exactly the handle, `Settings` and `Hide` of its own, plus panel buttons and handles and the
    notice; none of `−`, `+`, `Capture`, `Shut down`, `<title>: on`);
  - criterion 2 (Settings gives one `Dialog` with a `✕` button; Settings again, or `✕`, removes it; a new `Screen`
    has none);
  - criterion 3's screen half (the `Dialog` is the last shape; its width and height do not change when the view's
    `text_size` goes from 0.6 to 2.5);
  - criterion 4 (dragging the title bar by (40, 30) moves every window shape by (40, 30) × scale; after the drag ends
    `overlay.json` has the place under `core` for that picture size; a new `Screen` on the file opens there; with a
    picture smaller than that place allows, the top-left corner is inside the picture);
  - criterion 7, criterion 8 (`100%`; + sends 1.15; at 2.5 + sends 2.5; at 0.6 − sends 0.6), criterion 9 through
    `Screen` (a view with no `settings` draws `100%` and `0 s`), criterion 10 (local: delay 0 captures at once and the
    window stays open; view `capture_delay` 3 closes it, `Capture in 3` in the toolbar notice, the picture taken after
    3 seconds with a fake clock; Settings then `Cancel capture` cancels; ▴/▾ send `capture_delay` within 0 to 30; the
    delay's own button sends 0; no `capture` → neither Capture nor View screenshots), criterion 11, criterion 12's
    screen half (one press reads `Click again to shut down`; a second within 4 seconds sets `shut_down`; one after 5
    does not; with `RemoteTargets` the button reads `Close overlay` and the same two presses set `shut_down` and send
    nothing);
  - criterion 14 (a local `Screen` with `LocalTargets` and a recording `opener` asks for each target in the spec's
    list; a `Screen` with `RemoteTargets` asks the opener only for the issues address, its Configure and Open logs
    put the sentences in the window's notice, and no message it sent holds a path);
  - a view with a plugin `shown: false` draws none of its shapes or panel (the configuration item's rule), and its
    row reads `on, hidden` with `Show`;
  - the notice rule (decision 5): a report put in the queue shows in the window's notice row while open, in the
    toolbar notice when closed, and is gone 10 seconds of the fake clock after the `shapes` call that took it; a report
    put while hidden is taken out of the queue by that call (the queue is empty afterwards);
  - Settings pressed while hidden: the next shapes include the plugins' drawings and panels again, the toolbar reads
    `Hide`, and the `Dialog` is drawn.
- Done when: the whole suite passes, including the configuration item's screen tests (adjusted where they pressed a
  toolbar button that has moved into the window).

### 8. `leafpeek run` and `leafpeek overlay` give the window its targets (shared files: `leafpeek/tools/run.py`, `leafpeek/tools/overlay.py`)

- `leafpeek/tools/run.py`: `Screen(..., targets=LocalTargets(host))`; the settings folder comes from
  `host.settings_folder`, so there is no second path to keep in step with the one given to `Host`. The text
  printed at start says "Settings, at the top of the game" rather than "Shut down at the top of the game".
- `leafpeek/tools/overlay.py`: `Connected` makes its `Screen` with `targets=RemoteTargets()` (the default, written
  out for the reader).
- `tests/test_host.py` (or a new `tests/test_run.py` if `test_host.py` is past 400 lines by then): criterion 12's
  `play` half, using the function the configuration item's step 9 split out to build the host and screen, with a fake
  picture source and `run.Overlay` replaced by a stand-in whose `run(until)` presses Shut down twice through the
  screen it was given and then loops until `until()` is true: `host.stop` is called once (count it with a wrapper),
  `play` returns 0, and no plugin's settings file changed (compare bytes before and after).
- `tests/test_host.py`, next to `test_an_overlay_that_is_connected_only_by_lines`: criterion 16 (a `Connected` with a
  `StringIO` as its output and `desktop._start` replaced by a recorder: pressing Report issue inside the window
  starts `["open", ISSUES]` with `stdin=DEVNULL` and output captured, and the buffer is empty; with the stand-in
  process exiting 1, the failure is logged on the `leafpeek` logger at warning (`caplog`) and the buffer stays empty; and, with the
  overlay's logging set up as `leafpeek overlay` sets it up (the logs item's step 11) in a temporary data folder, that
  warning, sent from the helper's waiting thread, is in `<data folder>/logs/overlay.log` once the thread has finished
  (wait for it with a timeout). The logs item's own test only checks that the file is written, so this checks the
  path from the waiting thread to the file). Also
  criterion 12's remote half: `Close overlay` pressed twice ends `Connected.run` with a stand-in overlay, and nothing
  is written to the buffer.
- Done when: those tests pass, the whole suite passes, and `check-rules` exits 0.

### 9. Documents, records (one block, at the end)

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `AGENTS.md` nor `CLAUDE.md`
has the section). The documents below are those the spec's "Documents" section names.

- `docs/design.md` 12.8: the toolbar (handle, Settings, Hide, notices); the settings window; the `Dialog` shape and
  `Button`'s `detail` as part of what a canvas must draw, with the ordering rule; the changed rule that clicks on
  buttons and on the window do not reach the game, and the keyboard always stays with the game; that the helper
  starts the player's own programs on a click and sends nothing to the game (section 2).
- `docs/plugins.md` line 5: the buttons now in the settings window, and Configure, Open logs and Report issue per
  plugin.
- `README.md` line 112: the same list, shorter.
- `docs/displays.md` ("The overlay for a host somewhere else"): what each window button does there (Configure and
  Open logs say where the files are; no Capture or View screenshots; `Close overlay`), and that its failures go to
  `overlay.log`.
- Capabilities: `tcw capabilities add tools/settings-window` with the spec's wording; `tcw capabilities set` on
  `tools/overlay` (the toolbar shrinks to handle, Settings, Hide) and `host/manage-apps` (started, stopped, shown,
  hidden, its file and log opened from the window). `apps/overlay` is not changed.
- Taxonomy: `tcw taxonomy add settings-window` (Vocabulary), as in the spec.
- `tcw validate`.

## Verification (what the tests cannot check)

- The QA plan comment "after plan review 1" (which replaces the one of 2026-12-08T20:52:41Z) on the owner's Mac with
  the game open. Its items cover the spec's QA criteria: 19 (item 4: no click, drag or wheel turn inside the window
  reaches the game; clicks outside do; typing goes to the game), 20 (item 5: above a plugin's panel, only the window's
  button acts), and 21 (items 7, 8, 9 and 11: Finder, the text editor and the browser open the right things; item 15:
  the same with `data_folder` set to a path holding a space).
- How the window looks (fill, border, `detail` at the right, text fitting its rows) on the real screen at the game's
  sizes: step 3's tests only sample pixels; the look is checked at QA.
- The Windows commands are tested with stand-ins only (spec, Risks); a Windows computer checks them with milestone 6.
- That the window does not cover the game's own windows when another program covers the game (decision 8, same
  level as the rest of the overlay): QA, by putting a Finder window over the game with the settings window open.

## Self-review against the spec

Every criterion has a step: 1 (7), 2 (7), 3 (5, 7), 4 (7), 5 (5), 6 (5), 7 (7), 8 (7), 9 (5, 7), 10 (7), 11 (7),
12 (7, 8), 13 (6), 14 (4, 7), 15 (1), 16 (8), 17 (2), 18 (2), 19 (`check-rules` after every step; QA), 20 (3; QA),
21 (QA), 22 (9, and every step). Goal 6's "never stops the overlay" is criterion 15's last check in step 1. The
spec's "no wheel" non-goal is step 3's `scrollWheel_` and step 5's check. Nothing here adds a keyboard shortcut,
remembers whether the window was open, or edits settings inside the window (Non-goals).

## Risks

- **Step 3 is the riskiest**: window ordering on the Mac. It comes after the shape exists and has its own tests (step
  2), before anything draws a `Dialog`, and is checked by step 3's own tests without the game; a fault shows there,
  not in the player's overlay.
- **Step 3's tests put real windows on the screen** for a moment and need a logged-in session; they are skipped
  without a window server. If they prove flaky on a busy machine, the ordering checks are the ones to keep.
- **Step 7 replaces six toolbar tests at once.** Step 5 has already tested the window's layout on its own, so step 7's
  failures are about wiring.
- **A report while the game is on another desktop** (another macOS Space, so the overlay is not drawn but `Screen.shapes`
  still runs) is taken out of the queue and its 10 seconds run out unseen. It is still in the log. Accepted.
- **Unchecked: a mouse-down on a non-activating panel** might bring that panel in front of the others on its level for
  up to one frame, until the next `show()` orders them again. Not checked yet; QA item 5 (a window button over a
  plugin's panel) is where it would show.
- **Shared files.** Steps 2 and 3 with the deal labels item, step 6 with the configuration and logs items, step 8 with
  both. The combined review of this item and the deal labels item is the orchestrator's, after both land.

## Changes after plan review 1

1. Criterion 21 now has a QA line: a new QA plan comment (replacing the one of 2026-12-08T20:52:41Z) adds item 15, a
   data folder path with a space; the Verification section names the items that cover each QA criterion.
2. `LocalTargets` takes the host only and reads `host.settings_folder` (decision 3, steps 4 and 8, and step 4's test).
3. Decision 6 says the padding is inside each row (so the height stays 388) and gives the remote height, 368; step 5's
   test checks both.
4. Settings pressed while everything is hidden shows everything again and opens the window (step 7, with a test).
5. The `Dialog` and its buttons are ordered on every `show()`, after `_show_buttons` (step 3, with a second-`show`
   check); `Screen.shapes` empties the report queue before its early return when hidden (step 7), and the 10 seconds
   start when the queue is emptied (decision 5). Two risks added: a report emptied unseen while the game is on another
   desktop, and the unchecked question whether a mouse-down brings a panel in front for a frame.
6. Criterion 16: step 8's test also checks that a warning sent from the helper's waiting thread reaches `overlay.log`.
7. Decision 1: `screen.py` is 267 lines now, not 224.

## Changes during implement round 1

1. Decision 6: the notice has three rows, wrapped by words, not one, because one row (42 letters) cuts the spec's own sentence
   for a missing settings file to its first third. The window is 428 high locally and 408 remotely, not 388 and 368.
2. Decision 9: the order of the Mac windows is read from `NSWindow.windowNumbersWithOptions_(0)` (this program's own windows,
   front to back), because `orderedIndex()` answers "not found" for these panels.
3. Decision 3: `LocalTargets` reads a settings file's path from the new `Host.settings_file(owner)` (this item's comment of
   2026-12-09T01:41:28Z), and View screenshots opens `host.folder / "recordings"`, the same folder as
   `data.recordings_folder()` in `leafpeek run`.
