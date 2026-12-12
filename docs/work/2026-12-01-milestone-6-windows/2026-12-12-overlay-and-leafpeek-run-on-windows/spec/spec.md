# Spec: Overlay and leafpeek run on Windows

The facts about the Windows PC come from the Windows session's survey for this part (comment of 2026-12-12T18:15 on this item,
referred to as "the survey", with its point number), and the owner's rule that system-specific code goes behind interfaces in
`leafpeek/platform` (comment of 2026-12-12T17:00, "the owner's rule"). This version takes in plan review 1 (comment of
2026-12-12T18:35, "review 1", with its finding number).

## Capability changes

- **Changed** `leafpeek.capabilities/apps/overlay`: gaps become "With a host on another computer, the developer brings the
  connection. On Windows, wheel turns over the settings window are not taken by it: Windows sends them to the window with the
  keyboard focus, which is the game's. The overlay is not shown over a game in exclusive full screen." ("Mac only" goes.)
  Status stays Partial.
- **Changed** `leafpeek.capabilities/tools/overlay`: "Mac only." leaves its gaps; status stays Partial for the gap that remains.
- **Changed** `leafpeek.capabilities/tools/settings-window`: the body's "shows the log in Finder" becomes "shows the log in
  Finder or Explorer", and the gap "Mac only (no overlay on Windows yet; the Windows commands for opening files are tested with
  stand-ins)." goes. Status stays Partial ("No settings are edited inside the window" remains).
- **Changed** `leafpeek.capabilities/tools/development-tasks`: the gap "Mac only (like leafpeek run)." goes. Status stays Supported.
- **Taxonomy, new** `leafpeek.taxonomy/overlay` (Vocabulary): "The see-through windows LeafPeek draws over the game's window:
  shapes, buttons and the settings window. They let clicks through except on buttons and the settings window, never take the
  keyboard, and are not in LeafPeek's own pictures." The word is used throughout the design and the capabilities but was never
  registered; this part makes its second implementation.
- **Taxonomy, changed** `leafpeek.taxonomy/platform-layer`: the description becomes this sentence, written identically in part
  2's spec, since both parts add to the layer:

  > The code that differs between operating systems (finding the window, taking pictures, permissions, hotkeys, the overlay's
  > windows, opening the player's own programs, starting programs and ending them with everything they start, asking a program
  > to stop, and describing the system), behind interfaces.

  It is set once, by whichever of the two parts reaches its records step first; the other checks that the record already reads
  exactly this.

## Problem

`leafpeek run` builds an `Overlay` (leafpeek/tools/run.py:76), and `Overlay` refuses to start when the platform has no canvas
(leafpeek/overlay.py:146-147). The Windows platform has `overlay=None` (leafpeek/platform/win/__init__.py:21), so on Windows
`leafpeek run` prints "drawing over the game is not supported on this system yet" and exits 1 (run.py:78-80). Without it the
owner cannot see the Development plugin's panel on Windows, so no collection task can be collected there (docs/recordings.md,
"Collection tasks").

Four things are missing or in the wrong place:

1. **No Windows canvas.** `Canvas` (leafpeek/platform/base.py:142-163) has only the Mac implementation
   (leafpeek/platform/mac/overlay.py:163), built on AppKit panels.
2. **Opening a file or folder is decided outside the platform layer.** leafpeek/desktop.py picks commands by `sys.platform`
   (:58, :81-93) and uses `os.startfile` (:51), sites on the owner's rule's allow-list (tests/test_os_boundary.py:147-149). It
   also starts programs with `subprocess.Popen` (:48), which part 2's start rule makes a site outside leafpeek/platform/, with
   that line as the rule's one allowed site, marked "part 3" (part 2's spec, decision 2).
3. **Describing the system is outside the platform layer.** `logs.started_line` (leafpeek/host/logs.py:62-65) uses
   `sys.platform` and the standard `platform` module (`mac_ver` and `platform` on line 64, `python_version` and `machine` on
   line 65), also on the allow-list (test_os_boundary.py:151-152). Part 2 adds `system_name()` and `system_details()` to the
   platform layer (its spec, decision 1); this part builds the log's line on `system_details()` and adds no way of its own to
   describe the system (review 1, finding 7).
4. **Stopping plugins on Windows.** The host starts each plugin in its own POSIX session and ends it with `os.killpg`
   (leafpeek/host/plugins.py:245, :407; the request's "POSIX-only calls"). That is part 2's
   (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows: child processes and graceful
   stop). This part uses part 2's interfaces and does not build them. It does make `leafpeek run` itself stop gracefully when
   another program asks (decision 9), since on Windows nothing but Ctrl+C typed in its own console could stop it cleanly.

The survey's sweep (point 5) found nothing else Mac-specific in the run path (run, host, screen). The repository-wide sweep for
system-specific code outside `leafpeek/platform/` is tests/test_os_boundary.py itself: after this part its allow-list holds
only part 2's sites.

## Goals

1. On Windows, `leafpeek.platform.current().overlay` makes a canvas that satisfies `Canvas`'s contract (base.py:142-147): it
   draws boxes, lines and texts over the game's drawing area, lets every click through except on buttons and inside the
   settings window, never takes the keyboard or becomes active, follows the game, hides when the game is not on screen, and is
   not in LeafPeek's own pictures.
2. Its drawing of shapes is a pure module, tested on any computer; the parts that need Windows are tested on the Windows PC
   with windows LeafPeek makes itself, with no game and no owner.
3. Nothing in the canvas sends the game a message or input: the game's window is only ever the subject of a question, and
   every call that changes a window is given only windows the canvas made (one exception, the reference window of decision 3,
   which is never the game).
4. Opening a file or folder is an interface in `leafpeek/platform/`; the programs it starts are started through part 2's
   `processes().start` with a new option, `detached`, for a program LeafPeek starts for the player and does not end (decision 5);
   and the log's first line is built on part 2's `system_details()`. tests/test_os_boundary.py's allow-list loses every
   desktop.py and host/logs.py entry, and its start rule loses its one allowed site (desktop.py:48).
5. Once part 2's child processes and graceful stop have landed, `leafpeek run` on Windows starts, runs its plugins, draws, and
   stops cleanly, whether stopped by Ctrl+C in its console or asked by another program (decision 9), and the Development
   plugin's tasks can be collected on Windows.
6. docs/recordings.md says how to watch `tasks/events.jsonl` on Windows.
7. `leafpeek run` and `leafpeek record` start with `OPENBLAS_NUM_THREADS=1` unless it is already set (decision 10).
8. Nothing else changes on the Mac: `.venv/bin/pytest` passes as before, and the Mac canvas is untouched. Three changes there are
   on purpose: `SIGTERM` becomes a graceful stop of `leafpeek run` (decision 9), `Canvas`'s docstring says what wheel turns do on
   Windows (decision 2), and the `open` command desktop.py starts runs in a session of its own (decision 5). The log's first
   line reads as today on both systems (decision 5).

## Non-goals

- Child processes and graceful stop on Windows (part 2), apart from the `detached` option this part adds to part 2's
  `Processes` once part 2 has built it (decision 5), and everything else in tests/test_os_boundary.py's allow-list
  (host/plugins.py, host/process.py, tools/browser_app.py, tools/browser_share.py, frames/recording.py).
- Hotkeys, the font set (part 4), the capture agent (part 5).
- Rescaling Tk windows between monitors (decision 6 says why).
- Exclusive full screen: the owner plays in borderless full screen (survey point 7c). If the game offers exclusive full
  screen, the overlay may not show over it; that is a recorded gap, not fixed here.
- Any change to the Mac canvas or to what `Canvas` promises on the Mac (its docstring only gains the Windows wheel note).
- Making the core's own numerical work faster or slower: decision 10 only limits OpenBLAS's threads.
- Changing the Mac's "one window per button" design (decision 2 explains why Windows differs).

## Design

Terms used below:

- A **layered window** is a Windows window whose whole picture the program hands to Windows as a bitmap with an alpha (see-through)
  value per pixel (`UpdateLayeredWindow`); Windows blends it over whatever is beneath. The program never paints it in answer to
  Windows' requests.
- **Premultiplied** colour is colour already multiplied by its alpha, which `UpdateLayeredWindow` requires (a half see-through
  white pixel is stored as (128, 128, 128, 128)).
- The **z-order** is the order in which windows lie on top of each other. A **topmost** window lies above every window that is not
  topmost.
- **Cloaked** (part 1): a window Windows keeps but draws on no screen.
- The **message pump** is the loop that takes the messages Windows queues for a thread's own windows (a click, a mouse move)
  and hands each to the window's own function, its **window procedure**.
- **GDI** is Windows' old drawing library; a **DIB section** is a bitmap in ordinary memory that GDI can draw into and NumPy can read.
- **Capturing the mouse** (`SetCapture`) means one of our windows receives the mouse's moves and its button release even when
  the pointer leaves it, as during a drag.

### 1. WinCanvas and the pure drawing module

**Files.** `leafpeek/platform/win/drawing.py` (pure: NumPy only), `leafpeek/platform/win/overlay.py` (`WinCanvas`, the window
procedure, the message pump), `leafpeek/platform/win/_own_windows.py` (the declarations of every function that makes or
changes a window, below), and two questions added to `leafpeek/platform/win/_system.py`. `win.platform()` returns
`overlay=_canvas`, a function that imports `overlay.py` and makes a `WinCanvas`, as the Mac's does
(leafpeek/platform/mac/__init__.py:6-9).

**Decision: two full-size layered windows over the game's drawing area** (the survey's point 1 window, and decision 2's
"controls" window). Both are `WS_POPUP` with `WS_EX_LAYERED | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW` (layered; never activated by
a click; no taskbar button or Alt+Tab entry); the drawing window also has `WS_EX_TRANSPARENT` (every click goes through it).
Topmost is set by `SetWindowPos`, not as a creation style, since decision 3 switches it. Both are shown with
`ShowWindow(SW_SHOWNOACTIVATE)` and moved with `SWP_NOACTIVATE` always.

