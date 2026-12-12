# Spec: Overlay and leafpeek run on Windows

The facts about the Windows PC come from the Windows session's survey for this part (comment of 2026-12-12T18:15 on this item,
referred to as "the survey", with its point number), and the owner's rule that system-specific code goes behind interfaces in
`leafpeek/platform` (comment of 2026-12-12T17:00, "the owner's rule").

## Capability changes

- **Changed** `leafpeek.capabilities/apps/overlay`: gaps become "With a host on another computer, the developer brings the
  connection. On Windows, wheel turns over the settings window reach the game when Windows' 'Scroll inactive windows when I
  hover over them' setting is off, and the overlay is not shown over a game in exclusive full screen." ("Mac only" goes.) Status
  stays Partial.
- **Changed** `leafpeek.capabilities/tools/overlay`: "Mac only." leaves its gaps; status stays Partial for the gap that remains.
- **Changed** `leafpeek.capabilities/tools/settings-window`: the body's "shows the log in Finder" becomes "shows the log in
  Finder or Explorer", and the gap "Mac only (no overlay on Windows yet; the Windows commands for opening files are tested with
  stand-ins)." goes. Status stays Partial ("No settings are edited inside the window" remains).
- **Changed** `leafpeek.capabilities/tools/development-tasks`: the gap "Mac only (like leafpeek run)." goes. Status stays Supported.
- **Taxonomy, new** `leafpeek.taxonomy/overlay` (Vocabulary): "The see-through windows LeafPeek draws over the game's window:
  shapes, buttons and the settings window. They let clicks through except on buttons and the settings window, never take the
  keyboard, and are not in LeafPeek's own pictures." The word is used throughout the design and the capabilities but was never
  registered; this part makes its second implementation.
- **Taxonomy, changed** `leafpeek.taxonomy/platform-layer`: the description becomes "The code that differs between operating
  systems (finding the window, taking pictures, permissions, the overlay's windows, opening the player's own programs,
  describing the system, hotkeys), behind interfaces."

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
   (:58, :81-93) and uses `os.startfile` (:51), sites on the owner's rule's allow-list (tests/test_os_boundary.py:147-149).
3. **Describing the system is outside the platform layer.** `logs.started_line` (leafpeek/host/logs.py:62-65) uses
   `sys.platform` and the standard `platform` module, also on the allow-list (test_os_boundary.py:151-152).
4. **Stopping plugins on Windows.** The host starts each plugin in its own POSIX session and ends it with `os.killpg`
   (leafpeek/host/plugins.py:245, :407; the request's "POSIX-only calls"). That is part 2's
   (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows: child processes and graceful
   stop). This part uses part 2's interfaces and does not build them.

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
4. Opening a file or folder and describing the system are interfaces in `leafpeek/platform/`; tests/test_os_boundary.py's
   allow-list loses every desktop.py and host/logs.py entry.
5. Once part 2's child processes and graceful stop have landed, `leafpeek run` on Windows starts, runs its plugins, draws, and
   stops cleanly, and the Development plugin's tasks can be collected on Windows.
6. docs/recordings.md says how to watch `tasks/events.jsonl` on Windows.
7. Nothing changes on the Mac: `.venv/bin/pytest` passes as before, and the Mac canvas is untouched.

## Non-goals

- Child processes and graceful stop on Windows (part 2), and everything else in tests/test_os_boundary.py's allow-list
  (host/plugins.py, host/process.py, tools/browser_app.py, tools/browser_share.py, frames/recording.py).
- Hotkeys, the font set (part 4), the capture agent (part 5).
- Rescaling Tk windows between monitors (decision 6 says why).
- Exclusive full screen: the owner plays in borderless full screen (survey point 7c). If the game offers exclusive full
  screen, the overlay may not show over it; that is a recorded gap, not fixed here.
- Any change to the Mac canvas or to `Canvas`'s contract.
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
procedure, the message pump), declarations added to `leafpeek/platform/win/_system.py` (below). `win.platform()` returns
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
- **Dialog**: background `#202830` at 0.92 with a `#a0b0c0` border, then its boxes, lines and texts placed relative to its
  corner, then its buttons (mac/overlay.py:130-140 and the contract's order, base.py:143-145).

**Text from GDI, alpha from coverage (survey point 2).** GDI draws text but writes no alpha, so text is drawn white on black
with greyscale smoothing (`ANTIALIASED_QUALITY`; not ClearType, whose coloured fringes look wrong on a see-through window) into
a small DIB section, and the **coverage** of each pixel (how much of it the letter covers, 0-255) is the largest of its blue,
green and red. The pure module then blends the text's colour over its backing with that coverage as alpha. So `drawing.py`
takes text as two functions it is given: `measure(text, font, size) -> (width, height)` and `coverage(text, font, size) ->
uint8 array`. On Windows they are GDI's (`CreateFontW`, `GetTextExtentPoint32W`, `TextOutW`, about 0.01-0.02 ms a text, survey
point 2); in tests they are fakes (a solid block per letter), so every blend is checked on any computer. Text uses Consolas
(fixed width, as the Mac's monospaced font for `Text`), buttons Segoe UI (as the Mac's system font); fonts are made once per
size and kept until `close()`. Pillow is not added (it is not a dependency).

