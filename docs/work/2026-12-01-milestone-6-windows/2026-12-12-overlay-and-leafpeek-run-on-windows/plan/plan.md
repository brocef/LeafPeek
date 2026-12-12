# Plan: Overlay and leafpeek run on Windows

**Who does what.** The Windows session (`lp-win`) writes the code on the Windows PC, on the branch `windows-overlay`, pushed to
GitHub after each step. The Mac session reviews each step's diff, runs the Mac checks on it, and commits the TCW records. **No
step needs the owner**, who is away: the build uses windows LeafPeek makes itself (design section 2 allows acting on our own
windows), and the game only when it is already open. Real clicks near the game, 150% scaling and watching for anti-cheat are in
the QA plan (comment of 2026-12-12T18:25) and in the `win-` task step 8 adds.

Each step says where it runs:

- **Mac or Windows**: pure logic, tested with made-up shapes, records and fakes; its tests run on both, and the Mac session reruns
  them in review.
- **Windows**: needs Windows but not the game; shows LeafPeek's own windows on the screen.
- **Windows + game if open**: uses the game only if it is already open. `lp-win` never starts, focuses, moves or closes the game,
  clicks or types anywhere, or sends the game anything; it only looks at windows and takes pictures. If the game is not open,
  the check moves to QA and the implement record says so.

**Nothing in the build sends input.** No step uses `SendInput`, `mouse_event`, `keybd_event`, `PostMessage`, `SendMessage` or
any other way to make a click or key, on any window. Buttons and drags are tested by calling the canvas's window procedure
directly with made-up messages.

**Part 2** (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows) is built at the same
time. Steps 1 to 7 and 9 to 10 do not need it. **Step 8 starts only after part 2 is merged into main and `main` is merged into
this branch**, because `leafpeek run` starts its plugins as child processes, and stopping them on Windows is part 2's. The item
as a whole is not blocked (spec decision 7), so no `--blocked-by` is recorded. Both parts edit
tests/test_os_boundary.py's `ALLOWED` and leafpeek/platform/__init__.py: each removes or adds only its own lines, and the one that
lands second merges the other's.

**Commands on Windows** are for Windows PowerShell 5.1. Each Windows session starts with the temporary folder outside the home
folder, as part 1's plan does (until part 2 settles it):

```powershell
New-Item -ItemType Directory -Force C:\Temp\leafpeek-tests | Out-Null
$env:TMPDIR = "C:\Temp\leafpeek-tests"; $env:TEMP = "C:\Temp\leafpeek-tests"; $env:TMP = "C:\Temp\leafpeek-tests"
```

After every step: `.venv/bin/pytest` passes on the Mac; `leafpeek check-rules leafpeek/` exits 0 on both computers; on Windows
`.venv\Scripts\pytest tests\test_rules.py tests\test_platform_base.py tests\test_os_boundary.py tests\test_desktop.py tests\test_win_*.py`
passes.

## Step 1: check the two unproven points before building on them (Windows)