Reason: the survey measured exactly this window over the game at 2560 × 1440 (point 1): the game stayed the foreground window
and kept drawing, the game's own capture did not include it, a 0.65-alpha backing blended as expected, and a full-size
`UpdateLayeredWindow` took 0.3 ms median, 3.4 ms worst. Tk cannot do it: it has only a colour key or whole-window alpha, so it
cannot draw half see-through backings (survey point 2).

**The pure drawing module** (`drawing.py`) turns shapes into a premultiplied blue-green-red-alpha NumPy array of the window's
size, in physical pixels, given the scale (screen pixels per pixel of the game's picture, as the Mac's `_view.scale`,
mac/overlay.py:181) and an offset. It needs no Windows call, so it runs and is tested on any computer:

- **Box**: a 1-pixel outline of the rectangle, in its colour (the Mac strokes a 1-point path, mac/overlay.py:34).
- **Line**: a 1-pixel line between its ends, in its colour, without smoothing.
- **Text**: a backing rectangle of the text's measured size, `background` solid or black at 0.65 alpha (as the Mac,
  mac/overlay.py:25), then the text in its colour. `right=True` puts its top-right corner at (x, y).
- **Button** (for decision 2's window): background `#202830` at 0.85, a 1-pixel border `#a0b0c0`, white text centred, or with a
  `detail` the text at the left and the detail at the right, 4 × scale pixels in (the Mac's colours and margins,
  mac/overlay.py:83-103).
- **Dialog**: background `#202830` at 0.92 with a `#a0b0c0` border, then its boxes, lines and texts, then its buttons, all
  where they are in the game's picture (as every shape; `Dialog`'s docstring) and cut to its rectangle (mac/overlay.py:130-140,
  whose view subtracts the dialog's corner only because the view lies at that corner, and the contract's order,
  base.py:143-145).
- **Overlapping buttons**: the first in the list lies on top, as on the Mac (`MacCanvas._show_buttons` puts each button's
  window directly above the drawing, so the first ends highest), the dialog's buttons too.

**Text from GDI, alpha from coverage (survey point 2).** GDI draws text but writes no alpha, so text is drawn white on black
with greyscale smoothing (`ANTIALIASED_QUALITY`; not ClearType, whose coloured fringes look wrong on a see-through window) into
a small DIB section, and the **coverage** of each pixel (how much of it the letter covers, 0-255) is the largest of its blue,
green and red. The pure module then blends the text's colour over its backing with that coverage as alpha. So `drawing.py`
takes text as two functions it is given: `measure(text, font, size) -> (width, height)` and `coverage(text, font, size) ->
uint8 array`. On Windows they are GDI's (`CreateFontW`, `GetTextExtentPoint32W`, `TextOutW`, about 0.01-0.02 ms a text, survey
point 2); in tests they are fakes (a solid block per letter), so every blend is checked on any computer. Text uses Consolas
(fixed width, as the Mac's monospaced font for `Text`), buttons Segoe UI (as the Mac's system font); fonts are made once per
size and kept until `close()`. Pillow is not added (it is not a dependency).