**Drawing only when something changed.** `show()` redraws and calls `UpdateLayeredWindow` only when the shapes, the window's
size or the scale changed since the last drawing; otherwise it only places the windows (decision 3). Shapes are frozen
dataclasses, so comparing them is exact.

**The declaration group.** `_system.py` gains the functions the canvas calls, in groups of their own (`own_windows()` in
user32: register a class, make, place, show, update and destroy windows, capture the mouse, the message pump; `gdi32()`:
fonts, DIB sections, text; and in user32's existing group only the questions decision 3 adds: `GetWindow`,
`GetWindowLongPtrW`). The split keeps every function that changes a window in one group a reviewer can read at once. Each is
declared on first use, as today (`_system.py`:1-6), so importing touches nothing on a Mac. Part 1's test that every declared
function has its argument and result types extends to the new groups.

**The game's window only as a question.** Every call that changes a window (`SetWindowPos`, `ShowWindow`,
`UpdateLayeredWindow`, `DestroyWindow`, `SetCapture`) goes through one method of `WinCanvas` that refuses (raises) a handle
the canvas did not make itself. The only other window ever passed to such a call is decision 3's reference, as the
"insert after" argument of `SetWindowPos`, which by construction is never the game. A test with a fake user32 shows the refusal.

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
the time left (0.1 s at the overlay's rate), since Python handles it whenever control returns from Windows.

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
  dialog's buttons, and the hit test searches the same list from the top: the dialog's buttons, then the dialog's rectangle
  (which takes the click and does nothing), then the other buttons. Both are pure functions over the shapes, tested anywhere.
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
  mac/overlay.py:65-68), remember the pointer's screen position and the button, and capture the mouse with `SetCapture` on the
  controls window. The dialog's background: nothing.
- `WM_MOUSEMOVE` while a button is held: `dragged(dx, dy, False)`, where dx and dy are the pointer's movement since the press
  in pixels of the game's picture (screen pixels ÷ scale). The position is the screen position at the time of the message
  (`GetMessagePos`), not one relative to the window, because a dragged handle moves the window's contents under the pointer (as
  the Mac, mac/overlay.py:78-81).
- `WM_LBUTTONUP`: `dragged(dx, dy, True)`, then release the mouse (`ReleaseCapture`).
- `WM_CAPTURECHANGED` while a button is held (the capture was lost, for example to Alt+Tab): the drag ends as if let go, at the
  last position. `hide()` and `close()` during a drag end it the same way.
- Right and middle buttons, double clicks and `WM_MOUSEWHEEL` arriving at the controls window: taken and dropped, as the Mac's
  dialog drops them (mac/overlay.py:118-128).
