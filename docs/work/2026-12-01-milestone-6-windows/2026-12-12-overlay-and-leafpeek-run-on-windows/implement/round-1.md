# Implement round 1

Done on the Windows PC by the Windows session, on branch `windows-overlay-run` from main at d7f8d37, following the plan's steps.
Part 2 was already merged into main, so step 8 needs no merge of its own.

## The order of the steps, and the game

Step 1 starts with its guard. Asked at the start, part 1's own questions (`windows.top_level_windows()` with
`windows.window_class_of()` compared with `windows.GAME_CLASS`) found one window of the game's class: the game was open. So
step 1's script did not run, and nothing that makes windows ran.

Decided by the Mac session:
- **The order.** The stand-in program is written but not run. Steps 2, 3 and 4 are built while the game is open: they make no
  windows and do not depend on step 1's results. Step 1 runs once the game is closed, and its results are brought to the Mac
  session before step 5. If step 1 picks the fallback (one window per button), step 4's `controls.py` gains `windows_for`, as
  the plan allows; it is written so that this is easy to add.
- **Waiting for the game to close, (b).** A collection task cannot ask for it: a task's kind is only a recording or a capture;
  a Windows task is collected only through `leafpeek run` on Windows, which this part builds; and `tasks/events.jsonl` stays on
  each computer. So the Windows session checks every 2 minutes, in the background, whether a window of the game's class exists.
  It asks only the window list (part 1's first allowed way). While none is open, it runs whichever stand-in check is ready
  (step 1 first, then step 6's and step 7's stand-in tests), stopping if the game opens. The Mac session tells the owner that
  the overlay checks run by themselves whenever the game is closed.

## The stand-in program

`tests/platform_contract/standin_window.py`, as plan step 1 describes it, with ctypes only:
- a 1000 × 700 inside of one colour (`#996633`), class `LeafPeekStandIn`, with a title bar;
- a cover of class `LeafPeekStandInCover`, a second window of the same program;
- a window thread and a reader thread; commands handed over with `WM_APP` to its own main window;
- its own messages marked and left out of the log;
- placed away from the pointer at the start and at every `move` (`move` answers `pointer` and moves nothing when the pointer
  would be over it there);
- the commands of the plan, plus two:
  - `blink`, which changes a 20 × 20 square in its middle so that a picture of it changes. Windows sends a picture of a window
    only when it changes, and a timer would give it `WM_PAINT` messages that are not its own, a failing kind.
  - The first line it writes gives its main window's handle and its process number.
- It is per-monitor-v2 aware, so its sizes and places are physical pixels, like the overlay's.
- When its standard input closes without `quit`, it quits all the same.

## Step 2: opening a file or folder

- `leafpeek/platform/base.py`: `Started` and `Opener`.
- `leafpeek/platform/mac/desktop.py`: `MacOpener`.
- `leafpeek/platform/win/desktop.py`: `WinOpener`; `os.startfile` is looked up when called.
- `leafpeek/platform/__init__.py`: `opener(system=None)`.
- `leafpeek/desktop.py`:
  - asks `platform.opener(system)`; `system` is what `platform.system()` says, and None asks the platform layer itself, so
    desktop.py names no system;
  - `_start` turns its own OSError into `CouldNotStart`;
  - `sys`, `os`, `_startfile` and `_run` are gone.
  - It still starts programs with `subprocess.Popen` until step 8.
- `tests/test_desktop.py`:
  - the systems are named `"Darwin"`, `"Windows"` and `"Linux"`, and `os.startfile` is patched (with `raising=False`) where
    `desktop._startfile` was;
  - the test of a program that cannot be started now patches `subprocess.Popen`, so it goes through `_start` and
    `CouldNotStart`; its assertion is unchanged;
  - new: Notepad failing to start says that Notepad could not be started; Windows refusing a folder says it could not be
    opened; an opener returning None says nothing and starts no waiting thread.
- `tests/test_platform_base.py`: each system's opener, and None for Linux.
- `tests/test_os_boundary.py`: desktop.py's three entries are gone.

Windows: test_desktop, test_platform_base and test_os_boundary give 46 passed. test_settings_window_tools, test_settings_window
and test_rules give 41 passed, 1 skipped (the Mac's command for a web address). check-rules exits 0.

## Two corrections to the spec and plan, decided by the Mac session

Both follow the Mac, whose behaviour is the contract. Spec decision 1 and 2, acceptance criterion 2, and plan steps 3 and 4
are corrected to say so.
1. **A dialog's contents are where they are.** They are placed in pixels of the game's picture like every other shape
   (Dialog's docstring; settings_window.py builds them at `left + x * s`). The Mac's `_draw(shape, s, -dialog.x, -dialog.y)`
   subtracts the dialog's corner only because its view lies at that corner. In one full-size bitmap they are drawn where they
   are, cut to the dialog's rectangle. The spec had said "moved to its corner".
2. **Of two overlapping buttons, the first lies on top.** `MacCanvas._show_buttons` puts each button's window directly above
   the drawing, so the first ends highest; the dialog's buttons work the same way. The plan had said the last drawn is on
   top. `drawing.TOP_FIRST` records it; buttons are painted from the last to the first, and the hit test searches from the
   first.
   - `tests/test_win_drawing.py` and `tests/test_win_controls.py` pin it on Windows.
   - `tests/test_mac_overlay.py` gains `test_of_overlapping_buttons_the_first_lies_on_top`, which pins the same order on
     the Mac (for ordinary buttons and the dialog's). It has not been run here.

## Step 3: the pure drawing module

`leafpeek/platform/win/drawing.py`, NumPy only:
- `picture` (boxes, lines and texts) and `controls` (buttons, then the dialog, with the drag floor).
- Every blend is premultiplied "over", with each term rounded on its own, so no colour value ends above its alpha.
- A font's height is `round(size × scale)` screen pixels, as the Mac's point size is `size × scale`.
- A button's border lies inside its edges (`NSFrameRect`). A box's outline goes through its corners, so it is
  `width + 1` pixels wide (the Mac strokes a path on the edges).
- `rect_of` gives a button's or dialog's pixels, and the hit test uses the same function.

`tests/test_win_drawing.py` checks acceptance criterion 2, with fake text whose letters are cells 8 pixels wide. One more
point there: the backgrounds at 0.85 and 0.92 are see-through, so a button beneath a dialog shows through a little, as with
the Mac's stacked windows. The tests compute that blend.

## Step 4: hit test, drags and stacking

- `leafpeek/platform/win/controls.py`:
  - `hit`.
  - `action`. It also turns `WM_CAPTURECHANGED` during a drag into "end", so the window procedure needs no case of its
    own, and a `WM_LBUTTONUP` with no drag under way into "drop".
  - `Drag`, with `moved` as an attribute the canvas clears. A new press first ends a drag still under way.
  - The fallback's `windows_for` can be added beside `hit` without changing anything else.
- `leafpeek/platform/win/stacking.py`:
  - `Above`, `covers` and `covered`.
  - `reference(above, own, game)`: it is given the game's handle, so that it can never return it.
  - `walk`, which also stops at a window met twice.
  - `placement`, which gives `NotTopmost` for a covered game with no reference too.
  - `in_place`, named so where the plan said `order`.
- `tests/test_win_controls.py` and `tests/test_win_stacking.py` check acceptance criteria 3 and 4.

Windows, the plan's subset (test_rules, test_platform_base, test_os_boundary, test_desktop, test_logs, test_run, test_win_*,
with test_mac_overlay, which skips here): 220 passed, 10 skipped. check-rules exits 0.

## Step 1, item 2: the documentation of spec decision 3

Read on 2026-12-12 at Microsoft Learn; quoted word for word.

- **SetWindowPos** (https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos):
  - `hWndInsertAfter`: "A handle to the window to precede the positioned window in the Z order."
  - `HWND_NOTOPMOST`: "Places the window above all non-topmost windows (that is, behind all topmost windows). This flag has no
    effect if the window is already a non-topmost window."
  - `HWND_TOPMOST`: "Places the window above all non-topmost windows. The window maintains its topmost position even when it
    is deactivated."
  - Remarks: "A window can be made a topmost window either by setting the hWndInsertAfter parameter to HWND_TOPMOST and
    ensuring that the SWP_NOZORDER flag is not set, or by setting a window's position in the Z order so that it is above any
    existing topmost windows." This is why ours must not be placed beneath a topmost `R` (review 1, finding 8): ours would
    become topmost.
  - Remarks: "If a topmost window is repositioned to the bottom (HWND_BOTTOM) of the Z order or after any non-topmost window, it
    is no longer topmost."
  - `SWP_NOACTIVATE`: "Does not activate the window. If this flag is not set, the window is activated and moved to the top of
    either the topmost or non-topmost group".
  - `SWP_NOOWNERZORDER`: "Does not change the owner window's position in the Z order."
  - The page has no sentence saying which windows SetWindowPos sends messages to. The messages it names in its flags table
    (`WM_NCCALCSIZE` for `SWP_FRAMECHANGED`, `WM_WINDOWPOSCHANGING` for `SWP_NOSENDCHANGING`) are sent "to the window" being
    positioned.
- **WM_WINDOWPOSCHANGING** (https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-windowposchanging): "Sent to a window
  whose size, position, or place in the Z order is about to change as a result of a call to the SetWindowPos function or
  another window-management function."
- **WM_WINDOWPOSCHANGED** (https://learn.microsoft.com/en-us/windows/win32/winmsg/wm-windowposchanged): "Sent to a window whose
  size, position, or place in the Z order has changed as a result of a call to the SetWindowPos function or another
  window-management function."
- **GetWindow** (https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindow):
  - Remarks: "The EnumChildWindows function is more reliable than calling GetWindow in a loop. An application that calls
    GetWindow to perform this task risks being caught in an infinite loop or referencing a handle to a window that has been
    destroyed." This is the reason for `stacking.walk`'s limit, and its stop at a window met twice or gone.
  - `GW_HWNDPREV`: "The retrieved handle identifies the window above the specified window in the Z order. If the specified
    window is a topmost window, the handle identifies a topmost window. If the specified window is a top-level window, the
    handle identifies a top-level window."
  - The page names no message the function sends.
- **GetWindowTextW**, for contrast (https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextw): "If
  the target window is owned by the current process, GetWindowText causes a WM_GETTEXT message to be sent to the specified
  window or control." So a page does name the messages a function sends where it sends any.
- **SetCapture** (https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setcapture):
  - "Sets the mouse capture to the specified window belonging to the current thread."
  - "If the mouse cursor is over a window created by another thread, the system will direct mouse input to the specified
    window only if a mouse button is down."
  - Remarks: "Only the foreground window can capture the mouse. When a background window attempts to do so, the window receives
    messages only for mouse events that occur when the cursor hot spot is within the visible portion of the window." The
    overlay is never the foreground window, so this is what the drag floor answers (spec decision 2): during a drag the whole
    game area is a visible part of the controls window.
  - Remarks: "This function cannot be used to capture mouse input meant for another process."
- **Layered windows** (https://learn.microsoft.com/en-us/windows/win32/winmsg/window-features, "Layered Windows"):
  - "Hit testing of a layered window is based on the shape and transparency of the window. This means that the areas of the
    window that are color-keyed or whose alpha value is zero will let the mouse messages through. However, if the layered window
    has the WS_EX_TRANSPARENT extended window style, the shape of the layered window will be ignored and the mouse events will
    be passed to other windows underneath the layered window."
  - "For faster and more efficient animation or if per-pixel alpha is needed, call UpdateLayeredWindow."

**What it says for decision 3: it supports it as written.**
- The two position messages go to the window being placed, which is always ours.
- "Insert after" is described only as the window to precede ours in the Z order.
- GetWindow's page names no message, where GetWindowText's page does name the one it sends.

The documentation is silent rather than explicit about the reference window, which is why the stand-in test checks it
directly (steps 1 and 6). The layered-window rule supports spec decision 2's one controls window. Item 1 measures it on this
PC.

## Step 1, items 1 and 3: run once the game was closed

The owner closed the game, and the guard found no window of the game's class. The scratch script made only its own windows and
the stand-in's, sent no input, and was deleted afterwards.

**Item 1: layered windows let clicks through where alpha is 0, and the drag floor.**
- The stand-in was window A, its inside at (68, 91), 1000 × 700. Over it was a full-size layered window B without
  `WS_EX_TRANSPARENT`, topmost, alpha 0 except a 100 × 40 rectangle at 0.85.
- `WindowFromPoint` inside the rectangle gave B, and outside it gave A.
- **The drag floor is 1 of 255.** With the whole bitmap at alpha 1, a point outside the rectangle gave B. Back at alpha 0, it
  gave A again.
- The foreground window was the same before and after, and the stand-in's log of messages that were not its own was empty.
- **So the controls window of spec decision 2 is built, not the fallback**, and `controls.py` needs no `windows_for`.

**Item 3: timings.**
- Two full-size (2560 × 1440) `UpdateLayeredWindow` calls in a row: 0.588 ms median, 1.982 ms slowest of 100. That is about
  0.3 ms for one, as the survey found.
- GDI text with Consolas, 40 letters: measured, drawn white on black into a DIB section of its size, and its coverage taken as
  the largest of blue, green and red, every step included:

  | Size | Median | Slowest | Coverage |
  |---|---|---|---|
  | 12 px | 0.071 ms | 1.434 ms | 14 × 280, up to 255 |
  | 24 px | 0.208 ms | 0.864 ms | 28 × 520 |
  | 48 px | 0.753 ms | 1.424 ms | 56 × 1040 |

  This is more than the survey's 0.01-0.02 ms, which timed the text alone; still small at the overlay's rate of 10 drawings a
  second, which redraw only when something changed.

**The stand-in.**
- One fault was found and fixed. After `quit` it answered `bye` but did not end: the drain of its own messages after a command
  took the `WM_QUIT` off the queue, so the message loop never saw it, and the script had to end it. It now puts the `WM_QUIT`
  back.
- Then every command was run in turn: `start-log`, `blink`, `cover`, `uncover`, `capture`, `captured` (yes), `minimize`,
  `restore`, `cloak`, `uncloak`, `log` (empty: everything was its own doing) and `quit`. It ended within 0.01 s with code 0.
  With its standard input closed and no `quit`, it ended with code 0 too.

## Step 5: the canvas

- `leafpeek/platform/win/_own_windows.py`:
  - `own_windows()`: the plan's user32 list, without `GetDC` and `ReleaseDC`, which nothing needs, since
    `UpdateLayeredWindow` takes no screen drawing context. Plus `PostQuitMessage`, used only to put back a quit the pump took
    from its own thread's queue.
  - `gdi32()`, `kernel32()` and `window_procedure()`.
  - `structures()`: `WNDCLASSEXW`, built on first use because it holds a window procedure, and `BLENDFUNCTION` and
    `BITMAPINFOHEADER`.
  - It is a `WinDLL` object of its own, so `_system`'s declarations stay as they are.
- `leafpeek/platform/win/_system.py`: `GetWindow` and `GetWindowLongPtrW`, questions.
- `leafpeek/platform/win/overlay.py`:
  - `WinCanvas(system=None)`; `System` holds the libraries and part 1's questions, or fakes.
  - `_act(verb, target, ...)`. It names the five functions itself, in a table, so that callers pass a verb ("place", "show",
    "update", "destroy", "capture"), not a function's name.
  - `Surface` (a DIB section NumPy shares) and `GdiText`. GDI text uses weight 500, as the Mac's medium weight, and counts
    UTF-16 units. It keeps up to 2,000 coverages, since step 1 timed a text at up to 0.75 ms and the settings window has about
    40.
  - One window class for the whole process, with one window procedure that finds the canvas by window. It is unregistered when
    the last canvas closes.
- **Choices beyond the plan:**
  - **What a button looks like, not the button, decides a redraw.** Its action is often a new function at every drawing (the
    settings window builds new lambdas), and comparing frozen dataclasses would compare those functions, so the controls
    window would be drawn again at every drawing. `_look` leaves out the action and the drag.
  - **Topmost is placed at every drawing**, drawing then controls, which puts the controls window above the drawing window.
    It is cheap: our own windows only.
  - **Beneath `R`**: when not already in place, both are made not topmost first, as the plan says. Done for the controls
    window, since placing the drawing window after it then moves the drawing window too.
  - **The window above the game is read only when visible**: the walk can meet many hidden windows, and a hidden window covers
    nothing.
- `leafpeek/platform/win/__init__.py`: `overlay=_canvas`. `leafpeek/platform/base.py`: `Canvas`'s docstring gains the wheel
  note.
- Tests:
  - `tests/test_win_overlay_logic.py` (21, any computer): criterion 5 with fake libraries, as the plan lists. Also a quit the
    pump did not ask for is put back, a click on the dialog's background or on nothing takes no capture, and a redraw is not
    triggered by a button's new action.
  - `tests/test_win_act_only.py`: the five names appear in overlay.py only inside `_act`, as names, attributes or strings, and
    nowhere else in `leafpeek/` but `_own_windows.py`. A made-up file shows the check finds a call around `_act`.
  - `tests/test_win_text.py` (Windows): criterion 14. It counts this test process's own GDI objects (`GetGuiResources`, a
    question about LeafPeek's own process) to show `close()` leaves none.
  - `tests/test_win_windows.py`'s declarations test covers the new functions.
  - `tests/test_platform_base.py`: the Windows platform now has its overlay, made only when asked; the old test said "no
    overlay yet".
- **On Windows, with the game closed:** `current().overlay()` made its two windows and measured and drew text, and `close()`,
  called twice, left no window of class `LeafPeekOverlay`. The plan's subset with test_overlay and test_settings_window gives
  294 passed, 11 skipped; check-rules exits 0; the four modules import.

## Step 6: the canvas beside the stand-in in another process

`tests/platform_contract/test_win_overlay.py`, 10 tests. An autouse fixture first skips when a window of the game's class is
open, makes the process per-monitor aware, and checks that the foreground window is the same after the test as before it.
- **Its windows:** they lie exactly on the stand-in's inside, topmost, controls directly above drawing.
- **Covered:** covered by the cover (a second window of the stand-in's program), they lie directly above the stand-in, below
  the cover and not topmost. Uncovered, they are topmost again.
- **No message:** 20 drawings with `wait(0.1)`, the cover shown and hidden between them, a button among the shapes.
- **Capture:** with the stand-in holding the mouse capture, a made-up press on our button takes ours (`SetCapture` on the
  controls window). The stand-in still holds its capture and got no `WM_CAPTURECHANGED`.
- **Hiding:** minimized and cloaked, both windows are hidden; restored and uncloaked, shown. A stand-in that quit hides them.
- **Second monitor:** moved to the second monitor (the PC has two), both follow at the next drawing.
- **Pictures:** a picture of the stand-in from part 1's frame source, with a 200 × 200 magenta box drawn over its middle, has
  no magenta pixel, and its own colour where it should.
- **The drag floor:** `WindowFromPoint` far from the button gives the stand-in, gives the controls window while a made-up
  drag is under way, and gives the stand-in again after the release.
- **Timing and closing:** `wait(0.5)` takes 0.45 to 0.6 s, and `close()` leaves no window of class `LeafPeekOverlay`.

**The "no message" result, for the rules review:**
- Neither stand-in window received a message of a failing kind: position or stacking, activation or focus, capture, mouse,
  keys or painting.
- Two other messages reached only the cover, each time it was shown: `WM_GETICON` (0x007F) and the registered message 0xC0EB
  (49387). They come from Windows' shell, asking about a newly shown window, not from the overlay. Run with no canvas at all,
  the stand-in gets them the same way, about 8 ms after its own command shows the cover.
- The main window got neither while the canvas ran.

**Found while building it:**
- **The stand-in's colour constant was wrong.** A COLORREF is `0x00BBGGRR`, so `0x00663399` was not `#996633`. It is
  corrected to `0x00336699`, and the picture test checks the colour.
- **Once, the stand-in's `quit` went unanswered** while a canvas was alive (the first run of the stand-in quit test). I
  first took it for Windows waiting until the test's thread took a message sent to it, and made `StandIn.ask` call the
  canvas's `wait` while it waits. That explanation was a guess, and the follow-ups below show it unproven: the hang was never
  seen again. `StandIn.ask` still takes the thread's messages while it waits, as `leafpeek run`'s main thread does between
  drawings.
- **The stand-in now puts itself at the top of the windows that are not topmost when it starts** (its own window, with
  `SWP_NOACTIVATE`), so that no other program's window covers it unless a test asks.

**Windows, `LEAFPEEK_LIVE=1`, test_win_overlay with part 1's test_win_own_window, three runs:**
- Two gave 20 passed, with nothing skipped.
- In the third, every test passed, but one test's teardown found that the foreground window had changed: from this session's
  terminal to a web browser window. The owner, who was at the computer, had switched to their browser. LeafPeek made no such
  change, and the check did what it is for.

`_own_windows.py`'s comment on `PostQuitMessage` now says it posts only to the calling thread's own queue, so it never reaches
another program.

### Step 6 follow-ups (lp-mac, after step 6)

**1. The message test compares against a run with no canvas.** It no longer keeps a list of messages it accepts.
`test_the_stand_in_receives_no_message_with_the_canvas_that_it_does_not_receive_without_it` runs the same 20 steps, the cover
shown and hidden between them, first with no canvas at all and then with a canvas drawing at each step. It fails on any (window,
message) pair the stand-in receives only with the canvas, and on any message of a failing kind in either run. What both runs
share is printed for the rules review: `WM_GETICON` (0x007F) and 0xC0EB, to the cover and in one run also to the main window,
in the run without a canvas too. At lp-mac's request (below), it now compares message numbers received by either of the
stand-in's windows, not (window, message) pairs.

**2a. The hang is not reproduced, and nothing waited on our thread.** Probes in the scratch folder (outside the repository) made
a canvas over the stand-in and asked it to quit without taking any messages meanwhile. Two orders were tried: stand-in started
first, and canvas made first, as in the test that hung. The probes watched only our own thread:
- `EnumThreadWindows` on our own thread: our two `LeafPeekOverlay` windows and one `IME` window, Windows' own for any thread
  with windows. None is left after `close()`.
- A `WH_CALLWNDPROC` hook for our own thread id only (no DLL, nothing in another process), set while the stand-in quit.
- `GetQueueStatus(QS_SENDMESSAGE)` after asking.

In all four tries, the stand-in answered `bye` at once, without our thread taking a message. No sent message was waiting, and
the hook saw no message sent to any of our thread's windows. The whole live file, with the message taking in `StandIn.ask`
turned off for the trial, then passed 3 times out of 3. So it is not known what held the stand-in that once; it was not shown
to be our thread.

**2b. The main thread is outside `Canvas.wait` for at most about 30 ms over the stand-in; at the game's size, longer.**
- `leafpeek run`'s `play()` ran for real for 60 seconds (and again for 40), with three changes for the trial:
  - the overlay over the stand-in;
  - the shop capture's one frame played in a loop as the game's pictures, so the engine and the three plugins (Debugger,
    Market Analyzer, Progression Tracker) worked on a real game picture;
  - a scratch data folder.
- The settings window was opened halfway, by calling the Settings button's action. `Canvas.wait` was timed from each return to
  the next call.
- Over the stand-in (1000 × 700):
  - 581 drawings;
  - the longest time outside `wait` was 28.4 ms (30.2 ms in the second run);
  - after the first 10 seconds, the median was 1.5 ms and the 99th percentile 20.8 ms;
  - none was over 100 ms.
- The long ones are the canvas drawing a window again (`show` took up to 27.6 ms of the 28.4). The rest of the main thread's
  work between drawings (`watcher.step`, `host.view`, `Screen.shapes`) is small.
- Drawing at the game's full size (2560 × 1440, 5.3 times the area), timed with the same shapes and real GDI text (median of
  5):

| | settings window closed | settings window open |
|---|---|---|
| drawing window | 34.9 ms | 34.2 ms |
| controls window | 1.7 ms | 46.4 ms |

- The drawing window is drawn again when a plugin's drawing changes, and the controls window when a button or the settings
  window changes.
- At the game's size, then:
  - a drawing in which both change, with the settings window open, keeps the main thread outside `wait` for about 80 ms,
    plus the new texts' first coverage;
  - the 100 ms the follow-up names is reached only with both windows changing and several new texts at once;
  - with the settings window closed, the longest is about 35 to 40 ms.

**lp-mac's decision:** draw again only what changed, below.

## Step 7: the overlay end to end without plugins

`test_the_overlay_end_to_end_over_the_stand_in_draws_the_toolbar_a_panel_and_the_settings_window` (in test_win_overlay.py, under
the same guard):
- **What runs:** `Overlay` over the stand-in (the platform's finder replaced by one for the stand-in's class), drawing
  tests/test_host.py's `Display` for a made-up view with one plugin, for 3 seconds. The plugin has a row of two buttons, a box
  and a text. The settings window is opened first, through `Display.press("Settings")`.
- **The controls window:** alpha above 0 in the middle of the Settings button and of the settings window, and 0 everywhere
  outside the buttons and the settings window (each widened by `MARGIN`).
- **The drawing window:** the plugin's box is drawn (its outline: a `Box` is not filled).
- **After the run:** no `LeafPeekOverlay` window is left.

With part 1's test_win_own_window, the live files give 21 passed, twice. **The game was not open, so step 7's checks over the
game are left to QA.**

## Drawing only what changed (lp-mac's decision on 2b)

lp-mac decided on (b): draw again only what changed, and hand Windows only that part. The reason was the processor time taken
from the game's PC (about 10 drawings a second at about 35 ms each), not the 100 ms line. Targets, at 2560 × 1440 with real
text: the drawing window's usual drawing under 10 ms with the settings window closed, and the worst case (the settings window
opening, with new texts) under 50 ms.

**What changed:**
- `drawing.py`:
  - `bounds(shape, scale, measure)`: the rectangle outside which a shape changes no pixel. A box's outline reaches one pixel
    past its far corner; a text's is its backing; a button's and a dialog's are their rectangles, since what is inside them
    is cut to them.
  - `changed(old, new, scale, measure, same)`: the smallest rectangle holding every shape that differs, compared place by
    place in the list, at its old and new place.
  - `picture` and `controls` take `into` (the kept bitmap) and `area`. They make the area see-through again and draw every
    shape cut to it. Drawing already cut every shape to a rectangle, and a pixel depends only on the shapes over it, so this
    needed no change to how shapes are drawn. The drag floor is applied inside the area only.
- `overlay.py`:
  - `_redraw` keeps each window's last shapes, draws the changed area into the kept bitmap, and hands Windows that area.
  - The whole picture is drawn when the bitmap is new or resized, or the scale or the floor changed. A window that only moved
    is handed to Windows again without drawing.
  - `_act`'s "update" is now `UpdateLayeredWindowIndirect` (declared in `_own_windows.py` with its structure, in place of
    `UpdateLayeredWindow`), with `prcDirty` set to the area.
  - A drawing whose update fails is drawn whole the next time.
- **The profile showed one further cost**, which drawing only what changed would not have removed: a `Box` is a 1-pixel
  outline, but it was blended as a mask the size of the whole rectangle. The run's boxes include 960 × 532 and 1120 × 132, so
  this was 107 of the 151 ms that five full-size pictures took. Outlines (boxes, and the border of buttons and the settings
  window) are now four 1-pixel strips that do not overlap: each pixel gets exactly the blends it got before.

**Tests:**
- `tests/test_win_drawing.py`:
  - The changed area is exactly the union, for a changed text, an added or removed shape, two shapes changing places, scale 2,
    buttons and a dialog, and a right-aligned text.
  - For 6 random sequences of 25 drawings each, at scales 1 and 1.5, both windows drawn again in parts equal both drawn
    whole, pixel for pixel. The sequences change, add, remove and swap boxes, lines, texts and buttons, add and remove a
    dialog with contents, and turn the floor on and off.
  - Drawing inside an area leaves every pixel outside it as it was.
  - The four strips equal the old one-mask outline, for 8 sizes and 3 clips.
- Each test was checked against a broken version, in the scratch folder:
  - `changed` forgetting old places, and a box's bounds one pixel short: the parts-equal-whole test fails for 6 of 6 seeds.
  - An outline marking its last corner: the outline test fails.
- `tests/test_win_overlay_logic.py`: the fake records each update's changed area.
- `tests/platform_contract/test_win_overlay.py`: a button moved between two drawings takes the mouse at its new place and no
  longer at its old one (`WindowFromPoint`), and an unchanged button keeps it. So Windows shows an update handed in part.

**Before and after.** A real `play()` ran for 40 seconds over the stand-in, as for 2b, with the settings window opened halfway.
Every drawing's shapes were kept. That sequence was then drawn again at 2560 × 1440 with real GDI text, each way with its own
text cache:
- Before: whole windows, outlines as one mask.
- After: only what changed.
Times are per drawing, both windows; the medians are of drawings that drew anything.

| | before | after |
|---|---|---|
| settings window closed: median, 99th percentile, longest | 28.4, 28.8, 29.1 ms | 1.6, 2.0, 6.3 ms |
| settings window open: median, 99th percentile, longest | 27.5, 37.8, 49.2 ms | 1.7, 2.3, 2.9 ms |
| the settings window opening | 42.1 ms | 25.2 ms |
| the first drawing, every text new | 32.9 ms | 10.8 ms |

Both targets are met. Over the stand-in, the longest time the main thread was outside `Canvas.wait` went from 28 to 10.5 ms.

**`prcDirty` helps, but only a little in absolute terms** (200 updates each, on our own windows; at the game's size, our
controls window placed off every monitor):

| | whole | a 200 × 40 part |
|---|---|---|
| 1000 × 700, over the stand-in | 0.076 ms median, 0.248 ms slowest | 0.031 ms median, 0.094 ms slowest |
| 2560 × 1440 | 0.278 ms median, 3.448 ms slowest | 0.063 ms median, 0.112 ms slowest |

The saving that mattered was in our own drawing; Windows' part was already small. `prcDirty` is kept, since it costs one
structure.

**In passing:**
- Part 1's comment 20261212T164523Z.md had been committed with Windows line endings, and now has plain ones.
- `tests/test_win_drawing.py`'s `over` docstring had a tab and a bell character where backticks belonged, from a PowerShell
  string in step 3. Fixed.

The subset and the live files after this change are below, with the commit.

**Checks after this change:**
- The plan's subset, with test_overlay, test_settings_window and test_host: 378 passed, 12 skipped. check-rules exits 0.
- The live files (test_win_overlay with part 1's test_win_own_window): 22 passed in three runs.
- Two other runs were disturbed by the owner working at the PC:
  - Once, Windows' Alt+Tab switcher (class `XamlExplorerHostIslandWindow`, title "Task Switching") came to the front over the
    stand-in. The drag-floor test then found that window under the point, and two teardowns found the foreground changed.
  - Once, the browser came to the front.
- LeafPeek sends no keys, and the foreground check is there to notice exactly such changes.

## Step 8: what needs part 2, `leafpeek run` end to end, and the first `win-` task

Part 2 was already in main when this branch was made, so nothing needed merging first.

- **The log's first line**: `started_line` is built on `system_details()`, with LeafPeek's platform package imported inside
  the function as `platforms`. `import platform` and both old lines are gone. `tests/test_logs.py` checks the exact line, and
  with Python's `platform` answering as a Mac (26.1, arm64) it ends "on macOS 26.1 (arm64)", as today's line does. On Windows
  it reads `LeafPeek 0.0.1 started, with Python 3.14.10 on Windows-11 (AMD64)`. The plan's expected text, "on windows
  (Windows-11-...)", was older than part 2's `system_details()`; the spec's wording ("Windows-11 (AMD64)") is what holds.
- **Detached starts**, in part 2's files:
  - `Processes.start` takes `Sequence[str] | str` and `detached: bool = False`; the docstring says both.
  - base.py gains `DETACHED` and a `Detached` class put before each system's `Child` (`DetachedPosixChild`,
    `DetachedWinChild`), whose `end_all()` and `ask_to_stop()` raise ValueError.
  - POSIX: `start_new_session=True` as before; a string command raises ValueError, and so does `detached` with `stoppable`.
  - Windows: no job, `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB` without `CREATE_NO_WINDOW`. On an OSError with
    `winerror == 5` it starts once more without `CREATE_BREAKAWAY_FROM_JOB`, and logs that at info. A string is passed as the
    command line as written, for any start.
- **desktop.py**:
  - `_start` calls `platform.processes().start(command, stdin=DEVNULL, stdout=PIPE, stderr=STDOUT, detached=True)`, turning
    `OSError` into `CouldNotStart` as before.
  - `_wait` reads the output on a daemon thread named as the waiting thread, joins it for at most `WAIT`, then calls
    `child.wait(<what is left>)`.
  - `None` says nothing; a checked non-zero code reports the first line read.
- **Tests:**
  - `tests/test_processes.py`, acceptance criterion 15:
    - A program started normally starts an "editor" detached and writes its number. Ending the first program's group (on
      Windows, its job) leaves the editor running until it ends by itself.
    - A detached child's `end_all()` and `ask_to_stop()` raise; its exit code and pipe work.
    - `detached` with `stoppable` raises on both systems.
    - A string command raises on POSIX, and on Windows reaches the program as written (`/select,"a b"` read as
      `/select,a b`).
    - With a fake `Popen`, on any computer: a refused break-away (error 5) is tried once more without the flag, and never
      with `CREATE_NO_WINDOW`; any other error is raised after one try.
  - `tests/test_desktop.py`: the fake program is a `Child` (`stdout`, `wait`), holding its output open while it runs, as
    Notepad does. The test of `subprocess.Popen`'s arguments became one of `processes().start`'s, `detached=True` included.
  - `tests/test_os_boundary.py`: `ALLOWED` and `STARTS_ALLOWED` are both empty now, and the docstring says it.
- **`leafpeek run` stops when asked**:
  - `play()` keeps a plain list as its flag, not a `threading.Event` as the plan said. Part 2's `StopRequests.handle` says a
    handler must take no lock, and `Event.set` takes the one `Event.wait` may hold.
  - `platform.stop_requests().handle(...)` is called just before the overlay's loop. `until` also ends when the flag is set,
    and `ignore()` is called after `host.stop()`.
  - `tests/test_run.py` (criterion 12): with a fake `StopRequests` (`tests/fakes.py`), a request in the middle of the loop
    makes `until()` true. The host then stops, with requests handled during the loop and ignored after.
  - The two older tests that call `play()` (test_run and test_settings_window_tools) now use the fake too. Otherwise the real
    handlers, and `ignore()`, would reach pytest's own process and leave Ctrl+C ignored for the rest of the run.
- **OpenBLAS**:
  - `leafpeek/cli.py`'s `limit_threads(argv)` sets `OPENBLAS_NUM_THREADS=1` with `setdefault` when the first word not
    starting with `-` is `run` or `record`. `main` calls it first.
  - `tests/test_cli_openblas.py`, criterion 13, in a fresh Python each time:
    - `run`, `record`, `--debug run` and `run --page` set it;
    - `info`, `overlay`, nothing, `--version` and `read run` do not;
    - a value already set is kept;
    - importing `leafpeek.cli` does not import NumPy.

**Without the game** (scratch `run_check.py`, in a hidden console of its own, with a scratch data folder): `leafpeek.exe run`
was started three times with `CREATE_NEW_PROCESS_GROUP`, and after 20 seconds sent `CTRL_BREAK_EVENT` to that group, which is
LeafPeek's own.

| run | exit code | ended after | left running | core's paged memory at 20 s |
|---|---|---|---|---|
| plain (OpenBLAS limited by `run`) | 0 | 0.12 s | none | 40.2 MB |
| `LEAFPEEK_DEVELOPMENT=1` | 0 | 0.08 s | none | 41.6 MB |
| `OPENBLAS_NUM_THREADS` set to the number of cores (as without the limit) | 0 | 0.13 s | none | 522.9 MB |

- Each printed "Running with Debugger, Market Analyzer, Progression Tracker", with ", Development" in development mode.
- Each core log's first line reads `LeafPeek 0.0.1 started, with Python 3.14.10 on Windows-11 (AMD64)`.
- Afterwards no Python or leafpeek process was running at all.
- The memory is the core's real interpreter, not the virtual environment's launcher (0.9 MB). The plugins' own interpreters
  were not measured.
- **The limit saves about 480 MB of committed memory in the core**, so it stays.

**The game was not open**, so the 60-second run over the game, and the game's picture rate with and without it, are left to QA.

**`tasks/win-overlay-keeps-keyboard.yaml`**: as tasks/shop-scrolling.yaml is written, with the instructions of decision 7 in
plain words. It asks the owner to note after which click, if any, the arrow keys stopped working. `tests/test_tasks.py`
passes. The item waits at QA for its result, with the rest of the owner's QA.

**Checks:**
- The plan's subset (with test_cli_openblas, test_tasks, test_settings_window_tools, test_overlay, test_host, test_settings_window
  and test_mac_overlay): 395 passed, 13 skipped.
- test_processes in its own console: 17 passed, 2 skipped (POSIX only).
- check-rules exits 0.

At lp-mac's question, the task's last sentence ("note after which one") is gone. The Development panel has no place for a note,
and the owner's requests go through task files, not chat; the recording itself shows when the character stops moving.

## Step 9: documents and records

- `docs/recordings.md`:
  - "Collection tasks" gives the PowerShell command for development mode on Windows.
  - "Watching for results" says how to watch on Windows: Git Bash's `tail -n 0 -F` as written, or PowerShell's `Get-Content
    -Wait -Tail 0`, which needs the file to exist first, or a few lines of Python that wait for it.
- `README.md`:
  - The intro says capture works on Mac and Windows.
  - "Setup on Windows" says `leafpeek run` works (not in exclusive full screen), keeps the keyboard with the game, stops with
    Ctrl+C or Ctrl+Break, and that the wheel goes to the game.
  - "(Mac only)" is gone from the overlay example.
- `docs/design.md`:
  - Section 2: how the overlay is kept to its own windows (`_own_windows.py`, `_act`, the syntax-tree test, the stand-in test).
  - Section 5: `detached` in `Processes.start`, what a detached program is on each system, and `Opener`.
  - 5.3a: an "Overlay" bullet in place of "Not yet: the overlay". It covers the two layered windows, step 1's measurements
    and the drag floor, drawing only what changed, stacking, the pure drawing module and GDI text, the Tk note, and the
    exclusive-full-screen and wheel gaps. "Not yet" keeps hotkeys.
  - 12.5: `leafpeek run` stops gracefully on Ctrl+C and on another program's request (`SIGTERM` on a Mac, `CTRL_BREAK_EVENT`
    on Windows); the OpenBLAS limit and what it saves.
  - 12.8: Mac and Windows both have an overlay, each with how it takes the mouse. The sentence that every button is a window
    of its own, true only on the Mac, became one for both.
  - 15: `platform/win/` in the package layout.