**Drawing only what changed** (lp-mac's decision after step 7, which measured the cost of drawing whole windows). Each window
keeps its bitmap between drawings. `show()` compares the new shapes with the last ones, place by place in the list, by what
they look like (a button's action is left out). It draws again only inside the smallest rectangle holding every shape that
differs, at its old and its new place (`drawing.changed`). Outside that rectangle each pixel has the same shapes over it in the
same order, so it is unchanged. It then hands Windows only that rectangle (`UpdateLayeredWindowIndirect` with `prcDirty`).
- The whole picture is drawn when the bitmap is new or resized, or the scale or the drag floor (decision 2) changed.
- A window that only moved is handed to Windows again without drawing.
- When nothing changed, it only places the windows (decision 3).
- A box's and a panel's outline is drawn as four 1-pixel strips, not as a mask the size of the rectangle.

**The declarations (review 1, finding 9).** `_system.py` promises that nothing declared there sends anything to a window, so the
functions that make or change windows do not go there. They go in a module of their own, `_own_windows.py`, in groups:
`own_windows()` (user32: register a class, make, place, show, update and destroy windows, capture the mouse, the message pump)
and `gdi32()` (fonts, DIB sections, text). `_system.py`'s existing user32 group gains only the two questions decision 3 adds,
`GetWindow` and `GetWindowLongPtrW`. Each is declared on first use, as today (`_system.py`:1-6), so importing touches nothing on
a Mac. Part 1's test that every declared function has its argument and result types extends to the new module. Part 2 makes
`_jobs.py` for its process functions on the same reasoning.

**The game's window only as a question.** Every call that changes a window (`SetWindowPos`, `ShowWindow`,
`UpdateLayeredWindowIndirect`, `DestroyWindow`, `SetCapture`) goes through one method of `WinCanvas`, `_act`, which refuses (raises):

- a target handle the canvas did not make itself;
- for `SetWindowPos`, an "insert after" that is not one of the canvas's own windows, `HWND_TOPMOST`, `HWND_NOTOPMOST`, or the
  reference window decision 3 found in this same `show()` call;
- the game's handle (`window.id`) in any argument, even if it were somehow one of the above.

A syntax-tree test reads `overlay.py` and fails if any of those function names appears anywhere but inside `_act`, so no later
change can call one around it. A test with a fake user32 shows each refusal. The canvas never calls `SetForegroundWindow`,
`SetActiveWindow`, `SetFocus`, `BringWindowToTop` or `SwitchToThisWindow`; adding them to the rules check is a separate item
(the psutil rules item).

**Display scaling.** Windows fixes a window's scaling mode when it is made, from the thread's setting at that moment. The
canvas makes its windows, and places them, inside part 1's `dpi.physical_pixels()` (leafpeek/platform/win/dpi.py:43-63), so
its windows work in physical pixels even in a program that embeds LeafPeek without `prepare_process()`. The game's
`GameWindow.screen` is already in physical pixels (part 1). When a window crosses to a monitor of other scaling, Windows sends it
`WM_DPICHANGED` with a suggested new size; the canvas ignores it (answers 0), because every `show()` places its windows from the
game's rectangle in physical pixels.

**The message-pump wait (survey point 5).** `wait(seconds)` loops until the time is up: `MsgWaitForMultipleObjects` with no
handles, `QS_ALLINPUT` and the time left (it returns when a message arrives or the time ends), then `PeekMessageW(PM_REMOVE)`
and `DispatchMessageW` for every message queued, which calls the window procedure for our windows. Like the Mac's
(mac/overlay.py:242-247), it returns early once a drag move has been handled and 0.03 seconds (`SMOOTH`) have passed since the
wait began, so a dragged toolbar follows the mouse at about 30 drawings a second. Ctrl+C is noticed between waits of at most
the time left (0.1 s at the overlay's rate), since Python handles it whenever control returns from Windows. Under `leafpeek run`
Ctrl+C is a stop request that sets a flag (decision 9); without one (`leafpeek overlay`, tests) it raises `KeyboardInterrupt`.

**Exceptions inside the window procedure (review 1, finding 5).** The procedure is a ctypes callback, and an exception cannot
cross back through Windows. So it catches `BaseException`: an ordinary exception is logged and the message answered as
handled; a `KeyboardInterrupt` (Ctrl+C arriving while Python runs the procedure) is kept on the canvas and raised again by
`wait()` right after the `DispatchMessageW` that ran the procedure returns, so Ctrl+C still ends `leafpeek overlay`. Any other
`BaseException` (`SystemExit`) is kept and raised again the same way.

**Closing.** `close()` destroys our windows, releases the mouse if captured, deletes fonts, DIB sections and drawing contexts,
and unregisters the window class. A second `close()` does nothing. Everything runs on the main thread (`Canvas` is "used on the
main thread only", base.py:147).

### 2. Buttons and the settings window: one controls window that takes clicks only where it draws

**Decision: one more full-size layered window, the controls window, above the drawing window, without `WS_EX_TRANSPARENT`,
holding every button and the settings window.** Windows' documented rule for layered windows is that hit testing follows the
window's shape and transparency: where a pixel's alpha is zero, the click goes through to the window beneath. The controls
window draws only buttons (alpha 0.85) and the settings window (0.92) and leaves every other pixel at alpha 0, so a click on a
button or inside the settings window reaches the controls window and every other click reaches the game.

Reasons, against the survey's "each button its own small window" (point 4) and the Mac's design:

- **Two windows to stack, not one per button.** Decision 3 orders our windows at each drawing when the game is covered. The
  Mac does this for the drawing panel, each button window and the dialog's windows (mac/overlay.py:204-235). With one controls
  window, the order is fixed (controls above drawing) and only one pair moves.
- **The dialog's "above every button" rule becomes painting order.** The pure module paints buttons, then the dialog, then the
  dialog's buttons, each group from the last to the first, so the first lies on top as on the Mac. The hit test searches the
  same list from the top: the dialog's buttons from the first, then the dialog's rectangle (which takes the click and does
  nothing), then the other buttons from the first. Both are pure functions over the shapes, tested anywhere.
- The cost is one more full-size bitmap (14.7 MB at 2560 × 1440) and redrawing it when a button changes; the survey's timing
  (0.3 ms for a full-size update) makes that small.

**If the build finds that layered windows' hit testing does not let clicks through alpha 0** on the Windows PC (plan step 1
checks it with windows LeafPeek makes itself, no game), the fallback is the survey's design: one small layered window per button
and one for the settings window, ordered in the same list. The plan says which was built.

**Clicks never take focus.** `WS_EX_NOACTIVATE` keeps a click from activating the window; the window procedure also answers
`WM_MOUSEACTIVATE` with `MA_NOACTIVATE` (do not activate, and keep the click), so the game stays the foreground window and keeps
the keyboard.

**What the window procedure does** (its decisions are pure functions; the procedure only translates messages):

- `WM_LBUTTONDOWN`: find the shape under the pointer (the hit test above). A button: call `press()` (as the Mac on mouse down,
  mac/overlay.py:65-68), remember the pointer's screen position and the button, start a drag (below), and capture the mouse
  with `SetCapture` on the controls window. The dialog's background: nothing.
- `WM_MOUSEMOVE` while a button is held: `dragged(dx, dy, False)`, where dx and dy are the pointer's movement since the press
  in pixels of the game's picture (screen pixels ÷ scale). The position is the screen position at the time of the message
  (`GetMessagePos`), not one relative to the window, because a dragged handle moves the window's contents under the pointer (as
  the Mac, mac/overlay.py:78-81). A `WM_MOUSEMOVE` whose key flags lack `MK_LBUTTON` (the left button is no longer down, so its
  release went elsewhere) ends the drag as if let go at the last position heard while it was held.
- `WM_LBUTTONUP`: `dragged(dx, dy, True)`, then release the mouse (`ReleaseCapture`).
- `WM_CAPTURECHANGED` while a button is held (the capture was lost, for example to Alt+Tab): the drag ends as if let go, at the
  last position. `hide()` and `close()` during a drag end it the same way.
- Right and middle buttons, double clicks and `WM_MOUSEWHEEL` arriving at the controls window: taken and dropped, as the Mac's
  dialog drops them (mac/overlay.py:118-128).
- Anything else goes to `DefWindowProcW`. Exceptions are handled as decision 1's "Exceptions inside the window procedure" says.

Which of these a message leads to (press, move, release, end, nothing) is one pure function of the message, its key flags and
the drag's state, tested anywhere.

A `Button`'s own `press` and `dragged` already catch a plugin's mistakes (leafpeek/overlay.py:97-108), so the procedure only
guards LeafPeek's own code.

**Drags reach our window wherever the pointer goes (review 1, finding 3).** `SetCapture` called by a program that is not in
the foreground is not enough on its own: Windows may still send the mouse's moves and the button's release to whatever window is
under the pointer, and once the pointer leaves the button that is the game (alpha 0 lets the click through). So while a drag is
under way, every pixel of the controls bitmap gets at least the **drag floor**: the smallest alpha that still makes Windows'
hit test pick the controls window, measured in plan step 1 (expected 1 of 255, which cannot be seen). The whole game area then
belongs to the controls window until the drag ends, when the bitmap is drawn again without the floor. A drag is at most a few
seconds of a held button, during which a click on the game is not possible anyway. Nothing in the build sends real input, not
even to our own windows (`SendInput` stays forbidden), so whether moves and the release really arrive is checked only at QA;
the build checks the floor with `WindowFromPoint`, a question.

**Wheel turns: a gap (review 1, finding 12).** Windows sends `WM_MOUSEWHEEL` to the window with the keyboard focus, which is
the game's, since the overlay never takes the focus. Windows' "Scroll inactive windows when I hover over them" setting may pass
some turns to the window under the pointer, but the design cannot rely on a setting the player controls. So on Windows the settings window cannot take wheel turns, and a wheel turn over it may reach
the game. Taking the focus to stop it would break the rule that the overlay never takes the keyboard. It is a recorded gap:
`Canvas`'s docstring (base.py:143-147) gains "On Windows, wheel turns go to the window with the keyboard focus, so a dialog
does not take them", and the capability apps/overlay says so. The QA plan records what happens with the setting on and off.

### 3. Stacking: topmost, or just above the game when another window covers it

The contract (design 12.8): the overlay "stays above [the game] when it is clicked, lies below any other program's window that
covers it". The Mac does this with a covered check and two placements (mac/overlay.py:186-194).

**Decision.**

- **Not covered**: both windows topmost (`SetWindowPos(own, HWND_TOPMOST, ..., SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE)`),
  controls directly above drawing. A click on the game cannot put it above a topmost window, so nothing flickers.
- **Covered**: both windows not topmost, placed directly above the game and below whatever covers it. With `R` the first window
  above the game that is not ours (walking upwards from the game with `GetWindow(..., GW_HWNDPREV)`, skipping our own),
  `SetWindowPos(controls, R, ...)` (which places our window directly beneath `R`, and makes a topmost one of ours ordinary:
  measured, implement round 3) and `SetWindowPos(drawing, controls, ...)`, each with `SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE |
  SWP_NOOWNERZORDER`. Nothing moves when our windows already lie directly above the game in that order, and controls is topmost
  or not as the placement wants.
- **Covered, and `R` is topmost** (the taskbar over the edge of a game in a window, or an always-on-top program; review 1,
  finding 8): placing our window beneath a topmost `R` makes ours topmost too, so as built (review 1, fix 1, measured in
  implement round 2) controls is placed beneath `R` and then given `HWND_NOTOPMOST`, which puts a topmost window at the top of
  the windows that are not: directly above the game, even once a click raised the game there, and still beneath `R`; drawing
  goes after controls. `HWND_NOTOPMOST` alone does nothing to a window that is already not topmost, and `HWND_TOP` did not move
  a window of a program not in the foreground. Whether `R` is topmost is read from `WS_EX_TOPMOST` in the `GWL_EXSTYLE` value
  the walk already reads, for hidden windows too. A game that is itself topmost has only topmost windows above it; then ours go
  beneath `R` and stay topmost (review 2, fix 3), since not topmost would put them beneath the game. Which of the three placements applies is a pure
  function over the walk's records, tested anywhere.
- **The covered check** (the survey's point 3, made pure): walking `GW_HWNDPREV` upwards from the game, the game is covered when
  any window that is not ours is visible (`IsWindowVisible`), not minimized, not cloaked, does not let clicks through (no
  `WS_EX_TRANSPARENT` in `GetWindowLongPtrW(GWL_EXSTYLE)`: other click-through overlays, such as Discord's and Steam's, cover
  nothing), and overlaps the game's drawing area by at least 8 pixels each way (the Mac's 8 points, mac/windows.py:131). Its
  rectangle is `DWMWA_EXTENDED_FRAME_BOUNDS`, the visible window, as part 1 uses for the game. The walk takes at most 1,000 steps
  and stops at a handle that has gone during the walk (`GetWindow` gives 0 for it, as at the top, and `IsWindow` tells them
  apart) or one met twice: `GetWindow`'s documentation warns that a loop can run forever or meet a destroyed window. A walk
  stopped by any of these did not reach the top, and the placement before it is kept (logged once). Each window is read through records (handle, visible, minimized, cloaked, click-through,
  topmost, rectangle), and the decision is a pure function over them, tested with made-up records anywhere.

When the game is covered and the player clicks it, the game rises above our windows (now not topmost) until the next drawing, at
most 0.1 s later, when the check finds it no longer covered and makes them topmost again. The Mac avoids that flicker only when
not covered too; the QA plan looks for it.

**Rules (design section 2).** Two questions must be answered: do `GetWindow(game, GW_HWNDPREV)` and `SetWindowPos` with
another window as "insert after" send that window a message or change it?

- **`GetWindow`** reads the window manager's own list of windows, like `IsIconic` or `GetClientRect` that part 1 already calls on
  the game: it is "asking the operating system which windows exist and where they are", the first of the two allowed ways.
  Microsoft's documentation records the messages a function sends where it sends any (for example, `GetWindowTextW`'s page says
  when it sends `WM_GETTEXT`), and `GetWindow`'s page names none.