- Anything else goes to `DefWindowProcW`. An exception in Python inside the procedure is logged and the message answered as
  handled; it never reaches Windows (a ctypes callback cannot raise).

A `Button`'s own `press` and `dragged` already catch a plugin's mistakes (leafpeek/overlay.py:97-108), so the procedure only
guards LeafPeek's own code.

**Wheel turns: a gap.** Windows sends `WM_MOUSEWHEEL` to the window with the keyboard focus, which is the game's; the window
under the pointer gets it only when Windows' "Scroll inactive windows when I hover over them" setting is on (the default on
Windows 10 and 11). So with that setting off, a wheel turn over the settings window reaches the game, as it would over any
window that is not active. Taking the focus to stop it would break the rule that the overlay never takes the keyboard, so it is
a recorded gap (capability apps/overlay), and the QA plan checks it with the setting on.

### 3. Stacking: topmost, or just above the game when another window covers it

The contract (design 12.8): the overlay "stays above [the game] when it is clicked, lies below any other program's window that
covers it". The Mac does this with a covered check and two placements (mac/overlay.py:186-194).

**Decision.**

- **Not covered**: both windows topmost (`SetWindowPos(own, HWND_TOPMOST, ..., SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE)`),
  controls directly above drawing. A click on the game cannot put it above a topmost window, so nothing flickers.
- **Covered**: both windows not topmost, placed directly above the game and below whatever covers it. With `R` the first window
  above the game that is not ours (walking upwards from the game with `GetWindow(..., GW_HWNDPREV)`, skipping our own),
  `SetWindowPos(controls, R, ...)` (which places our window directly beneath `R`) and `SetWindowPos(drawing, controls, ...)`, each
  with `SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE | SWP_NOOWNERZORDER`. Nothing moves when our windows already lie directly above
  the game in that order.
- **The covered check** (the survey's point 3, made pure): walking `GW_HWNDPREV` upwards from the game, the game is covered when
  any window that is not ours is visible (`IsWindowVisible`), not minimized, not cloaked, does not let clicks through (no
  `WS_EX_TRANSPARENT` in `GetWindowLongPtrW(GWL_EXSTYLE)`: other click-through overlays, such as Discord's and Steam's, cover
  nothing), and overlaps the game's drawing area by at least 8 pixels each way (the Mac's 8 points, mac/windows.py:131). Its
  rectangle is `DWMWA_EXTENDED_FRAME_BOUNDS`, the visible window, as part 1 uses for the game. The walk takes at most 1,000 steps
  and treats a handle that has gone during the walk as the end of the list: `GetWindow`'s documentation warns that a loop can run
  forever or meet a destroyed window. Each window is read through records (handle, visible, minimized, cloaked, click-through,
  rectangle), and the decision is a pure function over them, tested with made-up records anywhere.

When the game is covered and the player clicks it, the game rises above our windows (now not topmost) until the next drawing, at
most 0.1 s later, when the check finds it no longer covered and makes them topmost again. The Mac avoids that flicker only when
not covered too; the QA plan looks for it.

**Rules (design section 2).** Two questions must be answered: do `GetWindow(game, GW_HWNDPREV)` and `SetWindowPos` with
another window as "insert after" send that window a message or change it?

- **`GetWindow`** reads the window manager's own list of windows, like `IsIconic` or `GetClientRect` that part 1 already calls on
  the game: it is "asking the operating system which windows exist and where they are", the first of the two allowed ways.
  Microsoft's documentation records the messages a function sends where it sends any (for example, `GetWindowTextW`'s page says
  when it sends `WM_GETTEXT`), and `GetWindow`'s page names none.
