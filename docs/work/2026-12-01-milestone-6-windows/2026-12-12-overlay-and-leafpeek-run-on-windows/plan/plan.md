# Plan: Overlay and leafpeek run on Windows

**Who does what.** The Windows session (`lp-win`) writes the code on the Windows PC, on the branch `windows-overlay`, pushed to
GitHub after each step. The Mac session reviews each step's diff, runs the Mac checks on it, and commits the TCW records. **No
step needs the owner**, who is away: the build uses windows LeafPeek makes itself (design section 2 allows acting on our own
windows), and the game only when it is already open. Real clicks near the game, 150% scaling and watching for anti-cheat are in
the QA plan (the newest comment on this item that starts "QA plan", which replaces the one of 2026-12-12T18:25) and in the
`win-` task step 8 adds. This version takes in plan review 1 (comment of 2026-12-12T18:35, "review 1").

Each step says where it runs:

- **Mac or Windows**: pure logic, tested with made-up shapes, records and fakes; its tests run on both, and the Mac session reruns
  them in review.
- **Windows**: needs Windows but not the game; shows LeafPeek's own windows on the screen.
- **Windows + game if open**: uses the game only if it is already open (steps 7 and 8 only; the owner allowed the Windows
  session to run these over the open game). `lp-win` never starts, focuses, moves or closes the game, clicks or types anywhere,
  or sends the game anything; it only looks at windows and takes pictures. At any sign of the game reacting (the foreground
  window changes, the game's picture stops changing, the game shows a message), it stops at once and reports to the orchestrator.
  If the game is not open, the check moves to QA and the implement record says so.

**The stand-in steps never run beside the game** (spec decision 7, "Live steps and the game"; review 1, finding 1). Step 1's
script, every test in tests/platform_contract/test_win_overlay.py and step 7's stand-in test first ask whether any top-level
window has the game's class (`windows.top_level_windows()` and `windows.window_class_of()` compared with `windows.GAME_CLASS`,
part 1's own questions); if one does, the tests skip with that reason and the script stops.

**Nothing in the build sends input.** No step uses `SendInput`, `mouse_event`, `keybd_event`, `PostMessage`, `SendMessage` or
any other way to make a click or key, on any window, our own included. Buttons and drags are tested by calling the canvas's
window procedure directly with made-up messages; whether real moves and releases reach our window during a drag is checked
only at QA.

**Part 2** (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows) is built at the same
time. Steps 1 to 7 and 9 to 10 do not need it. **Step 8 starts only after part 2 is merged into main and `main` is merged into
this branch**, because `leafpeek run` starts its plugins as child processes, and stopping them on Windows is part 2's; step 8
also holds everything that calls part 2's functions (`processes()`, `stop_requests()`, `system_details()`) or changes them (the
`detached` start option, spec decision 5). The item
as a whole is not blocked (spec decision 7), so no `--blocked-by` is recorded. Both parts edit
tests/test_os_boundary.py's `ALLOWED` and leafpeek/platform/__init__.py: each removes or adds only its own lines, and the one that
lands second merges the other's.

**A failure that touches the rules goes to the orchestrator.** If step 1 or step 6 finds that the stand-in receives a message
of a failing kind, or the documentation does not support spec decision 3, `lp-win` stops and posts the result; the orchestrator
decides whether to build decision 3's fallback. The session does not switch designs by itself (review 1, finding 2).

**Commands on Windows** are for Windows PowerShell 5.1. Each Windows session starts with the temporary folder outside the home
folder, as part 1's plan does (until part 2 settles it):

```powershell
New-Item -ItemType Directory -Force C:\Temp\leafpeek-tests | Out-Null
$env:TMPDIR = "C:\Temp\leafpeek-tests"; $env:TEMP = "C:\Temp\leafpeek-tests"; $env:TMP = "C:\Temp\leafpeek-tests"
```

After every step: `.venv/bin/pytest` passes on the Mac; `leafpeek check-rules leafpeek/` exits 0 on both computers; on Windows
`.venv\Scripts\pytest tests\test_rules.py tests\test_platform_base.py tests\test_os_boundary.py tests\test_desktop.py tests\test_logs.py tests\test_run.py tests\test_cli_openblas.py tests\test_processes.py tests\test_win_*.py` (test_cli_openblas.py and test_processes.py from step 8 on)
passes.

## Step 1: the stand-in program, and the two unproven points (Windows)

First the guard: if a window of the game's class exists, stop here and say so.