- **`SetWindowPos`** is never given the game at all (`_act` refuses it, decision 1). Its "insert after" is `R`, the window
  just above the game, `HWND_TOPMOST`, `HWND_NOTOPMOST` or one of ours.
  The documentation says `WM_WINDOWPOSCHANGING` and `WM_WINDOWPOSCHANGED` are "sent to a window whose size, position, or place in
  the Z order" is changing, which is the window being placed (ours), and describes "insert after" only as "the window to precede
  the positioned window in the Z order"; `SWP_NOACTIVATE` keeps any activation messages from being sent, and
  `SWP_NOOWNERZORDER` keeps owner windows from being moved (ours have no owner, and the game is never anyone's owner).
- **`R` can be another window of the game's own program** (a second window the game opens, such as a launcher or a message
  box). The rules review is told so explicitly: the question for `R` is the same as for the game, and the stand-in test below
  makes its cover a second window of the stand-in's own program to check exactly that case.
- **Not taking documentation's silence as proof**, the build checks it directly (plan step 6; review 1, finding 2): a stand-in
  "game", a program of LeafPeek's own in **another process** (as the game is), records every message its windows' procedures
  receive, and its cover is a second window of that same program, shown with `SW_SHOWNOACTIVATE` and moved with
  `SWP_NOACTIVATE`. The stand-in reads its commands on a thread of their own while its window thread keeps collecting messages,
  and collects everything waiting before answering for its log, so a message sent by the canvas cannot sit unread. It places
  itself away from the pointer (`GetCursorPos`), so the mouse sends it nothing, and marks as its own the messages caused by its
  own commands. While the canvas runs the covered check and all three placements beside it, a message to either stand-in window
  of these kinds fails the test: position and stacking changes, activation and focus, mouse capture, mouse buttons, keys, and
  painting. Any other message is not a failure but is quoted in the implement record for the rules review. The foreground window
  is the same before and after each check. A `capture` command makes the stand-in hold the mouse capture while the canvas takes
  its own with `SetCapture` on its controls window: the stand-in must still hold its capture and receive no
  `WM_CAPTURECHANGED`. The rules review (design section 2) reads the quoted documentation and this test's result.
- **If either is not confirmed** (the documentation says otherwise, or the stand-in receives a failing message), the build
  stops and brings the result to the orchestrator, who decides; it does not switch the design by itself. The fallback on offer
  is the design that names no other window: when the game is covered, the canvas hides both windows until it is no longer
  covered. Drawings then disappear while anything covers the game, which is worse to use but sends nothing anywhere. The plan
  says which was built.