- **The capability and taxonomy records** (`tcw capabilities set` and `tcw taxonomy`) are left to lp-mac, since `tcw` is not
  installed on the Windows PC:
  - `leafpeek.capabilities/apps/overlay`, `.../tools/overlay`, `.../tools/settings-window` and
    `.../tools/development-tasks` (step 8 has run);
  - the Vocabulary term `leafpeek.taxonomy/overlay`;
  - the check of `leafpeek.taxonomy/platform-layer`.

lp-mac made the records (98535f1): the four capabilities are set as the spec says, `leafpeek.taxonomy/overlay` is added, and
`leafpeek.taxonomy/platform-layer` already read the spec's sentence. `tcw validate` is clean on the Mac.

## Step 10: final checks on Windows

At 37e1b76, with lp-mac's 98535f1 pulled afterwards (records only):
- **The whole suite**, in a hidden console of its own (TMPDIR unset, TEMP and TMP the user's own): 2029 passed, 244 skipped, in
  4 minutes 21 seconds. OpenCV printed a warning about an incomplete PNG, most likely from a test that gives it a broken file on
  purpose; the run passed.
- **Step 6's live tests**, with the guard (no window of the game's class open), test_win_overlay with part 1's
  test_win_own_window: 22 passed. Step 7's test is among them; step 8's checks are above.
- **check-rules** exits 0.

The checks over the open game (steps 7 and 8) and the `win-overlay-keeps-keyboard` task are left to the owner's QA. The item
stays at implement.