- `tests/platform_contract/standin_window.py`: a small program (ctypes only; under `tests/`, not `leafpeek/`), committed, used
  here and in steps 6 and 7. It makes a 1000 × 700 main window of class `LeafPeekStandIn` and, on request, a second "cover"
  window of class `LeafPeekStandInCover`, each with its own window procedure that records every message number it receives with
  the time and which window got it. Its parts:
  - **Two threads.** The window thread makes the windows and runs their message loop. A reader thread reads commands on
    standard input, one per line, and hands each to the window thread with a `WM_APP` message to its own main window, then waits
    for the answer and writes it on standard output, one line. So the window thread never blocks on input, and a message sent by
    another program is taken as soon as it arrives.
  - **Its own messages are marked.** Messages the window thread receives while carrying out a command (including the `WM_APP`
    itself and everything waiting when the command ends, collected with `PeekMessageW` until the queue is empty, painting
    answered with `BeginPaint`/`EndPaint`) are marked "own" and left out of the log.
  - **Away from the pointer.** At start, and at every `move`, it reads `GetCursorPos` (a question) and places its main window so
    that neither it nor the overlay over it contains the pointer, so the mouse sends it nothing.
  - **Commands**: `start-log`; `log` (first collects everything waiting, then answers the messages since `start-log` that are not
    own, as JSON, with each window's name); `minimize`, `restore`, `cloak`, `uncloak` (`DwmSetWindowAttribute(DWMWA_CLOAK)` on
    its own main window); `move <x> <y>`; `cover <x> <y> <w> <h>` (shows the cover with `SW_SHOWNOACTIVATE` and places it with
    `SWP_NOACTIVATE` over that rectangle, above the main window); `uncover` (hides the cover); `capture` (`SetCapture` on its
    own main window) and `captured` (answers whether `GetCapture` is still its main window); `quit`. Every change it makes is to
    its own windows, from its own process.