### 4. Hiding, and following the game across monitors

`show(window, shapes)` first looks at the game's window with part 1's own pure functions (`windows.look` and `windows.reason`,
leafpeek/platform/win/windows.py:54, :98), using `window.owner` as the class (part 1 puts the class name there), so a stand-in
window of another class works in tests. The look runs inside `dpi.physical_pixels()`, like every other call `show()` makes, so
the rectangles it reads are in physical pixels even in a program that never called `prepare_process()`. If there is a reason (gone, minimized, cloaked, on no monitor), it calls `hide()`
and returns, as the Mac hides when the game is not on screen (mac/overlay.py:175-177). `Overlay.step` already hides when the
finder loses the window (leafpeek/overlay.py:171-172).

Otherwise both windows are placed on `window.screen`, the game's drawing area in physical pixels (part 1; negative positions on
a second monitor to the left are normal, survey point 6). The drawing bitmap has that size. The scale is
`window.screen.width / window.drawing.width` (1 for local capture; other values when `Overlay`'s `picture` gives another size,
leafpeek/overlay.py:175). Moving the game to another monitor moves the overlay with it at the next drawing. On a monitor at
150%, the game's picture is in physical pixels and so is everything the canvas draws, so shapes stay on what they mark; the
text is as many physical pixels tall as on a 100% monitor, as it is relative to the game's picture, not to Windows' text size.
Mixed scaling cannot be checked on the Windows PC (both monitors at 100%, survey point 7b): it is in the QA plan.

`hide()` hides both windows (`ShowWindow(SW_HIDE)`) and ends any drag.

### 5. Opening a file or folder, starting the player's programs, and describing the system

Opening moves behind an interface in `leafpeek/platform/`; starting the programs it opens uses part 2's `processes()` with an
option this part adds; describing the system uses part 2's functions. None of them needs the capture packages, so none is part
of `Platform`, which only `current()` makes and which needs them (leafpeek/platform/__init__.py:30-47): `leafpeek overlay` and
the tests use these without `winrt` or `AppKit`.

- **`Opener`** in base.py, with one method: `open(kind, where, start)` starts the player's own program for a place and returns
  `Started(process, checked)` for a program to wait for (`checked`: whether a non-zero exit code means it failed), or `None`
  when the system opened the place itself and there is nothing to wait for. It raises `OSError` when the system could not open
  the place. `start` is desktop.py's own function that starts a program with no shell and its output kept from the overlay's
  streams (leafpeek/desktop.py:46-48), so every program is still started one way and the tests keep replacing it. It starts
  the program through part 2's `processes().start` with `detached=True` (below), and `process` is the `Child` it returns.