A scratch script **outside the repository** (in the session's scratch folder; never committed), with ctypes only, and only
windows it makes itself:

1. **Layered windows let clicks through where alpha is 0** (spec decision 2). Make a plain window A (opaque, 600 × 400), and over
   it a full-size layered window B without `WS_EX_TRANSPARENT`, updated with a bitmap that is alpha 0 except a 100 × 40 rectangle
   at alpha 0.85. `WindowFromPoint` (which uses Windows' own hit testing, the same as a click, and is a question, not input) at a
   point inside the rectangle must give B, and at a point outside it A. Repeat with B's rectangle at alpha 1/255 (the smallest
   value) to record where the limit is.
2. **The documentation of spec decision 3.** Read Microsoft's pages for `SetWindowPos`, `GetWindow`, `WM_WINDOWPOSCHANGING`,
   `WM_WINDOWPOSCHANGED`, `GetWindowTextW` (for contrast) and the "Layered Windows" part of "Window Features", and quote the
   sentences that say which window receives which message, what "insert after" means, `GetWindow`'s warning about loops, and the
   layered-window hit-testing rule.
3. Timing: two full-size (2560 × 1440) `UpdateLayeredWindow` calls in a row, median and slowest of 100; GDI text into a DIB
   section and its coverage for a 40-letter text at 12, 24 and 48 pixels.
4. `WM_DPICHANGED`: a per-monitor-v2 window moved by its own process from the first monitor to the second (both 100%) gets
   none; recorded for the 150% QA.

**Done when** the answers are posted as a comment on this item (`tcw work comment`), saying for item 1 whether the controls
window of spec decision 2 is built or the fallback (one layered window per button and one for the settings window), and for
item 2 whether the documentation supports decision 3 as written. If it does not, steps 5 and 6 build decision 3's fallback
(hide while covered) and the comment says so. The script is deleted.

## Step 2: opening a file or folder, and describing the system (Mac or Windows)

- `leafpeek/platform/base.py`: `Started` (a frozen dataclass: `process`, `checked`) and `Opener` (`open(kind, where, start)`, as
  spec decision 5 says, with its docstring: returns what to wait for or `None`; raises `OSError`).
- `leafpeek/platform/mac/desktop.py`: `MacOpener` (the four `open` commands, all checked). No AppKit import.
- `leafpeek/platform/win/desktop.py`: `WinOpener` ("show": `start('explorer /select,"<where>"')`, not checked; "folder", "edit",
  "web": `os.startfile(where)`, looked up when called; for "edit", an `OSError` gives `start(["notepad.exe", where])`, not
  checked). Imports nothing Windows-only at import time.
- `leafpeek/platform/__init__.py`: `opener(system=None) -> Opener | None` (imports the system's module inside the function) and
  `describe(system=None) -> str` (the text after "started, with " in today's line: `Python <version> on <system> (<machine>)`,
  with `macOS <mac_ver>` on `"Darwin"` and `platform.platform(terse=True)` elsewhere).
- `leafpeek/desktop.py`: `_open` asks `platform.opener(system)`; `None` gives `UNSUPPORTED`; the kind's existence checks, making
  a folder, `_run`'s waiting thread and reporting stay. `open(target, report, system=None)` takes the system as
  `platform.system()` names it. Remove `import sys`, `_startfile` and the `os` probe. A `Started` with no process (the system
  opened it itself) reports nothing.
- `leafpeek/host/logs.py`: `started_line` is `f"{what} {leafpeek.__version__} started, with {platform_layer.describe()}"`
  (the LeafPeek platform package imported under a name that is not `platform`); remove `import sys` if unused and the standard
  `platform` import.
- `tests/test_desktop.py`: the system named `"Darwin"`, `"Windows"` and `"Linux"` instead of `"darwin"`, `"win32"` and other;
  the Windows `startfile` replaced by monkeypatching `os.startfile` (with `raising=False`, since the Mac has none) where
  `desktop._startfile` was. Every existing case keeps its assertion.
- `tests/test_platform_base.py`: `describe("Darwin")` starts with `Python ` and contains ` on macOS `; `describe("Windows")` on
  the Mac does not raise (it reads only the standard `platform` module); `opener("Linux")` is `None`.
- `tests/test_logs.py`: the started line is the same text as `logs.started_line` gave before (the expected string built in the
  test from `platform.python_version()`, `platform.mac_ver()` and `platform.machine()`, as test_logs.py:252 checks today).
- `tests/test_os_boundary.py`: remove the five entries for `desktop.py` and `host/logs.py` from `ALLOWED`, and the docstring's
  mention of this part's sites.

**Done when** the tests pass on both computers, and `tests/test_os_boundary.py` passes with those entries gone.

## Step 3: the pure drawing module (Mac or Windows)

- `leafpeek/platform/win/drawing.py` (NumPy only, no ctypes): `Text = Callable` types for `measure(text, font, size) -> (w, h)` and
  `coverage(text, font, size) -> uint8 array (h, w)`; `FIXED = "Consolas"`, `PLAIN = "Segoe UI"`; colours as module constants
  (`BACKING = ("#000000", 0.65)`, `BUTTON = ("#202830", 0.85)`, `DIALOG = ("#202830", 0.92)`, `BORDER = "#a0b0c0"`).
  - `picture(shapes, size, scale, measure, coverage) -> np.ndarray`: a premultiplied blue-green-red-alpha `uint8` array of
    `(height, width, 4)`, drawing boxes, lines and texts in order (spec decision 1), skipping `Button` and `Dialog`.
  - `controls(shapes, size, scale, measure, coverage) -> np.ndarray`: the same for the controls window: every `Button` outside a
    dialog in order, then the one `Dialog` (background, border, its boxes, lines and texts moved to its corner, then its
    buttons).
  - Helpers: `_blend(target, mask, colour, alpha)` (premultiplied "over"), `_outline`, `_line` (one pixel, every pixel between
    the ends in the longer direction), `_text` (backing, then the coverage blended in the text's colour); everything clipped to
    the array.
- `tests/test_win_drawing.py` (runs everywhere): acceptance criterion 2, with a fake `measure` (8 × size-pixel cells per letter)
  and `coverage` (255 over each cell's middle, 0 at its edge).

**Done when** the tests pass on both computers.

## Step 4: hit testing, drags and the covered check, as pure functions (Mac or Windows)

- `leafpeek/platform/win/controls.py` (no ctypes):
  - `hit(shapes, x, y, scale) -> Button | Dialog | None`, searching from the top: the dialog's buttons, the dialog's rectangle,
    then the other buttons in reverse order (the last drawn is on top).
  - `Drag`, a small state object: `press(button, screen_x, screen_y)` calls `button.press()`; `move(x, y, scale)` calls
    `button.dragged(dx, dy, False)` with the movement in the game's pixels; `release(x, y, scale)` and `end()` (a lost capture,
    `hide()`, `close()`) call `dragged(..., True)` once, at the last position; `active` says whether a drag is under way;
    `moved` says whether a move was handled since it was last read (for the wait's early return).
- `leafpeek/platform/win/stacking.py` (no ctypes):
  - `Above`, a record per window: handle, visible, minimized, cloaked, click_through, rectangle (`Rect`).
  - `covered(game_area, above, own) -> bool` (spec decision 3's rules, at least 8 pixels each way) and `reference(above, own)`
    (the first window above the game that is not ours, or `None`), and `walk(start, step, limit=1000)` that follows a `step`
    function upwards until it gives 0, a window that is gone, or the limit.
  - `order(own_above_game: list[int], drawing, controls) -> bool`: whether our two windows already lie directly above the game
    in the right order, so nothing needs moving.
- `tests/test_win_controls.py` and `tests/test_win_stacking.py` (run everywhere): acceptance criteria 3 and 4.

If step 1 chose the fallback (one window per button), `controls.py` also has `windows_for(shapes) -> list[Rect]`, giving each
button's and the dialog's rectangle on the screen in the order they are stacked, with its own test.

**Done when** the tests pass on both computers.

## Step 5: the canvas (Windows; its logic also tested with fakes on the Mac) — the riskiest step

- `leafpeek/platform/win/_system.py`: `own_windows()` (user32: `RegisterClassExW`, `UnregisterClassW`, `CreateWindowExW`,
  `DestroyWindow`, `DefWindowProcW`, `ShowWindow`, `SetWindowPos`, `UpdateLayeredWindow`, `SetCapture`, `ReleaseCapture`,
  `GetMessagePos`, `MsgWaitForMultipleObjects`, `PeekMessageW`, `TranslateMessage`, `DispatchMessageW`, `LoadCursorW`,
  `GetDC`, `ReleaseDC`), `gdi32()` (`CreateCompatibleDC`, `DeleteDC`, `CreateDIBSection`, `SelectObject`, `DeleteObject`,
  `CreateFontW`, `SetTextColor`, `SetBkMode`, `TextOutW`, `GetTextExtentPoint32W`), `kernel32()` (`GetModuleHandleW`), the
  window procedure's callback type (built on first use, like `enum_windows_proc`), and the structures (`WNDCLASSEXW`, `MSG`,
  `BLENDFUNCTION`, `BITMAPINFO`, `SIZE`). In `user32()`: `GetWindow`, `GetWindowLongPtrW`. A comment at the head of
  `own_windows()` says every function in it is called only with windows the canvas made. `DwmGetWindowAttribute` for the cloak
  and frame bounds of windows above the game is already declared.
- `leafpeek/platform/win/overlay.py`: `WinCanvas(system=None)` (`system` gives the three groups, so tests pass fakes):
  - `__init__`, inside `dpi.physical_pixels()`: registers one window class (arrow cursor) and makes the drawing and controls
    windows (spec decision 1's styles), hidden.
  - `_act(name, handle, *arguments)`: the one way any function that changes a window is called; raises `ValueError` for a
    handle not in `self._own`.
  - `show(window, shapes)`: `windows.reason(windows.look(window.id), window.owner)`; a reason → `hide()`; otherwise, inside
    `dpi.physical_pixels()`: redraw each window whose input changed (`drawing.picture` / `drawing.controls`, then
    `UpdateLayeredWindow` with `ULW_ALPHA`, at `window.screen`'s position and size); stack (below); show both with
    `SW_SHOWNOACTIVATE` if hidden.
  - Stacking: read `Above` records with `stacking.walk` from the game (`GetWindow(GW_HWNDPREV)`, `IsWindowVisible`, `IsIconic`,
    `DwmGetWindowAttribute(DWMWA_CLOAKED)`, `GetWindowLongPtrW(GWL_EXSTYLE)`, `DwmGetWindowAttribute(DWMWA_EXTENDED_FRAME_BOUNDS)`);
    not covered → both `HWND_TOPMOST`, controls above drawing; covered → unless `stacking.order` says they are in place,
    `HWND_NOTOPMOST`, then controls after `stacking.reference(...)`, drawing after controls (all `SWP_NOACTIVATE | SWP_NOMOVE |
    SWP_NOSIZE | SWP_NOOWNERZORDER`). If step 1 chose the fallback for decision 3: covered → `hide()`.
  - The window procedure: `WM_MOUSEACTIVATE` → `MA_NOACTIVATE`; `WM_LBUTTONDOWN` → `controls.hit` and `Drag.press` +
    `SetCapture(controls)`; `WM_MOUSEMOVE` → `Drag.move` with `GetMessagePos`; `WM_LBUTTONUP` → `Drag.release` +
    `ReleaseCapture`; `WM_CAPTURECHANGED` → `Drag.end`; right, middle, double clicks and `WM_MOUSEWHEEL` → 0; `WM_DPICHANGED`
    → 0; else `DefWindowProcW`. Each branch inside `try`, logging an exception (`log.exception`, without the button's text) and
    answering 0.
  - `wait(seconds)`: spec decision 1's loop (`MsgWaitForMultipleObjects(0, None, False, ms, QS_ALLINPUT)`, then
    `PeekMessageW(PM_REMOVE)` / `TranslateMessage` / `DispatchMessageW` for each queued message), returning early once
    `Drag.moved` and 0.03 s (`SMOOTH`) have passed.
  - `hide()`: `Drag.end()`, both `SW_HIDE`. `close()`: `Drag.end()`, `ReleaseCapture`, destroy both windows, delete fonts,
    DIB sections and drawing contexts, unregister the class; a second call does nothing.
  - GDI text for `drawing`'s `measure` and `coverage`: one memory drawing context, fonts made with `CreateFontW(-size, ...,
    ANTIALIASED_QUALITY, face)` and kept by (face, size), text drawn white on black into a DIB section of the measured size,
    coverage = the largest of blue, green and red, copied into a NumPy array of its own.
- `leafpeek/platform/win/__init__.py`: `_canvas()` making a `WinCanvas`, and `overlay=_canvas` in `platform()`.
- `tests/test_win_overlay_logic.py` (runs everywhere, with fake `own_windows`, `gdi32`, `user32` and `dwmapi` that record each
  call and its handles, and `windows.look` replaced): acceptance criterion 5; `show` with a game that `reason` says is minimized
  hides both windows; not covered gives two `HWND_TOPMOST` placements; covered gives `HWND_NOTOPMOST` and placements after the
  reference, never naming the game in `SetWindowPos`; unchanged shapes do not call `UpdateLayeredWindow` again; the window
  procedure (called directly) answers `WM_MOUSEACTIVATE` with `MA_NOACTIVATE`, presses and drags a button with made-up
  `WM_LBUTTONDOWN`, `WM_MOUSEMOVE` and `WM_LBUTTONUP` (the fake `GetMessagePos` giving the positions), drops `WM_MOUSEWHEEL`,
  and survives a button whose `press` raises; `close()` twice is safe.

**Done when** the logic test passes on both computers, and on Windows `python -c "from leafpeek.platform import current;
current().overlay().close()"` runs without error and leaves no window (checked with `EnumWindows` for the class's windows).

## Step 6: the canvas on Windows with a stand-in game in another process (Windows)

- `tests/platform_contract/standin_window.py`: a small program (ctypes only; under `tests/`, not `leafpeek/`) that makes a
  1000 × 700 window of class `LeafPeekStandIn` with its own window procedure, which records every message number it receives
  with the time. It reads commands on standard input and answers on standard output, one line each: `start-log`, `log` (the
  messages since `start-log`, as JSON), `minimize`, `restore`, `cloak`, `uncloak` (`DwmSetWindowAttribute(DWMWA_CLOAK)` on its
  own window), `move <x> <y>`, `quit`. Every change it makes is to its own window, from its own process.
- `tests/platform_contract/test_win_overlay.py` (Windows only, `LEAFPEEK_LIVE=1`; its docstring says it needs no game and sends
  no input): starts the stand-in with `subprocess.Popen`, finds it with `WinWindowFinder(window_class="LeafPeekStandIn")`, and
  checks acceptance criterion 6:
  - the canvas's two windows lie exactly on the stand-in's inside (`GetWindowRect` of each), topmost (`GWL_EXSTYLE` has
    `WS_EX_TOPMOST`), controls above drawing (`GetWindow(controls, GW_HWNDNEXT) == drawing`);
  - a Tk window the test makes over half the stand-in: after `show`, `GetWindow(stand-in, GW_HWNDPREV)` is the drawing window,
    and the walk upwards meets the controls window, then the Tk window; moving the Tk window away makes both topmost again;
  - **no message to the stand-in**: with the cover in place, `start-log`, then 20 `show` calls and `wait(0.1)` each, switching
    the cover on and off between them by moving the test's own Tk window, then `log`: the stand-in received no message. Messages
    Windows sends to every top-level window at once (`WM_SETTINGCHANGE`, `WM_DISPLAYCHANGE`, `WM_DEVICECHANGE`,
    `WM_THEMECHANGED`, `WM_TIMECHANGE`) are reported by name and make the test retry once rather than fail. If the stand-in
    receives any other message, decision 3 is not confirmed: the test fails, and step 5 changes to the fallback (spec decision 3);
  - the foreground window (`GetForegroundWindow`, a question) is the same before and after each check;
  - `minimize`, `cloak` and `quit` make `show` hide both windows; `restore` and `uncloak` bring them back;
  - `move` to the second monitor (skipped with a reason when there is only one) moves both windows with it at the next `show`;
  - part 1's `WinFrameSource` grab of the stand-in, with a 200 × 200 box drawn by the canvas over its middle, has no pixel of
    the box's colour (the stand-in's inside is one known colour);
  - `wait(0.5)` returns within 0.6 seconds; `close()` leaves no window of class `LeafPeekOverlay`.
  The stand-in is stopped with `quit`, and `Popen.kill()` if it does not end within 2 seconds.

**Done when**, on Windows:

```powershell
$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract\test_win_overlay.py tests\platform_contract\test_win_own_window.py
Remove-Item Env:LEAFPEEK_LIVE
```

passes, each skip named with its reason in the implement record, and the "no message" result (with any broadcast seen) is
quoted there for the rules review.

## Step 7: the overlay end to end without plugins (Windows; Windows + game if open)

- `tests/platform_contract/test_win_overlay.py` gains one test: `Overlay(draw, platform=<current() with its finder set to
  WinWindowFinder(window_class="LeafPeekStandIn")>)` with `Screen`'s shapes for a made-up view (as tests/test_overlay.py builds
  them), run for 3 seconds with `until`: the toolbar, a panel and the open settings window are drawn (the controls bitmap has
  alpha above 0 where the Settings button and the dialog are, and 0 elsewhere), and the run ends with no window of ours left.
- If the game is open: `lp-win` runs `.venv\Scripts\leafpeek overlay` with a made-up view on its standard input (one `view` line
  as `leafpeek run`'s host would send, built from tests/test_overlay.py's helper) for 30 seconds, and checks without touching
  the game: the overlay's windows lie over the game's inside; `GetForegroundWindow()` is the game's window before and after; a
  `WinFrameSource` grab of the game shows none of the toolbar. It also records the game's picture rate (part 1's WGC session,
  pictures counted for 10 seconds) with the overlay and for 10 seconds after it ends. The frames are only counted, never kept.

**Done when** the test passes on Windows and, if the game was open, the results are posted as a comment (or the comment says
the game was not open, and those checks are left to QA).

## Step 8: `leafpeek run` end to end, and the first `win-` task (Windows; Windows + game if open) — waits for part 2

Starts only when part 2 is merged into `main` and `main` is merged into `windows-overlay` (its child processes and graceful
stop). Then:

- Without the game: `.venv\Scripts\leafpeek run` and `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run` each start,
  print "Running with ...", and, stopped after 20 seconds the way part 2 provides for stopping `leafpeek run` gracefully from
  another program (Ctrl+C's equivalent; nothing is typed into any window), end within 5 seconds; afterwards
  `Get-Process python -ErrorAction SilentlyContinue` lists no process of theirs (compare the list before starting). The core's
  log's first line for each run reads `LeafPeek <version> started, with Python 3.14... on Windows-11... (AMD64)`.
- If the game is open: the same run for 60 seconds, checking end-to-end points 1 and 2 of spec decision 7 as step 7 does, and
  the game's picture rate with and without the run. Nothing is clicked.
- `tasks/win-overlay-keeps-keyboard.yaml`: the task of spec decision 7, written as tasks/shop-scrolling.yaml is
  (`title: Overlay keeps the keyboard`, `work:` this item's full reference, `kind: recording`, `platform: windows`, `amount: 1`,
  `seconds: 120`, and the instructions of decision 7 in plain words). `tests/test_tasks.py` passes with it. `lp-win` then
  watches `%USERPROFILE%\LeafPeekData\tasks\events.jsonl` in the background (docs/recordings.md, "Watching for results"), and on
  the result follows "Using the results": checks the recording for the character moving after each click and drag (the overview
  pictures of `leafpeek recording moments`), notes it in a comment, deletes the result and the task file (docs/recordings.md,
  "Finishing"). Until the owner collects it, the item waits at QA for it with the rest of the owner's QA.

**Done when** the checks without the game pass and are posted as a comment (with the game's, or a note that it was not open),
and the task file is committed.

## Step 9: Documentation Sync and records (Mac or Windows)

AGENTS.md has no Documentation Sync section and the project declares no `work.documentation`; the documents this change must
update follow from AGENTS.md's rule to keep docs/design.md current and from spec decision 8:

- `docs/recordings.md`: "Collection tasks" (on Windows, `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run`) and
  "Watching for results" (Git Bash's `tail -n 0 -F` as written; PowerShell's
  `Get-Content -Wait -Tail 0 "$env:USERPROFILE\LeafPeekData\tasks\events.jsonl"`, which needs the file to exist).
- `README.md`: the intro (README.md:8-9) says capture works on Mac and Windows; "Setup on Windows" says `leafpeek run` works;
  "(Mac only)" goes from README.md:142.
- `docs/design.md`: 5 (`Opener`, `opener()`, `describe()`); 5.3a (an "Overlay" bullet in place of "Not yet: the overlay",
  with spec decisions 1 to 4 in brief, step 1's findings, the Tk note of decision 6, the exclusive-full-screen and wheel gaps;
  "Not yet" keeps hotkeys); 12.8 (Mac and Windows; on Windows one controls window holds every button and the settings window, or
  step 1's fallback); section 2, "How the rules are checked" (the overlay's calls that change a window refuse any window the
  canvas did not make; the stand-in test of step 6); 15 (`platform/win/` in the package layout).
- Capability and taxonomy records, as the spec's "Capability changes" says: `tcw capabilities set` for
  `leafpeek.capabilities/apps/overlay`, `.../tools/overlay`, `.../tools/settings-window` and `.../tools/development-tasks`;
  `tcw taxonomy` for the new Vocabulary term `leafpeek.taxonomy/overlay` and the changed description of
  `leafpeek.taxonomy/platform-layer`. The Development tasks capability's change is recorded only once step 8 has run.

**Done when** `tcw validate` passes and the Mac session has reviewed the wording.

## Step 10: final checks (Mac and Windows)

On the Mac: `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. On Windows: the subset named at the
top, step 6's live tests, step 7's and step 8's checks, and `check-rules`.

## Verification beyond the tests

- **The rules review** (design section 2): a person reads every new file under `leafpeek/platform/win/` against the rules
  before the branch is merged, with step 1's quoted documentation and step 6's "no message" result beside spec decision 3. The
  Mac session asks for it in the review stage and does not merge without it. No dependency is added.
- **What the tests cannot show**: that the real game receives nothing from real use. The review checks that `_act` is the only
  path to a function that changes a window, that the game's handle reaches only question functions, and that `SetWindowPos`'s
  "insert after" is only ever one of ours or `stacking.reference`'s result.
- **Real clicks, 150% scaling, the game keeping the keyboard, the picture rate as the player feels it, and anti-cheat**: the QA
  plan (comment of 2026-12-12T18:25) and the `win-overlay-keeps-keyboard` task.
- Pictures of the game taken in steps 7 and 8 are only counted or compared in memory and are never written.

## Traceability

| Acceptance criterion | Steps |
|---|---|
| 1 Mac tests, scan, imports | 2, 3, 4, 5, 10 |
| 2 drawing | 3 |
| 3 hit test and drags | 4, 5 |
| 4 covered check | 4 |
| 5 only our own windows are changed | 5 |
| 6 live stand-in tests | 1, 6, 7 |
| 7 opening and describing | 2 |
| 8 allow-list emptied of this part's sites | 2 |
| 9 run end to end after part 2 | 8 |
| 10 owner's checks and the `win-` task | QA plan, 8 |
| 11 documents and records | 9 |