- **`SetWindowPos`** is never given the game at all. Its "insert after" is `R`, the window just above the game, or one of ours.
  The documentation says `WM_WINDOWPOSCHANGING` and `WM_WINDOWPOSCHANGED` are "sent to a window whose size, position, or place in
  the Z order" is changing, which is the window being placed (ours), and describes "insert after" only as "the window to precede
  the positioned window in the Z order"; `SWP_NOACTIVATE` keeps any activation messages from being sent, and
  `SWP_NOOWNERZORDER` keeps owner windows from being moved (ours have no owner, and the game is never anyone's owner).
- **Not taking documentation's silence as proof**, the build checks it directly (plan step 6): a stand-in "game", a window
  of LeafPeek's own in **another process** (as the game is), records every message its window procedure receives; while the
  canvas runs the covered check and both placements beside it, the stand-in receives no message, and stays the foreground
  window. The rules review (design section 2) reads the quoted documentation and this test's result.
- **If either is not confirmed** (the documentation says otherwise, or the stand-in receives a message), the design that
  names no other window is used instead: when the game is covered, the canvas hides both windows until it is no longer covered.
  Drawings then disappear while anything covers the game, which is worse to use but sends nothing anywhere. The plan says which
  was built.

### 4. Hiding, and following the game across monitors

`show(window, shapes)` first looks at the game's window with part 1's own pure functions (`windows.look` and `windows.reason`,
leafpeek/platform/win/windows.py:54, :98), using `window.owner` as the class (part 1 puts the class name there), so a stand-in
window of another class works in tests. If there is a reason (gone, minimized, cloaked, on no monitor), it calls `hide()`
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

### 5. Opening a file or folder, and describing the system

Both move behind interfaces in `leafpeek/platform/`. Neither needs the capture packages, so neither is part of `Platform`, which
only `current()` makes and which needs them (leafpeek/platform/__init__.py:30-47): `leafpeek overlay` and the tests use these
without `winrt` or `AppKit`.

- **`Opener`** in base.py, with one method: `open(kind, where, start)` starts the player's own program for a place and returns
  what to wait for, `Started(process, checked)` (`checked`: whether a non-zero exit code means it failed), or `None` when the
  system opened it itself; it raises `OSError` when nothing could be opened. `start` is desktop.py's own function that starts a
  program with no shell and its output kept from the overlay's streams (leafpeek/desktop.py:46-48), so every program is still
  started one way and the tests keep replacing it.
  - `leafpeek/platform/mac/desktop.py`: `open -R`, `open`, `open -t`, `open`, each checked (today's desktop.py:81-83).
  - `leafpeek/platform/win/desktop.py`: "show" starts `explorer /select,"<path>"` as one command line, not checked (Explorer
    exits with 1 when it worked); "folder", "edit" and "web" use `os.startfile`, and for "edit" an `OSError` (no program set for
    `.yaml`) starts `notepad.exe <path>`, not checked (today's :84-97).
  - `leafpeek.platform.opener(system=None) -> Opener | None`: the Mac's on `"Darwin"`, Windows' on `"Windows"`, `None` elsewhere.
- **`leafpeek.platform.describe(system=None) -> str`**: "Python 3.14.0 on macOS 26.1 (arm64)", the words that follow "started,
  with" in today's line (logs.py:64-65), with the same contents on both systems (`platform.mac_ver()` on the Mac,
  `platform.platform(terse=True)` elsewhere). It sits beside `here()` in leafpeek/platform/__init__.py, which already uses the
  standard `platform` module.
- **leafpeek/desktop.py** keeps `Target`, the existence checks, making a folder, the waiting thread and the reporting. Its
  `system` argument becomes the system's name as `platform.system()` gives it (`"Darwin"`, `"Windows"`), passed to
  `platform.opener`; `None` there gives today's message `UNSUPPORTED`. **leafpeek/host/logs.py**'s `started_line` calls
  `platform.describe()`. The logged line is unchanged on the Mac.
- tests/test_os_boundary.py: the five ALLOWED entries for desktop.py and host/logs.py are removed. Its test that an allowed site
  that went away fails the run (test_os_boundary.py:172) proves they are gone. Part 2 edits the same dictionary for its own
  entries; each part removes only its own lines.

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
4. Ctrl+C, or part 2's way for one program to stop another gracefully, stops it within 5 seconds (Shut down in the settings
   window is a click, so it is checked in QA), every plugin process ended (none left in the process
   list). This needs part 2's child processes and graceful stop.
5. Clicks: Settings opens the settings window, its buttons work (Configure opens the file in a text editor, Open logs shows the
   log in Explorer, View screenshots opens the folder), the handle drags the toolbar, Hide hides every drawing; after each, keys
   still reach the game.
6. A Development task can be collected on Windows (below).

Points 1 to 4 are checked by the Windows session in the build, point 4 once part 2 has landed, and points 1 and 2 only if the
game is already open. Points 5 and 6 need real clicks near the game, which only the owner gives: they are in the QA plan and
in the `win-` task. Nothing in the build sends input to anything: buttons and drags are tested by calling the window procedure
with made-up messages on windows LeafPeek makes itself (plan steps 5 and 6), never with injected input.

**Which steps wait for part 2.** Only the end-to-end run of `leafpeek run` with its plugins (points 3 and 4, and 1 and 2 when
the game is open) and the `win-` task: plugins are child processes, and stopping them on Windows is part 2's. Everything else
(the drawing module, the canvas, stacking, the interfaces of decision 5, the documents) is built and tested without it, and
`leafpeek overlay`, which runs the same `Overlay` and `Screen` with no plugins (leafpeek/tools/overlay.py:34-35), gives an
end-to-end drawing check before part 2 lands. So the item is not blocked as a whole; the plan marks the waiting steps.

**The first `win-` task: `win-overlay-keeps-keyboard`** (`kind: recording`, `platform: windows`, `amount: 1`, `seconds: 120`),
added by the plan's step that makes `run` work end to end, not before: until then it could not be collected, and the Mac's panel
does not list it ("Not shown: 1 task for Windows"). Its instructions: press Start Recording; walk left for about 2 seconds with
the arrow key; click Settings; drag the settings window by its title bar a little; close it with its ✕; walk right for about 2 seconds; drag the toolbar's handle a little; walk left again; press
Stop Recording. The agent checks the recording (`leafpeek recording moments`) for the character moving after each click and
drag, which shows the keyboard stayed with the game, and that the recording exists at all, which shows the panel's buttons work
on Windows. It is the request's "the Development plugin's tasks can be collected on Windows", shown on Windows. Part 4's
font-set tasks follow it.

### 8. Documents

- **docs/recordings.md**, "Watching for results": on Windows, Git Bash's `tail -n 0 -F` as written, with the path
  `~/LeafPeekData/tasks/events.jsonl`; or PowerShell's `Get-Content -Wait -Tail 0 "$env:USERPROFILE\LeafPeekData\tasks\events.jsonl"`
  (it waits for new lines, like `tail -F`, but needs the file to exist, so the first line of a task that has never had a result
  is seen with Git Bash's form only). "Collection tasks": on Windows the owner starts
  `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run`.
- **README.md**: the intro's "Capture works on Mac only so far" (README.md:8-9) becomes "on Mac and Windows"; "Setup on Windows"
  says `leafpeek run` works there; the sentence "A program that is not a plugin can draw there too (Mac only)" (README.md:142)
  loses "(Mac only)".
- **docs/design.md**: 5 (the `Opener` interface and `describe()` beside the others); 5.3a (an "Overlay" bullet replacing "Not yet:
  the overlay", with decisions 1 to 4 in brief, the Tk note of decision 6, and the exclusive-full-screen and wheel gaps); 12.8
  ("Only Mac has one so far" becomes Mac and Windows; on Windows one controls window holds every button and the settings window
  and takes clicks only where it draws; the settings window paragraph's "Finder or Explorer" is already there); section 2's "How
  the rules are checked" (the overlay's calls that change a window are refused for any window the canvas did not make); 15
  (package layout: `platform/win/`).

## Acceptance criteria

1. On the Mac: `.venv/bin/pytest` passes, with the new pure tests running and the Windows-only tests skipped;
   `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `python -c "import leafpeek.platform.win.overlay,
   leafpeek.platform.win.drawing, leafpeek.platform.win.desktop"` succeeds.
2. Pure tests, on any computer, show: a box is a 1-pixel outline in its colour; a line covers its ends; a text has its backing
   at 0.65 black, or its `background` solid, under its letters, at its top-left or, with `right`, top-right; a button with a
   detail has the text left and detail right; a dialog is painted above a button that overlaps it, its contents moved to its
   corner; every output pixel is premultiplied (no colour channel above its alpha); a fake coverage of 255 gives the text's colour
   at full alpha and 0 gives the backing; nothing outside the shapes has alpha above 0.
3. Pure tests show the hit test: a point on a dialog's button gives that button even over another button; a point on the
   dialog's background gives the dialog (taken, nothing called); a point on a button outside a dialog gives it; any other point
   gives nothing. And the drag: press, two moves and a release call `press()` once, then `dragged` with movements in the game's
   pixels (screen pixels ÷ scale) and `done` only on the release; a lost capture, `hide()` and `close()` end a drag with `done`.
4. Pure tests of the covered check with made-up records: a visible, opaque window above the game overlapping it by 8 pixels
   each way covers it; 7 pixels, a click-through window, a cloaked one, a minimized one, an invisible one or one of ours do not;
   the walk stops at 1,000 steps and at a window that has gone; the reference `R` is the first window above the game that is not
   ours, and is never the game.
5. A test with a fake user32 shows every call that changes a window receives only the canvas's own handles (the refusal raises
   for any other), and the game's handle appears only in question calls (`GetWindow`, `IsIconic`, `IsWindowVisible`,
   `DwmGetWindowAttribute`, `GetClientRect`, `ClientToScreen`, `MonitorFromRect`, `GetClassNameW`, `InternalGetWindowText`,
   `IsWindow`).
6. On the Windows PC, with no game and no owner, `LEAFPEEK_LIVE=1` and `tests/platform_contract/test_win_overlay.py` pass: with a
   stand-in game window of LeafPeek's own in another process, the canvas's windows lie over its inside, are topmost when it is
   not covered; with a cover window of LeafPeek's own over it, lie directly above the stand-in and below the cover; hide when it
   is minimized, cloaked or destroyed; follow it to the second monitor; the stand-in stays the foreground window and its window
   procedure receives no message during any of it (decision 3); a capture of the stand-in with part 1's frame source contains no
   overlay pixel; made-up mouse messages to the window procedure press and drag a button; `wait(0.5)` returns within 0.6 s;
   `close()` leaves no window of ours.
7. `desktop.open` gives the same commands as today on `"Darwin"` and `"Windows"` (tests/test_desktop.py's cases, with the system
   named the new way), and on any other system says `UNSUPPORTED`; `logs.started_line()` on the Mac reads exactly as before.
8. tests/test_os_boundary.py passes with no entry for desktop.py or host/logs.py in ALLOWED.
9. After part 2 has landed, on the Windows PC: `leafpeek run` without the game starts and, stopped as part 2 provides (Ctrl+C or its graceful stop), ends within 5
   seconds with no LeafPeek or plugin process left; and if the game is open, end-to-end points 1 and 2 of decision 7 hold for 60
   seconds, with the game's picture rate measured with and without the overlay (recorded, not passed or failed).
10. The owner's checks in the QA plan pass at QA (clicks, drags, keyboard kept, covered, 150%, anti-cheat watch), and the
    `win-overlay-keeps-keyboard` task is collected and shows the character moving after each click.
11. docs/recordings.md, the README and docs/design.md say what decision 8 lists; the capability and taxonomy records match
    "Capability changes"; `tcw validate` passes.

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
- **Part 2's interfaces may change shape** while both parts are built. This part calls only `leafpeek run`'s existing code and
  waits for part 2 to land before its end-to-end step, so it does not depend on their names.
- **Both parts edit tests/test_os_boundary.py's ALLOWED and leafpeek/platform/__init__.py.** Whichever lands second merges the
  other's lines; each removes only its own entries.