- **"Could not be started" and "could not be opened" stay apart**, as today (desktop.py:116 and :108). desktop.py's `start`
  turns its own `OSError` into an exception of its own, `CouldNotStart` (with the program's name), which is not an `OSError`
  and passes through the opener untouched. So desktop.py reports `CouldNotStart` as "<program> could not be started: ..." and
  an `OSError` from the opener (from `os.startfile`) as "<place> could not be opened: ...", word for word as today.
  - `leafpeek/platform/mac/desktop.py`: `open -R`, `open`, `open -t`, `open`, each checked (today's desktop.py:81-83).
  - `leafpeek/platform/win/desktop.py`: "show" starts `explorer /select,"<path>"` as one command line, not checked (Explorer
    exits with 1 when it worked); "folder", "edit" and "web" use `os.startfile`, and for "edit" an `OSError` (no program set for
    `.yaml`) starts `notepad.exe <path>`, not checked (today's :84-97).
  - `leafpeek.platform.opener(system=None) -> Opener | None`: the Mac's on `"Darwin"`, Windows' on `"Windows"`, `None` elsewhere.
- **Starting the player's programs: `detached`, a start option added to part 2's `Processes`.** Part 2's start rule makes
  `subprocess.Popen` a site anywhere outside leafpeek/platform/, with desktop.py:48 as its one allowed site, marked "part 3"
  (part 2's spec, decision 2), so desktop.py must start its programs through `processes().start`. But part 2's start ties every
  program to LeafPeek: on Windows it goes into a job object that ends it when LeafPeek ends ("kill on close"), with no window of
  its own (`CREATE_NO_WINDOW`). That is wrong here. The editor "edit" opens (Notepad, or the editor `open -t` starts) is the
  player's: ending LeafPeek must not close it, with any unsaved changes. **Decision: `Processes.start` gains
  `detached: bool = False`.** A detached program is one LeafPeek starts for the player and never ends:
  - **Windows**: no job object is made, and the flags are `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB`, without
    `CREATE_NO_WINDOW` (the program shows its own windows). The new process group keeps Ctrl+C and Ctrl+Break in LeafPeek's
    console from reaching it, as a session of its own does on POSIX. `CREATE_BREAKAWAY_FROM_JOB` takes it out of any job
    LeafPeek itself is in: a plugin's job (part 2 makes them with `JOB_OBJECT_LIMIT_BREAKAWAY_OK`, so this always works there),
    or a job of the terminal or editor that started LeafPeek. If that outer job does not allow leaving, Windows refuses the start
    with "access denied" (error 5) and nothing has started; `start` then tries once more without that flag, and the program
    lives as long as the outer job lets it, which is the outer program's choice, not LeafPeek's. Any other error is raised as is.
  - **POSIX**: `start_new_session=True`, as part 2's ordinary start (and plugins.py today). Nothing more is needed: POSIX ends
    nothing with its parent, and LeafPeek never signals this session. (desktop.py starts `open` in LeafPeek's own session today;
    the new session only keeps a Ctrl+C typed in LeafPeek's terminal from reaching it, a change on the Mac that nobody sees.)
  - **The `Child` it returns**: `running()`, `wait(timeout)`, `returncode` and the pipes work as for any child; `end_all()` and
    `ask_to_stop()` raise `ValueError` ("LeafPeek does not end a program it started for the player"), so no caller can end it
    by mistake. `detached=True` with `stoppable=True` raises `ValueError`.
  - **A command as one string**: `start` takes `Sequence[str] | str`. A string is the command line as written, on Windows only
    (Explorer's `/select,"<path>"` must not be quoted again, desktop.py:96-99); on POSIX a string raises `ValueError`.
  - **Waiting for the program**: desktop.py's `_wait` used `Popen.communicate(timeout=WAIT)`, which a `Child` does not have.
    It becomes: a reader thread of its own (a daemon) reads the output until the pipe closes; `_wait` joins it for at most
    `WAIT` seconds, then calls `child.wait(...)` with what is left of `WAIT`. `None` (still running) leaves the program and says
    nothing, as today; a checked non-zero exit reports the first line read, as today. A program that keeps the pipe open while
    it runs (Notepad inherits it) keeps only the reader thread, which ends with it; nothing waits on it without a limit
    (part 2's goal 4).
  - desktop.py's `subprocess.Popen` goes, and with it the start rule's one allowed site (desktop.py:48): after this part the
    start rule allows nothing. This is built once part 2's `Processes` has landed (plan step 8), in part 2's files
    (leafpeek/platform/base.py, posix.py and win/processes.py).
- **Describing the system: part 2's `system_details()`, and nothing of this part's own** (review 1, finding 7). Part 2 adds
  `system_name()` and `system_details()` to leafpeek/platform/__init__.py (its spec, decision 1). `system_details()` is the
  system's name, version and processor as a person reads them: "macOS 26.1 (arm64)" on a Mac, and `platform.platform(terse=True)`
  with the processor in brackets elsewhere ("Windows-11 (AMD64)"). These are exactly the words that follow "on" in today's line,
  processor included, so **leafpeek/host/logs.py**'s `started_line` becomes
  `f"{what} {leafpeek.__version__} started, with Python {x.y.z} on {system_details()}"`, where `x.y.z` is
  `".".join(map(str, sys.version_info[:3]))`. `system_name()` ("mac", "windows") adds nothing a person needs there, so the line
  does not use it. **The line reads as today on both systems** (for a Python pre-release it drops the "rc1" that
  `platform.python_version()` adds). Python's version comes from `sys.version_info`, which is the same on every system and so
  not a site, because the boundary test counts every use of the standard `platform` module outside the platform layer. Both
  lines of `started_line` go: line 64 (`sys.platform`, `platform.mac_ver`, `platform.platform`) and line 65
  (`platform.python_version`, `platform.machine`), with `import platform`; the platform layer is imported inside the function,
  so importing logs.py does not import the platform package (and NumPy, decision 10). The two tests that read the line check
  only that it starts "LeafPeek ", contains " started, with Python " and the version, and, on a Mac, "macOS"
  (tests/test_run.py:101, tests/test_logs.py:252), all of which still hold. This change waits for part 2 to land (plan step 8).
- **leafpeek/desktop.py** keeps `Target`, the existence checks, making a folder, the waiting thread and the reporting. Its
  `system` argument becomes the system's name as `platform.system()` gives it (`"Darwin"`, `"Windows"`), passed to
  `platform.opener`; `None` there gives today's message `UNSUPPORTED`.
- **tests/test_os_boundary.py**: five ALLOWED entries go, whose counts ("how many lines use it") add up to six:
  - desktop.py's three, with the opener (plan step 2): `("desktop.py", "os.startfile"): 1` and `("desktop.py", "probe of os"): 1`
    (both line 51, `getattr(os, "startfile", None)`), and `("desktop.py", "sys.platform"): 1` (line 58);
  - host/logs.py's two, once part 2 has landed (plan step 8): `("host/logs.py", "platform module"): 2` (lines 64 and 65; both
    must go, or the entry stays at 1) and `("host/logs.py", "sys.platform"): 1` (line 64).

  The start rule's allowed site desktop.py:48 goes too (plan step 8). The test that an allowed site that went away fails the
  run (test_os_boundary.py:172) proves they are gone. Part 2 edits the same dictionary for its own entries; each part removes
  only its own lines. After both parts, `ALLOWED` and the start rule's allowed sites are empty.

### 6. Tk windows and per-monitor scaling

`prepare_process()` makes every `leafpeek` command per-monitor-v2 aware (part 1), and Tk does not rescale its windows when moved
to a monitor of other scaling (part 1's review round 1). **Decision: nothing changes in this part.** Reasons:

- **No Tk window is on the run path.** The Windows overlay is decision 1's layered windows, and the settings window is a
  `Dialog` drawn by the canvas (leafpeek/host/settings_window.py builds shapes, not Tk widgets). The only Tk window in
  `leafpeek/` is the label window of `leafpeek label` (leafpeek/tools/label.py:69-73), a developer's tool.
- **Physical pixels suit the label window.** It shows the game's pictures to be labelled pixel by pixel. Leaving the process
  unaware would make Windows enlarge it on a 150% monitor by stretching its bitmap, which blurs exactly what is being labelled.
  At 150% the window is smaller but sharp.
- The one cost is that on a monitor at 150% the label window's text is small. Design 5.3a records it; the QA plan notes how
  it looks, for information. Making Tk follow each monitor's scaling would be its own item if the owner finds the window too
  small to use.

### 7. `leafpeek run` end to end on Windows, and the first `win-` task

**What "end to end" means**, all with the game open in borderless full screen at 2560 × 1440 unless it says otherwise:

1. `.venv\Scripts\leafpeek run` starts, prints "Running with ...", finds the game, and draws the host's toolbar and the plugins'
   panels on it (Development mode with `LEAFPEEK_DEVELOPMENT=1` adds the Development panel).
2. The game stays the foreground window throughout, keeps drawing, and LeafPeek's own pictures of it contain no overlay.
3. Without the game, `run` starts, draws nothing, and waits.
4. Ctrl+C, or another program's stop request (decision 9: `CTRL_BREAK_EVENT` on Windows), stops it within 5 seconds (Shut
   down in the settings window is a click, so it is checked in QA), every plugin process ended (none left in the process
   list). This needs part 2's child processes and graceful stop.
5. Clicks: Settings opens the settings window, its buttons work (Configure opens the file in a text editor, Open logs shows the
   log in Explorer, View screenshots opens the folder), the handle drags the toolbar, Hide hides every drawing; after each, keys
   still reach the game.
6. A Development task can be collected on Windows (below).

Points 1 to 4 are checked by the Windows session in the build, point 4 once part 2 has landed, and points 1 and 2 only if the
game is already open. Points 5 and 6 need real clicks near the game, which only the owner gives: they are in the QA plan and
in the `win-` task. Nothing in the build sends input to anything: buttons and drags are tested by calling the window procedure
with made-up messages on windows LeafPeek makes itself (plan steps 5 and 6), never with injected input.

**Live steps and the game (review 1, finding 1).** The steps that test with the stand-in (plan step 1's script, every test in
tests/platform_contract/test_win_overlay.py, and step 7's stand-in test) first look for a window of the game's class
(`MapleStoryClass`, part 1's `windows.GAME_CLASS`) with part 1's own question functions, and skip, or for the script stop,
when one exists: tests that make windows topmost, cover and uncover, and cloak have no business running beside the real game.
Only plan steps 7 and 8's look at the game, which the owner allowed the Windows session to make when the game is open, run
over it; they click and type nothing, and stop and report at any sign of the game reacting (a change of foreground window, the
game's picture freezing, a message from the game).

**Which steps wait for part 2.** Only the end-to-end run of `leafpeek run` with its plugins (points 3 and 4, and 1 and 2 when
the game is open) and the `win-` task: plugins are child processes, and stopping them on Windows is part 2's. Everything else
(the drawing module, the canvas, stacking, the interfaces of decision 5, the documents) is built and tested without it, and
`leafpeek overlay`, which runs the same `Overlay` and `Screen` with no plugins (leafpeek/tools/overlay.py:34-35), gives an
end-to-end drawing check before part 2 lands. So the item is not blocked as a whole; the plan marks the waiting steps.

**The first `win-` task: `win-overlay-keeps-keyboard`** (`kind: recording`, `platform: windows`, `amount: 1`, `seconds: 120`),
added by the plan's step that makes `run` work end to end, not before: until then it could not be collected, and the Mac's panel
does not list it ("Not shown: 1 task for Windows"). Its instructions: press Start Recording; walk left for about 2 seconds with
the arrow key; click Settings; drag the settings window by its title bar a little; close it with its ✕; walk right for about 2 seconds; drag the toolbar's handle a little; walk left again; press
Stop Recording. **What it shows is narrowed (review 1, finding 11)**: the agent checks that the recording exists, which shows
the panel's buttons work on Windows, and that the character moved several times during a recording driven only by panel
buttons, which shows the keys reached the game while the overlay's buttons were in use. It cannot show that the character moved
after each particular click: nothing records when a button was pressed, and this part adds no such log line. The owner's own
check that the arrow keys work after each click is in the QA plan. It is the request's "the Development plugin's tasks can be
collected on Windows", shown on Windows. Part 4's font-set tasks follow it.

### 8. Documents

- **docs/recordings.md**, "Watching for results": on Windows, Git Bash's `tail -n 0 -F` as written, with the path
  `~/LeafPeekData/tasks/events.jsonl`; or PowerShell's `Get-Content -Wait -Tail 0 "$env:USERPROFILE\LeafPeekData\tasks\events.jsonl"`
  (it waits for new lines, like `tail -F`, but needs the file to exist, so the first line of a task that has never had a result
  is seen with Git Bash's form only). "Collection tasks": on Windows the owner starts
  `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run`.
- **README.md**: the intro's "Capture works on Mac only so far" (README.md:8-9) becomes "on Mac and Windows"; "Setup on Windows"
  says `leafpeek run` works there; the sentence "A program that is not a plugin can draw there too (Mac only)" (README.md:142)
  loses "(Mac only)".
- **docs/design.md**: 5 (the `Opener` interface beside the others, and `detached` beside part 2's start: a program started for
  the player, never ended by LeafPeek, outside any job on Windows); 5.3a (an "Overlay" bullet replacing "Not yet: the overlay",
  with decisions 1 to 4 in brief, the drag floor, the Tk note of decision 6, and the exclusive-full-screen and wheel gaps); 12.5
  (`leafpeek run` stops gracefully on Ctrl+C and on another program's stop request: `SIGTERM` on a Mac, `CTRL_BREAK_EVENT` on
  Windows; decision 9); 12.8 ("Only Mac has one so far" becomes Mac and Windows; on Windows one controls window holds every
  button and the settings window and takes clicks only where it draws; the settings window paragraph's "Finder or Explorer" is
  already there); section 2's "How the rules are checked" (the overlay's calls that change a window live in `_own_windows.py`,
  are made only through `_act`, which refuses any window the canvas did not make, the game in any argument, and any "insert
  after" but its own list; the stand-in test of plan step 6); 15 (package layout: `platform/win/`).
- **leafpeek/platform/base.py**: `Canvas`'s docstring gains the Windows wheel note (decision 2).

### 9. `leafpeek run` stops gracefully when another program asks (review 1, finding 4)

Today `leafpeek run` stops on Ctrl+C (a `KeyboardInterrupt` that `Overlay.run` catches, leafpeek/overlay.py:161-162, then
`host.stop()` in run.py's `finally`) and on Shut down. Nothing else can stop it cleanly: on a Mac `SIGTERM` ends it at once,
and on Windows another program has no Ctrl+C to send, which the build needs (plan step 8 stops `run` from a script) and so
would any program that starts LeafPeek.

**Decision: `play()` in leafpeek/tools/run.py asks part 2's `stop_requests().handle(...)` to set a flag, and the overlay's
`until` also checks it**: as built, the flag is a plain list (`StopRequests.handle` allows a handler no lock, and `Event.set`
takes one), so `until=lambda: bool(asked) or watcher.step() or screen.shut_down`. After the loop ends, `host.stop()` runs as
today, and `stop_requests().ignore()` follows it. The first request also puts back the system's default handling (review 1,
fix 10), so a second request ends a `leafpeek run` that hangs while stopping, as Ctrl+C did before this change. On Windows the requests are Ctrl+C and Ctrl+Break, the latter also sent by another program as
`CTRL_BREAK_EVENT` to a `leafpeek run` started with `CREATE_NEW_PROCESS_GROUP`; on a Mac Ctrl+C and `SIGTERM`. The flag is
checked at every step of the overlay's loop, at most 0.1 s apart. The exit code is 0, as for Shut down.

**On the Mac, `SIGTERM` becomes a graceful stop of `leafpeek run`**, with the plugins told goodbye and their data saved, where
today it ends the program at once. This is accepted on purpose (it is what `SIGTERM` is for), and docs/design.md 12.5 says so.

This needs part 2's `stop_requests()`, so it is built in plan step 8.

### 10. OpenBLAS threads in the core (review 1, finding 6)

NumPy's OpenBLAS reserves about 31 MB per logical processor on Windows (part 2's spec, decision 10: 492 of 595 MB in
`leafpeek record` on a 16-thread PC), and must be told before NumPy is first imported. Part 2 sets `OPENBLAS_NUM_THREADS=1` for
plugin processes and hands the core's own process to this part.

**Decision: `leafpeek.cli.main` sets `OPENBLAS_NUM_THREADS=1`, unless the environment already sets it, as its very first act
when the command is `run` or `record`**, before `from leafpeek import platform` (whose base.py imports NumPy) and before the
subcommand modules are imported (cli.py:21-22 imports them all to build the parser). The command is the first argument that does
not start with `-`. It is a plain environment variable, the same on every system, so it is not system-specific code; where NumPy
does not use OpenBLAS, as on a Mac (part 2's spec, decision 10), it is ignored. Plugins started by the core
inherit it, which matches part 2's choice for them. Other commands are left alone: they are short and the memory does not
matter there.

Plan step 8 measures the core's committed memory in `leafpeek run` on Windows with and without it; if it saves nothing there,
the line is not added and the implement record says why.

## Acceptance criteria

1. On the Mac: `.venv/bin/pytest` passes, with the new pure tests running and the Windows-only tests skipped;
   `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `python -c "import leafpeek.platform.win.overlay,
   leafpeek.platform.win.drawing, leafpeek.platform.win.desktop, leafpeek.platform.win._own_windows"` succeeds.
2. Pure tests, on any computer, show: a box is a 1-pixel outline in its colour; a line covers its ends; a text has its backing
   at 0.65 black, or its `background` solid, under its letters, at its top-left or, with `right`, top-right; a button with a
   detail has the text left and detail right; of two overlapping buttons the first lies on top, as on the Mac; a dialog is
   painted above a button that overlaps it, its contents where they are in the game's picture and cut to its rectangle; every output pixel is premultiplied (no colour channel above its alpha); a fake coverage of 255 gives the text's colour
   at full alpha and 0 gives the backing; nothing outside the shapes has alpha above 0; with the drag floor, every pixel has at
   least the floor's alpha and the shapes are unchanged.
3. Pure tests show the hit test: a point on a dialog's button gives that button even over another button; a point on the
   dialog's background gives the dialog (taken, nothing called); a point on a button outside a dialog gives it; any other point
   gives nothing. And the drag: press, two moves and a release call `press()` once, then `dragged` with movements in the game's
   pixels (screen pixels ÷ scale) and `done` only on the release; a lost capture, `hide()`, `close()` and a move without
   `MK_LBUTTON` end a drag with `done`; the drag floor is on from the press until the drag ends.
4. Pure tests of the covered check with made-up records: a visible, opaque window above the game overlapping it by 8 pixels
   each way covers it; 7 pixels, a click-through window, a cloaked one, a minimized one, an invisible one or one of ours do not;
   the walk stops at 1,000 steps, at a window met twice and at a window that has gone (`IsWindow`), and none of these counts as
   reaching the top; the reference `R` is the first window above the game that is not ours, and is never the game; when `R` is
   topmost and the game is not, the placement is `NotTopmost(R)`: beneath `R`, then `HWND_NOTOPMOST`; over a topmost game it is
   `Beneath(R)`, topmost too.
5. A test with a fake user32 shows every call that changes a window receives only the canvas's own handles; `_act` raises for
   any other handle, for the game's handle in any argument, and for an "insert after" that is not ours, `HWND_TOPMOST`,
   `HWND_NOTOPMOST` or this drawing's reference; the game's handle appears only in question calls (`GetWindow`,
   `GetWindowLongPtrW`, `IsIconic`, `IsWindowVisible`, `DwmGetWindowAttribute`, `GetClientRect`, `ClientToScreen`,
   `MonitorFromRect`, `GetClassNameW`, `InternalGetWindowText`, `IsWindow`). A syntax-tree test shows the functions that change a
   window are named in overlay.py only inside `_act`, and are declared only in `_own_windows.py`. The window procedure, called
   directly, turns an exception into a logged, handled message, and a `KeyboardInterrupt` into one raised by `wait()` after
   `DispatchMessageW` returns.
6. On the Windows PC, with no game open (the tests skip if a window of the game's class exists) and no owner, `LEAFPEEK_LIVE=1`
   and `tests/platform_contract/test_win_overlay.py` pass: with a stand-in game window of LeafPeek's own in another process, the
   canvas's windows lie over its inside and are topmost when it is not covered; with a cover that is a second window of the
   stand-in's program, they lie directly above the stand-in and below the cover; they hide when it is minimized, cloaked or
   destroyed, and follow it to the second monitor; the foreground window is the same before and after each check; neither
   stand-in window receives a message of a failing kind (decision 3) during any of it, and any other message is quoted; with the
   stand-in holding the mouse capture, the canvas's `SetCapture` leaves it holding it with no `WM_CAPTURECHANGED`; a capture of
   the stand-in with part 1's frame source contains no overlay pixel; made-up mouse messages to the window procedure press and
   drag a button; `wait(0.5)` returns within 0.6 s; `close()` leaves no window of ours.
7. `desktop.open` gives the same commands as today on `"Darwin"` and `"Windows"` (tests/test_desktop.py's cases, with the system
   named the new way), on any other system says `UNSUPPORTED`, says "<program> could not be started" when the program cannot be
   started and "<place> could not be opened" when `os.startfile` fails, and says nothing when the opener returns `None`. After
   part 2 has landed, `logs.started_line()` is "<what> <version> started, with Python <x.y.z> on <system_details()>" on both
   systems, with `x.y.z` from `sys.version_info`, the same text as today's line, and logs.py uses the standard `platform` module
   nowhere.
8. tests/test_os_boundary.py passes with no entry for desktop.py or host/logs.py in ALLOWED (logs.py's once part 2 has landed),
   and, once plan step 8 has run, with no allowed site left in its start rule (desktop.py:48 gone).
9. After part 2 has landed, on the Windows PC: `leafpeek run` without the game starts and, stopped by another program's
   `CTRL_BREAK_EVENT` (decision 9), ends within 5 seconds with exit code 0 and no LeafPeek or plugin process left; and if the
   game is open, end-to-end points 1 and 2 of decision 7 hold for 60 seconds, with the game's picture rate measured with and
   without the overlay (recorded, not passed or failed).
10. The owner's checks in the QA plan pass at QA (clicks, drags, keyboard kept, covered, 150%, anti-cheat watch), and the
    `win-overlay-keeps-keyboard` task is collected and shows the character moving several times during a recording driven only
    by panel buttons (decision 7).
11. docs/recordings.md, the README and docs/design.md say what decision 8 lists; the capability and taxonomy records match
    "Capability changes"; `tcw validate` passes.
12. After part 2 has landed, on any computer: a test of `play()` with a fake `stop_requests()` and fakes for the capture and
    the canvas shows that `play()` installs a handler, that calling it ends the overlay's loop at its next step, that
    `host.stop()` then runs and `ignore()` follows, and that the exit code is 0 (decision 9). Part 2's own tests show that
    `SIGTERM` and `CTRL_BREAK_EVENT` reach such a handler.
13. A test runs `leafpeek.cli.main` in a fresh Python process for `run`, `record` and another command, with and without
    `OPENBLAS_NUM_THREADS` already set, and shows it is set to 1 before NumPy is imported only for `run` and `record`, and a value
    already set is kept; on Windows the core's committed memory with and without it is recorded (decision 10).
14. On Windows, without `LEAFPEEK_LIVE`, a test of the real GDI text path (`tests/test_win_text.py`, skipped elsewhere) shows
    `measure` and `coverage` give a non-empty coverage that grows with the size, for Consolas and Segoe UI, and leave no font or
    drawing context behind after `close()`. It makes no window.
15. After part 2 has landed, the `detached` start (decision 5) is shown by tests:
    - on every system (tests/test_processes.py, with part 2's `alive`): a test program started with `processes().start` starts
      two programs, one with plain `subprocess.Popen` (which stays in its group or job) and one with
      `processes().start(..., detached=True)`, and prints their numbers; after `end_all()` on the test program, the first has
      ended and the detached one still runs, and it then ends by itself when the test makes a file it waits for (at most 20
      seconds). On Windows this shows the detached program left the job that kill on close would otherwise end;
    - on every system: a detached `Child`'s `end_all()` and `ask_to_stop()` raise `ValueError`, `wait` gives its exit code, and
      `detached=True` with `stoppable=True` raises `ValueError`; on POSIX a command given as one string raises `ValueError`;
    - on any computer, with a fake `Popen` and fake job functions for the Windows implementation: a detached start gives exactly
      `CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB` (no `CREATE_NO_WINDOW`) and makes no job; a start refused with
      error 5 is tried once more without `CREATE_BREAKAWAY_FROM_JOB`; any other error is raised as is;
    - tests/test_desktop.py: `start` asks `processes().start` with `detached=True`, standard input empty and output joined into
      one pipe; with a fake `Child`, a checked program ending non-zero reports the first line of its output, and one still
      running after `WAIT` (made short in the test) is left with nothing said.

## Risks

- **Anti-cheat** (survey point 7a): a topmost layered window over a full-screen game might be noticed. Discord's and Steam's
  overlays do the same. The build runs over the game only if it is already open, and the QA plan asks the owner to watch for any
  warning; if one appears, the overlay stops being used on Windows until a decision.
- **The game's picture rate.** A topmost layered window over a borderless full-screen game can make Windows compose the screen
  instead of letting the game present directly, which may lower its frame rate. The survey counted 97 pictures in 2 seconds with
  the overlay (point 1), against about one every 16 ms without it in part 1's step 1. Criterion 9 measures both on the same run;
  the QA plan asks whether play feels different.
- **Layered-window hit testing** (decision 2) is documented but not yet seen on this PC; plan step 1 checks it first, and the
  fallback is named.
- **The documentation and the stand-in test may not settle decision 3**; the fallback that names no window is named.
- **Mixed scaling** (survey point 7b) cannot be checked on the Windows PC: QA at 150%.
- **Exclusive full screen** (survey point 7c) may hide topmost windows; the owner uses borderless. Recorded as a gap.
- **Part 2's interfaces may change shape** while both parts are built. This part uses three of them (`processes()`,
  `stop_requests()` and `system_details()`) and adds `detached` to `Processes`, all only in plan step 8, which starts after part
  2 has landed, so it is written against their final names.
- **Both parts edit tests/test_os_boundary.py's ALLOWED and leafpeek/platform/__init__.py.** Whichever lands second merges the
  other's lines; each removes only its own entries. Part 3 also edits part 2's `Processes` (base.py, posix.py,
  win/processes.py) and its start rule, only after part 2 has landed, so there is nothing to merge there.