- A scratch script **outside the repository** (in the session's scratch folder; never committed), with ctypes only, and only
  windows it or the stand-in makes:
  1. **Layered windows let clicks through where alpha is 0, and the drag floor** (spec decision 2). Start the stand-in as window
     A, and over its main window make a full-size layered window B without `WS_EX_TRANSPARENT`, updated with a bitmap that is
     alpha 0 except a 100 × 40 rectangle at alpha 0.85. `WindowFromPoint` (which uses Windows' own hit testing, the same as a
     click, and is a question, not input) at a point inside the rectangle must give B, and at a point outside it A. Then set the
     whole bitmap to alpha 1, 2, 3, ... of 255 and record the smallest value at which a point outside the rectangle gives B: that
     is the **drag floor**.
  2. **The documentation of spec decision 3.** Read Microsoft's pages for `SetWindowPos`, `GetWindow`, `WM_WINDOWPOSCHANGING`,
     `WM_WINDOWPOSCHANGED`, `SetCapture`, `GetWindowTextW` (for contrast) and the "Layered Windows" part of "Window Features", and
     quote the sentences that say which window receives which message, what "insert after" means and what happens when it is a
     topmost window, `GetWindow`'s warning about loops, which window receives the mouse after `SetCapture` from a program in the
     background, and the layered-window hit-testing rule.
  3. Timing: two full-size (2560 × 1440) `UpdateLayeredWindow` calls in a row, median and slowest of 100; GDI text into a DIB
     section and its coverage for a 40-letter text at 12, 24 and 48 pixels.

**Done when** the answers are posted as a comment on this item (`tcw work comment`), saying for item 1 whether the controls
window of spec decision 2 is built or the fallback (one layered window per button and one for the settings window), and the
drag floor; and for item 2 whether the documentation supports decision 3 as written. If it does not, `lp-win` stops and the
orchestrator decides (see "A failure that touches the rules" above). The script is deleted; the stand-in program stays.

## Step 2: opening a file or folder (Mac or Windows)

- `leafpeek/platform/base.py`: `Started` (a frozen dataclass: `process`, `checked`) and `Opener` (`open(kind, where, start)`, as
  spec decision 5 says, with its docstring: returns `Started` for a program to wait for, or `None` when the system opened the
  place itself and there is nothing to wait for; raises `OSError` when the system could not open the place).
- `leafpeek/platform/mac/desktop.py`: `MacOpener` (the four `open` commands, all checked). No AppKit import.
- `leafpeek/platform/win/desktop.py`: `WinOpener` ("show": `start('explorer /select,"<where>"')`, not checked; "folder", "edit",
  "web": `os.startfile(where)`, looked up when called, returning `None`; for "edit", an `OSError` gives
  `start(["notepad.exe", where])`, not checked). Imports nothing Windows-only at import time.
- `leafpeek/platform/__init__.py`: `opener(system=None) -> Opener | None` (imports the system's module inside the function).
  No `describe()`: the log's line uses part 2's functions in step 8.
- `leafpeek/desktop.py`: `_start` raises `CouldNotStart(name, error)` (an exception of its own, not an `OSError`) when
  `subprocess.Popen` raises `OSError`. `_start` keeps `subprocess.Popen` in this step (part 2's start rule allows that one line,
  desktop.py:48, until step 8 moves it to `processes().start`). `_open` asks `platform.opener(system)`; `None` gives `UNSUPPORTED`; the kind's existence
  checks and making a folder stay. It calls `opener.open(...)`: `CouldNotStart` reports "<program> could not be started: ..."
  and an `OSError` "<place> could not be opened: ...", word for word as today; `None` reports nothing; a `Started` goes to
  `_run`'s waiting thread as today. `open(target, report, system=None)` takes the system as `platform.system()` names it.
  Remove `import sys`, `_startfile` and the `os` probe.
- `tests/test_desktop.py`: the system named `"Darwin"`, `"Windows"` and `"Linux"` instead of `"darwin"`, `"win32"` and other;
  the Windows `startfile` replaced by monkeypatching `os.startfile` (with `raising=False`, since the Mac has none) where
  `desktop._startfile` was. Every existing case keeps its assertion. New cases: a program that cannot be started says "could
  not be started"; `os.startfile` raising for "folder" says "could not be opened"; an opener returning `None` says nothing.
- `tests/test_platform_base.py`: `opener("Linux")` is `None`; `opener("Darwin")` and `opener("Windows")` are the two openers.
- `tests/test_os_boundary.py`: remove the three entries for `desktop.py` from `ALLOWED`. The two for `host/logs.py` go in step 8.

**Done when** the tests pass on both computers, and `tests/test_os_boundary.py` passes with those entries gone.

## Step 3: the pure drawing module (Mac or Windows)

- `leafpeek/platform/win/drawing.py` (NumPy only, no ctypes): `Text = Callable` types for `measure(text, font, size) -> (w, h)` and
  `coverage(text, font, size) -> uint8 array (h, w)`; `FIXED = "Consolas"`, `PLAIN = "Segoe UI"`; colours as module constants
  (`BACKING = ("#000000", 0.65)`, `BUTTON = ("#202830", 0.85)`, `DIALOG = ("#202830", 0.92)`, `BORDER = "#a0b0c0"`).
  - `picture(shapes, size, scale, measure, coverage) -> np.ndarray`: a premultiplied blue-green-red-alpha `uint8` array of
    `(height, width, 4)`, drawing boxes, lines and texts in order (spec decision 1), skipping `Button` and `Dialog`.
  - `controls(shapes, size, scale, measure, coverage, floor=0) -> np.ndarray`: the same for the controls window: every `Button`
    outside a dialog, painted from the last to the first so that the first lies on top as on the Mac, then the one `Dialog`
    (background, border, its boxes, lines and texts where they are in the game's picture, then its buttons in the same order,
    all cut to its rectangle). With `floor` above 0 (the drag floor of step 1, during a drag), every pixel whose alpha is below it is set to
    black at that alpha.
  - Helpers: `_blend(target, mask, colour, alpha)` (premultiplied "over"), `_outline`, `_line` (one pixel, every pixel between
    the ends in the longer direction), `_text` (backing, then the coverage blended in the text's colour); everything clipped to
    the array.
- `tests/test_win_drawing.py` (runs everywhere): acceptance criterion 2, with a fake `measure` (8 × size-pixel cells per letter)
  and `coverage` (255 over each cell's middle, 0 at its edge).

**Done when** the tests pass on both computers.

## Step 4: hit testing, drags and stacking, as pure functions (Mac or Windows)

- `leafpeek/platform/win/controls.py` (no ctypes):
  - `hit(shapes, x, y, scale) -> Button | Dialog | None`, searching from the top: the dialog's buttons from the first, the
    dialog's rectangle, then the other buttons from the first (the first lies on top, as on the Mac; `drawing.TOP_FIRST`).
  - `Drag`, a small state object: `press(button, screen_x, screen_y)` calls `button.press()`; `move(x, y, scale)` calls
    `button.dragged(dx, dy, False)` with the movement in the game's pixels; `release(x, y, scale)` and `end()` (a lost capture,
    `hide()`, `close()`) call `dragged(..., True)` once, at the last position; `active` says whether a drag is under way (and so
    whether the drag floor is on); `moved` says whether a move was handled since it was last read (for the wait's early return).
  - `action(message, key_flags, drag_active) -> "press" | "move" | "release" | "end" | "drop" | None`: what the window procedure
    does with a mouse message (spec decision 2), including "end" for a `WM_MOUSEMOVE` without `MK_LBUTTON` during a drag, and
    "drop" for right and middle buttons, double clicks and the wheel.
- `leafpeek/platform/win/stacking.py` (no ctypes):
  - `Above`, a record per window: handle, visible, minimized, cloaked, click_through, topmost, rectangle (`Rect`).
  - `covered(game_area, above, own) -> bool` (spec decision 3's rules, at least 8 pixels each way) and `reference(above, own)`
    (the first window above the game that is not ours, or `None`), and `walk(start, step, limit=1000)` that follows a `step`
    function upwards until it gives 0, a window that is gone, or the limit.
  - `placement(covered, reference) -> Topmost | NotTopmost | Beneath(handle)`: not covered gives `Topmost`; covered with a
    topmost reference gives `NotTopmost(reference)` (built: placed beneath it, then not topmost; review 1, fix 1); otherwise
    `Beneath(reference)`.
  - `in_place(own_above_game: list[int], drawing, controls) -> bool` (planned as `order`): whether our two windows already lie
    directly above the game in the right order, so nothing needs moving.
- `tests/test_win_controls.py` and `tests/test_win_stacking.py` (run everywhere): acceptance criteria 3 and 4.

If step 1 chose the fallback (one window per button), `controls.py` also has `windows_for(shapes) -> list[Rect]`, giving each
button's and the dialog's rectangle on the screen in the order they are stacked, with its own test.

**Done when** the tests pass on both computers.

## Step 5: the canvas (Windows; its logic also tested with fakes on the Mac) — the riskiest step

- `leafpeek/platform/win/_own_windows.py` (new; review 1, finding 9): its docstring says every function here makes or changes a
  window, or draws into memory, and is called only with windows the canvas made, through `WinCanvas._act`. `own_windows()`
  (user32: `RegisterClassExW`, `UnregisterClassW`, `CreateWindowExW`, `DestroyWindow`, `DefWindowProcW`, `ShowWindow`,
  `SetWindowPos`, `UpdateLayeredWindowIndirect` (built in place of `UpdateLayeredWindow`), `SetCapture`, `ReleaseCapture`, `GetMessagePos`, `MsgWaitForMultipleObjects`,
  `PeekMessageW`, `TranslateMessage`, `DispatchMessageW`, `LoadCursorW`, `GetDC`, `ReleaseDC`), `gdi32()` (`CreateCompatibleDC`,
  `DeleteDC`, `CreateDIBSection`, `SelectObject`, `DeleteObject`, `CreateFontW`, `SetTextColor`, `SetBkMode`, `TextOutW`,
  `GetTextExtentPoint32W`), `kernel32()` (`GetModuleHandleW`), the window procedure's callback type (built on first use, like
  `enum_windows_proc`), and the structures (`WNDCLASSEXW`, `MSG`, `BLENDFUNCTION`, `BITMAPINFO`, `SIZE`). Part 1's test that
  every declared function has its argument and result types covers it.
- `leafpeek/platform/win/_system.py`: in `user32()`, the two questions `GetWindow` and `GetWindowLongPtrW`. Nothing else.
  `DwmGetWindowAttribute` for the cloak and frame bounds of windows above the game is already declared.
- `leafpeek/platform/win/overlay.py`: `WinCanvas(system=None)` (`system` gives the groups, so tests pass fakes):
  - `__init__`, inside `dpi.physical_pixels()`: registers one window class (arrow cursor) and makes the drawing and controls
    windows (spec decision 1's styles), hidden, adding each handle to `self._own`.
  - `_act(name, *arguments)`: the one way `CreateWindowExW` (review 1, fix 5), `SetWindowPos`, `ShowWindow`,
    `UpdateLayeredWindowIndirect`, `DestroyWindow` and `SetCapture` are called. It raises `ValueError` when the target is not in `self._own`; when any argument is the current game's handle
    (`window.id`); and, for `SetWindowPos`, when "insert after" is not in `self._own`, not `HWND_TOPMOST` or `HWND_NOTOPMOST`,
    and not the reference found in this same `show()` call.
  - `show(window, shapes)`: inside `dpi.physical_pixels()`, `windows.reason(windows.look(window.id), window.owner)`; a reason →
    `hide()`; otherwise, still inside it: redraw each window whose input changed (`drawing.picture` / `drawing.controls`, with
    the drag floor while `Drag.active`, then `UpdateLayeredWindowIndirect` with `ULW_ALPHA`, at `window.screen`'s position and
    size, with only the changed part as `prcDirty`);
    stack (below); show both with `SW_SHOWNOACTIVATE` if hidden.
  - Stacking: read `Above` records with `stacking.walk` from the game (`GetWindow(GW_HWNDPREV)`, `IsWindowVisible`, `IsIconic`,
    `DwmGetWindowAttribute(DWMWA_CLOAKED)`, `GetWindowLongPtrW(GWL_EXSTYLE)` for click-through and topmost,
    `DwmGetWindowAttribute(DWMWA_EXTENDED_FRAME_BOUNDS)`); then `stacking.placement`: `Topmost` → both `HWND_TOPMOST`, controls
    above drawing; otherwise, unless `stacking.in_place` says they are in place: `HWND_NOTOPMOST`, then controls after `R`; for
    `NotTopmost(R)` then `HWND_NOTOPMOST` again (as built, review 1, fix 1); drawing after controls. All with `SWP_NOACTIVATE |
    SWP_NOMOVE | SWP_NOSIZE | SWP_NOOWNERZORDER`. If the orchestrator chose decision 3's fallback: covered → `hide()`.
  - The window procedure: `WM_MOUSEACTIVATE` → `MA_NOACTIVATE`; mouse messages → `controls.action(...)`: "press" →
    `controls.hit`, `Drag.press`, redraw the controls bitmap with the drag floor, and `SetCapture(controls)`; "move" →
    `Drag.move` with `GetMessagePos`; "release" → `Drag.release` + `ReleaseCapture`; "end" and `WM_CAPTURECHANGED` →
    `Drag.end`; whenever a drag ends, the controls bitmap is redrawn without the floor; "drop" → 0; `WM_DPICHANGED` → 0; else
    `DefWindowProcW`. The whole procedure is inside `try ... except BaseException`: an `Exception` is logged (`log.exception`,
    without the button's text) and answered 0; any other `BaseException` (`KeyboardInterrupt`, `SystemExit`) is kept in
    `self._raised` and answered 0 (review 1, finding 5).
  - `wait(seconds)`: spec decision 1's loop (`MsgWaitForMultipleObjects(0, None, False, ms, QS_ALLINPUT)`, then
    `PeekMessageW(PM_REMOVE)` / `TranslateMessage` / `DispatchMessageW` for each queued message, and after each
    `DispatchMessageW`, if `self._raised` is set, clear it and raise it), returning early once `Drag.moved` and 0.03 s
    (`SMOOTH`) have passed.
  - `hide()`: `Drag.end()`, both `SW_HIDE`. `close()`: `Drag.end()`, `ReleaseCapture`, destroy both windows, delete fonts,
    DIB sections and drawing contexts, unregister the class; a second call does nothing. The canvas never calls
    `SetForegroundWindow`, `SetActiveWindow`, `SetFocus`, `BringWindowToTop` or `SwitchToThisWindow`.
  - GDI text for `drawing`'s `measure` and `coverage`, in a class of its own (`GdiText`) so it can be tested without windows:
    one memory drawing context, fonts made with `CreateFontW(-size, ..., ANTIALIASED_QUALITY, face)` and kept by (face, size),
    text drawn white on black into a DIB section of the measured size, coverage = the largest of blue, green and red, copied
    into a NumPy array of its own; `close()` deletes them.
- `leafpeek/platform/win/__init__.py`: `_canvas()` making a `WinCanvas`, and `overlay=_canvas` in `platform()`.
- `leafpeek/platform/base.py`: `Canvas`'s docstring gains "On Windows, wheel turns go to the window with the keyboard focus, so
  a dialog does not take them." (spec decision 2; review 1, finding 12).
- `tests/test_win_overlay_logic.py` (runs everywhere, with fake `own_windows`, `gdi32`, `user32` and `dwmapi` that record each
  call and its handles, and `windows.look` replaced): acceptance criterion 5; `show` with a game that `reason` says is minimized
  hides both windows; not covered gives two `HWND_TOPMOST` placements; covered gives `HWND_NOTOPMOST` and placements after the
  reference, never naming the game in `SetWindowPos`; covered with a topmost reference gives a placement after it and
  `HWND_NOTOPMOST` again; `_act`
  refuses a handle not ours, the game's handle in any argument, and an "insert after" outside its list; unchanged shapes do not
  call `UpdateLayeredWindowIndirect` again; the window procedure (called directly) answers `WM_MOUSEACTIVATE` with `MA_NOACTIVATE`,
  presses and drags a button with made-up `WM_LBUTTONDOWN`, `WM_MOUSEMOVE` and `WM_LBUTTONUP` (the fake `GetMessagePos` giving
  the positions), puts the drag floor on at the press and off at the release, ends a drag on a `WM_MOUSEMOVE` without
  `MK_LBUTTON`, drops `WM_MOUSEWHEEL`, survives a button whose `press` raises, and, given a press that raises
  `KeyboardInterrupt`, makes `wait()` raise it after the fake `DispatchMessageW` returns; `close()` twice is safe.
- `tests/test_win_act_only.py` (runs everywhere): reads `overlay.py`'s syntax tree and fails if `CreateWindowExW`,
  `SetWindowPos`, `ShowWindow`, `UpdateLayeredWindowIndirect`, `UpdateLayeredWindow`, `DestroyWindow` or `SetCapture` is named
  anywhere but inside `WinCanvas._act`, and reads every file under
  `leafpeek/` and fails if any of them is declared outside `_own_windows.py`.
- `tests/test_win_text.py` (Windows only, skipped elsewhere; no `LEAFPEEK_LIVE`, since it makes no window and needs no game):
  acceptance criterion 14, with the real `GdiText`.

**Done when** the logic and syntax-tree tests pass on both computers, `tests/test_win_text.py` passes on Windows, and on Windows
`python -c "from leafpeek.platform import current; current().overlay().close()"` runs without error and leaves no window
(checked with `EnumWindows` for the class's windows).

## Step 6: the canvas on Windows with the stand-in in another process (Windows)

- `tests/platform_contract/test_win_overlay.py` (Windows only, `LEAFPEEK_LIVE=1`; its docstring says it needs no game, skips if
  the game is open, and sends no input). A module fixture first skips every test if a window of the game's class exists, then
  starts step 1's stand-in with `subprocess.Popen` and finds it with `WinWindowFinder(window_class="LeafPeekStandIn")`. It checks
  acceptance criterion 6:
  - the canvas's two windows lie exactly on the stand-in's inside (`GetWindowRect` of each), topmost (`GWL_EXSTYLE` has
    `WS_EX_TOPMOST`), controls above drawing (`GetWindow(controls, GW_HWNDNEXT) == drawing`);
  - with the stand-in's `cover` over half its main window: after `show`, `GetWindow(stand-in, GW_HWNDPREV)` is the drawing
    window, and the walk upwards meets the controls window, then the cover; after `uncover`, both are topmost again;
  - **no message to the stand-in** (review 1, finding 2): `start-log`, then 20 `show` calls and `wait(0.1)` each, with `cover`
    and `uncover` between them, then `log`. A message to either stand-in window of a failing kind fails the test:
    position and stacking (`WM_WINDOWPOSCHANGING`, `WM_WINDOWPOSCHANGED`, `WM_MOVE`, `WM_SIZE`, `WM_CHILDACTIVATE`), activation
    and focus (`WM_ACTIVATE`, `WM_ACTIVATEAPP`, `WM_NCACTIVATE`, `WM_SETFOCUS`, `WM_KILLFOCUS`, `WM_MOUSEACTIVATE`), capture
    (`WM_CAPTURECHANGED`), mouse buttons and moves (`WM_*BUTTON*`, `WM_MOUSEMOVE`, `WM_MOUSEWHEEL`, `WM_SETCURSOR`,
    `WM_NCHITTEST`), keys (`WM_KEYDOWN`, `WM_KEYUP`, `WM_CHAR`, `WM_SYSKEYDOWN`, `WM_SYSKEYUP`), painting (`WM_PAINT`,
    `WM_NCPAINT`, `WM_ERASEBKGND`). Any other message is not a failure; the test prints it by name and the implement record
    quotes it for the rules review. A failure is reported to the orchestrator, not answered by switching to the fallback;
  - the foreground window (`GetForegroundWindow`, a question) is the same before and after each check;
  - `capture`, then a made-up `WM_LBUTTONDOWN` on a button through the canvas's window procedure (which calls `SetCapture` on
    the controls window), then `captured`: the stand-in still holds its capture, and its log has no `WM_CAPTURECHANGED`;
  - `minimize`, `cloak` and `quit` make `show` hide both windows; `restore` and `uncloak` bring them back;
  - `move` to the second monitor (skipped with a reason when there is only one) moves both windows with it at the next `show`;
  - part 1's `WinFrameSource` grab of the stand-in, with a 200 × 200 box drawn by the canvas over its middle, has no pixel of
    the box's colour (the stand-in's inside is one known colour);
  - `WindowFromPoint` at a point of the game area away from any button gives the stand-in when no drag is under way, and the
    controls window while one is (the drag floor; a question, no input);
  - `wait(0.5)` returns within 0.6 seconds; `close()` leaves no window of class `LeafPeekOverlay`.
  The stand-in is stopped with `quit`, and `Popen.kill()` if it does not end within 2 seconds.

**Done when**, on Windows:

```powershell
$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract\test_win_overlay.py tests\platform_contract\test_win_own_window.py
Remove-Item Env:LEAFPEEK_LIVE
```

passes, each skip named with its reason in the implement record, and the "no message" result (with every message seen, by
name) is quoted there for the rules review.

## Step 7: the overlay end to end without plugins (Windows; Windows + game if open)

- `tests/platform_contract/test_win_overlay.py` gains one test, under the same guard: `Overlay(draw, platform=<current() with its
  finder set to WinWindowFinder(window_class="LeafPeekStandIn")>)` with `Screen`'s shapes for a made-up view (as
  tests/test_overlay.py builds them), run for 3 seconds with `until`: the toolbar, a panel and the open settings window are drawn
  (the controls bitmap has alpha above 0 where the Settings button and the dialog are, and 0 elsewhere), and the run ends with no
  window of ours left.
- If the game is open: `lp-win` runs `.venv\Scripts\leafpeek overlay` with a made-up view on its standard input (one `view` line
  as `leafpeek run`'s host would send, built from tests/test_overlay.py's helper) for 30 seconds, and checks without touching
  the game: the overlay's windows lie over the game's inside; `GetForegroundWindow()` is the game's window before and after; a
  `WinFrameSource` grab of the game shows none of the toolbar. It also records the game's picture rate (part 1's WGC session,
  pictures counted for 10 seconds) with the overlay and for 10 seconds after it ends. The frames are only counted, never kept.
  At any sign of the game reacting, it stops and reports.

**Done when** the test passes on Windows and, if the game was open, the results are posted as a comment (or the comment says
the game was not open, and those checks are left to QA).

## Step 8: what needs part 2, `leafpeek run` end to end, and the first `win-` task (Windows; Windows + game if open)

Starts only when part 2 is merged into `main` and `main` is merged into `windows-overlay` (its child processes, graceful stop,
`system_name()` and `system_details()`). Then:

- **The log's first line** (spec decision 5; review 1, finding 7): `leafpeek/host/logs.py`'s `started_line` becomes
  `f"{what} {leafpeek.__version__} started, with Python {'.'.join(map(str, sys.version_info[:3]))} on {system_details()}"`,
  with the LeafPeek platform package imported inside the function under a name that is not `platform`. Both of today's lines go
  (line 64: `sys.platform`, `platform.mac_ver`, `platform.platform`; line 65: `platform.python_version`, `platform.machine`),
  and `import platform` with them. `tests/test_logs.py`: the started line is exactly
  `f"LeafPeek {leafpeek.__version__} started, with Python {x.y.z} on {platform.system_details()}"`, and on a Mac it equals
  today's text (`macOS <mac_ver> (<machine>)`, computed in the test); test_logs.py:252 and test_run.py:101 keep passing.
  `tests/test_os_boundary.py`: remove `("host/logs.py", "platform module"): 2` and `("host/logs.py", "sys.platform"): 1`, and
  the docstring's mention of this part's sites.
- **Starting the player's programs detached** (spec decision 5): in part 2's files, `Processes.start` (base.py) gains
  `detached: bool = False` and takes `Sequence[str] | str`; `PosixProcesses.start` with `detached=True` starts with
  `start_new_session=True` and returns a child whose `end_all()` and `ask_to_stop()` raise `ValueError`, and refuses a string
  command with `ValueError`; `WinProcesses.start` with `detached=True` makes no job and uses `CREATE_NEW_PROCESS_GROUP |
  CREATE_BREAKAWAY_FROM_JOB` (never `CREATE_NO_WINDOW`), and on `OSError` with `winerror == 5` tries once more without
  `CREATE_BREAKAWAY_FROM_JOB`; `detached=True` with `stoppable=True` raises `ValueError` on both. `leafpeek/desktop.py`:
  `_start` calls `platform.processes().start(command, stdin=DEVNULL, stdout=PIPE, stderr=STDOUT, detached=True)`, turning
  `OSError` into `CouldNotStart` as before; `_wait` reads the output on a daemon reader thread, joins it for at most `WAIT`, then
  `child.wait(<what is left of WAIT>)`; `None` says nothing, a checked non-zero code reports the first line read. Tests:
  acceptance criterion 15 in `tests/test_processes.py` and `tests/test_desktop.py` (where the test of
  `subprocess.Popen`'s arguments, test_desktop.py:77-88, becomes one of `processes().start`'s). `tests/test_os_boundary.py`:
  the start rule's allowed site desktop.py:48 goes, so the rule allows nothing; the made-up cases stay.
- **`leafpeek run` stops when asked** (spec decision 9; review 1, finding 4): `play()` in `leafpeek/tools/run.py` keeps a flag
  (built as a plain list, not a `threading.Event`: a stop handler may take no lock), calls
  `platform.stop_requests().handle(...)` to set it before the overlay's loop, adds it to `until`, and calls `stop_requests().ignore()` after `host.stop()`. A test of `play()` with a fake `stop_requests()`
  (acceptance criterion 12). docs/design.md 12.5 gains the sentence of spec decision 9 (step 9).
- **OpenBLAS in the core** (spec decision 10; review 1, finding 6): `leafpeek/cli.py` gains `limit_threads(argv)`: if the first
  argument that does not start with `-` is `run` or `record`, `os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")`. `main` calls
  it first, before `from leafpeek import platform`. `tests/test_cli_openblas.py` (runs everywhere) runs, in a fresh Python
  process each time, `import leafpeek.cli` then `limit_threads([...])`, printing `os.environ.get("OPENBLAS_NUM_THREADS")` and
  whether `numpy` is in `sys.modules`, for `run`, `record`, `--debug run` style arguments and `info`, with and without the
  variable set beforehand (acceptance criterion 13); a fresh process keeps the test from changing pytest's own environment and
  shows that importing `leafpeek.cli` does not import NumPy. On Windows, `lp-win` records the core's
  committed memory (`Get-Process`'s `PagedMemorySize64`, a question about LeafPeek's own process) 20 seconds into
  `leafpeek run` with and without the variable; if it saves nothing, the line comes out and the implement record says why.
- **Without the game**: `.venv\Scripts\leafpeek run` and, with `LEAFPEEK_DEVELOPMENT=1`, the same, each started from a
  PowerShell script with `CREATE_NEW_PROCESS_GROUP` (`Start-Process` cannot set it, so a few lines of Python with
  `subprocess.Popen(..., creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)` in the scratch folder), each start and print
  "Running with ...", and, sent `CTRL_BREAK_EVENT` after 20 seconds (`Popen.send_signal(signal.CTRL_BREAK_EVENT)`; nothing is
  typed into any window), end within 5 seconds with exit code 0; afterwards `Get-Process python -ErrorAction SilentlyContinue`
  lists no process of theirs (compare the list before starting). The core's log's first line for each run reads
  `LeafPeek <version> started, with Python 3.14... on windows (Windows-11-...)`.
- **If the game is open**: the same run for 60 seconds, checking end-to-end points 1 and 2 of spec decision 7 as step 7 does,
  and the game's picture rate with and without the run. Nothing is clicked. At any sign of the game reacting, it stops and
  reports.
- `tasks/win-overlay-keeps-keyboard.yaml`: the task of spec decision 7, written as tasks/shop-scrolling.yaml is
  (`title: Overlay keeps the keyboard`, `work:` this item's full reference, `kind: recording`, `platform: windows`, `amount: 1`,
  `seconds: 120`, and the instructions of decision 7 in plain words). `tests/test_tasks.py` passes with it. `lp-win` then
  watches `%USERPROFILE%\LeafPeekData\tasks\events.jsonl` in the background (docs/recordings.md, "Watching for results"), and on
  the result follows "Using the results": checks that the recording exists and that the character moved several times during
  it (the overview pictures of `leafpeek recording moments`; review 1, finding 11: not "after each click", which nothing in the
  recording can show), notes it in a comment, deletes the result and the task file (docs/recordings.md, "Finishing"). Until the
  owner collects it, the item waits at QA for it with the rest of the owner's QA.

**Done when** the log line, detached start, stop and OpenBLAS tests pass on both computers (on Windows, the detached test
shows the editor-like program outliving its parent's job), the checks without the game pass and are posted as a
comment (with the memory figures, and the game's checks or a note that it was not open), and the task file is committed.

## Step 9: Documentation Sync and records (Mac or Windows)

AGENTS.md has no Documentation Sync section and the project declares no `work.documentation`; the documents this change must
update follow from AGENTS.md's rule to keep docs/design.md current and from spec decision 8:

- `docs/recordings.md`: "Collection tasks" (on Windows, `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run`) and
  "Watching for results" (Git Bash's `tail -n 0 -F` as written; PowerShell's
  `Get-Content -Wait -Tail 0 "$env:USERPROFILE\LeafPeekData\tasks\events.jsonl"`, which needs the file to exist).
- `README.md`: the intro (README.md:8-9) says capture works on Mac and Windows; "Setup on Windows" says `leafpeek run` works;
  "(Mac only)" goes from README.md:142.
- `docs/design.md`: 5 (`Opener`, `opener()`, and the `detached` start beside part 2's: started for the player, never ended
  by LeafPeek, outside any job on Windows); 5.3a (an "Overlay" bullet in place of "Not yet: the overlay",
  with spec decisions 1 to 4 in brief, step 1's findings and the drag floor, the Tk note of decision 6, the exclusive-full-screen
  and wheel gaps; "Not yet" keeps hotkeys); 12.5 (`leafpeek run` stops gracefully on Ctrl+C and on another program's stop
  request, `SIGTERM` on a Mac and `CTRL_BREAK_EVENT` on Windows, spec decision 9; this sentence once step 8 has run); 12.8 (Mac
  and Windows; on Windows one controls window holds every button and the settings window, or step 1's fallback); section 2, "How
  the rules are checked" (the functions that change a window are declared only in `_own_windows.py` and called only through
  `_act`, which refuses any window the canvas did not make, the game in any argument, and any "insert after" outside its list;
  the stand-in test of step 6); 15 (`platform/win/` in the package layout).
- Capability and taxonomy records, as the spec's "Capability changes" says: `tcw capabilities set` for
  `leafpeek.capabilities/apps/overlay`, `.../tools/overlay`, `.../tools/settings-window` and `.../tools/development-tasks`;
  `tcw taxonomy` for the new Vocabulary term `leafpeek.taxonomy/overlay`. For `leafpeek.taxonomy/platform-layer`: if part 2
  has not yet set it, `tcw taxonomy set` with the spec's sentence exactly; if it has, check that it reads exactly that
  sentence. The Development tasks capability's change is recorded only once step 8 has run.

**Done when** `tcw validate` passes and the Mac session has reviewed the wording.

## Step 10: final checks (Mac and Windows)

On the Mac: `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. On Windows: the subset named at the
top, step 6's live tests, step 7's and step 8's checks, and `check-rules`.

## Verification beyond the tests

- **The rules review** (design section 2): a person reads every new file under `leafpeek/platform/win/` against the rules
  before the branch is merged, with step 1's quoted documentation and step 6's "no message" result (and every other message
  seen, by name) beside spec decision 3. The reviewer is told that the reference window `R` can be another window of the game's
  own program, not only another program's. The Mac session asks for it in the review stage and does not merge without it. No
  dependency is added.
- **What the tests cannot show**: that the real game receives nothing from real use. The review checks that `_act` is the only
  path to a function that changes a window, that the game's handle reaches only question functions, and that `SetWindowPos`'s
  "insert after" is only ever one of ours, `HWND_TOPMOST`, `HWND_NOTOPMOST` or `stacking.reference`'s result; the syntax-tree
  test of step 5 keeps the first of these true after the review.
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
| 5 only our own windows are changed; the procedure's exceptions | 5 |
| 6 live stand-in tests | 1, 6, 7 |
| 7 opening and describing | 2, 8 |
| 8 allow-list and start rule emptied of this part's sites | 2, 8 |
| 9 run end to end after part 2 | 8 |
| 10 owner's checks and the `win-` task | QA plan, 8 |
| 11 documents and records | 9 |
| 12 `leafpeek run` stops when asked | 8 |
| 13 OpenBLAS in the core | 8 |
| 14 GDI text on Windows | 5 |
| 15 the detached start | 8 |
