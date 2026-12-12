# Spec: Windows platform layer: find the game window, capture it with Windows.Graphics.Capture, and the rules check's Windows names

Revised after plan review 1 (comment of 2026-12-12T16:14): its accepted findings 1 to 14 are made below, marked "(review N)"
where they change a decision.

## Capability changes

- **Changed** `leafpeek.capabilities/frames/local-capture`: the description becomes "As a developer, I can get lossless frames
  of the game window at its drawing size on the same Mac or Windows PC, with a reason whenever there is no frame." Status stays
  Supported. Gaps: "On Windows, a game window that Windows hides (cloaks), for example on another virtual desktop, gives
  `off_screen`; on Windows 10 before build 20348 Windows may draw its yellow capture border around the game; hotkeys are not
  supported."
- **Changed** `leafpeek.capabilities/tools/check-rules`: the description becomes "As a developer, I can scan my code for
  forbidden system functions, by their Mac and Windows names." Status stays Supported.
- **Taxonomy**: none. "Platform layer" (`leafpeek.taxonomy/platform-layer`) and "Local capture" (`leafpeek.taxonomy/local-capture`)
  already name what this builds; display scaling is defined in this spec and in design section 5.1, not as a new term.

## Problem

`leafpeek.platform.current()` knows only macOS and refuses every other system (leafpeek/platform/__init__.py, `current()`), so
on the owner's Windows PC no tool can find or picture the game. The interfaces a new platform implements already exist
(leafpeek/platform/base.py: `WindowFinder` :106, `FrameSource` :121, `Permissions` :132), and design section 5.4 says what a new
platform must pass. The facts about the Windows PC and the game window come from the survey comment of 2026-12-12T15:59 on the
parent item (referred to below as "the survey", with its point number).

Five things are missing or wrong today:

1. **No Windows window finder or frame source.** Only `leafpeek/platform/mac/` exists.
2. **The rules check would miss Windows names as programs write them.** `check-rules` matches whole words only
   (leafpeek/tools/rules.py:43, the pattern refuses a following letter, digit or underscore). Windows functions that take text
   come in two forms whose names end in `A` or `W` (for example `PostMessageW`), and a Python program calling them through
   ctypes (Python's built-in way of calling functions in system libraries) must use one of those forms. So `PostMessageW`,
   `SendMessageW` and `SetWindowsHookExW` pass the scan today. The list (rules.py:17-39) also lacks many Windows functions
   that read another process, ask about it or its network connections, or send input (survey point 7, review 8).
3. **The contract tests are Mac-only.** tests/platform_contract/test_mac_capture.py is skipped off a Mac (:11-12), and it has no
   test for minimized, closed or moved windows, or for display scaling, which design 5.4 lists.
4. **The test guard's path comparison is wrong on Windows.** Its `_inside` (tests/conftest.py:73-74) compares paths with `==`
   after `os.path.commonpath`, which on Windows compares letter case loosely but returns the first path's spelling, so two
   spellings of one folder can compare unequal; and `commonpath` raises `ValueError` for paths on different drives, which would
   stop the guard. (The guard also refuses to start on Windows because the default temporary folder is inside the home folder.
   That, and the guard on Windows generally, belong to part .../2026-12-12-leafpeek-s-tests-pass-on-windows; this part only
   fixes `_inside`, which its own tests run through, and documents the known workaround.)
5. **No Windows setup is written down.** The README's setup (README.md:13-34) uses `.venv/bin/` and the `mac` extra only;
   docs/recordings.md uses `.venv/bin/`.

## Goals

1. On Windows, `leafpeek.platform.current()` returns a Windows `Platform` whose finder, frame source and permissions satisfy
   design section 5.4, shown on a window LeafPeek makes itself during the build and on the game in the QA plan.
2. Frames have the window's own drawing size in physical pixels, whatever the display scaling of the monitor it is on.
3. `close()` returns within a second, even while a grab waits.
4. `check-rules` finds the Windows forbidden names, in their plain, `A` and `W` forms.
5. Every new module imports safely on a Mac (or is never imported there), and `.venv/bin/pytest` on the Mac passes as before.
6. The contract tests are one file for every platform, plus Windows tests of the pure logic that run on any computer.
7. The README has a Windows setup section; docs/recordings.md says how LeafPeek's commands are written on Windows.
8. The build needs no owner at the Windows PC (review 14): everything the implementer checks uses LeafPeek's own windows, or the
   game only if it is already open; what only the owner can do is in the QA plan.

## Non-goals

- The overlay (`Canvas`) on Windows, and `leafpeek run`: part leafpeek.work/.../2026-12-12-overlay-and-leafpeek-run-on-windows.
  The Windows `Platform` has `overlay=None` until then, which `leafpeek.Overlay` already refuses with a message
  (leafpeek/overlay.py:146). That part also writes how to watch `tasks/events.jsonl` on Windows in docs/recordings.md.
- The rest of the test suite on Windows, tests/conftest.py on Windows beyond `_inside`, and bugs outside the platform layer that
  this part's build finds: part .../2026-12-12-leafpeek-s-tests-pass-on-windows (the implementer notes each such bug there).
- Font sets: part .../2026-12-12-find-out-whether-windows-needs-its-own-font-set-from-pictures-taken-on-windows.
- The capture agent: part .../2026-12-12-a-capture-agent-on-windows-feeds-an-engine-on-another-computer.
- Hotkeys (`Hotkeys` in design 5; deferred on Mac too).
- Several game windows (design open question 3): the largest wins, as on Mac.
- A capture method that does not see through other windows (decision 1), and any second capture method.

## Design

### 1. Capture method: Windows.Graphics.Capture through our own small wrapper

**Windows.Graphics.Capture** (WGC) is the capture system Windows 10 version 1903 and later provide for pictures of one window.
The survey (point 5) found it gives a picture of the game's window alone, at the window's size, in blue-green-red-alpha order,
sees through covering windows, and delivers a new picture about every 20.8 ms once a session runs, the first after 170-190 ms.
A **session** here is one running WGC capture of one window; pictures arrive in a **frame pool**, a small set of picture buffers
on the graphics card that WGC fills.

**Decision: our own wrapper over WGC, using the PyWinRT packages (`winrt-*` on PyPI), and no other route (review 2).**
PyWinRT is the Python projection of the Windows Runtime (the set of modern Windows programming interfaces WGC belongs to): each
Windows interface appears as Python classes with the same names. Its `winrt.windows.graphics.capture.interop.create_for_window`
makes a capture item from a window handle, wrapping Windows' own `IGraphicsCaptureItemInterop::CreateForWindow`.

Reasons:

- **The rules review** (design section 2: every platform-layer dependency is reviewed against the rules). The `windows-capture`
  package is written in Rust, so `check-rules` cannot scan it, and it has helpers that look windows up by process name. With
  PyWinRT, every system call LeafPeek makes is named in LeafPeek's own Python, which `check-rules` scans; PyWinRT itself is a
  generated, one-to-one projection that adds no logic of its own.
- **The crash.** `windows-capture` 2.0.1 crashed Python when a second session started in one process (survey point 5). The
  Windows session has since found the cause: a session was started before the previous one had finished stopping. LeafPeek
  starts several frame sources in one process (each `LocalCapture` without a given platform calls `platform.current()`,
  leafpeek/engine/inputs.py, and tests and tools make several), so our wrapper finishes stopping one session before it starts
  the next, and step 1 of the plan tests three in a row.
- **Control over the lifetime**: one long-lived session per window, handing out the newest picture, and a `close()` we can bound.

**If PyWinRT fails plan step 1** (it cannot make a capture item, a device, or a picture in ordinary memory in under 30 ms, or a
second and third session in one process crash), the implementer stops and reports the findings as a comment for a decision.
There is no ready fallback: `windows-capture` is not used without a new reviewed decision.

What the wrapper does (`leafpeek/platform/win/wgc.py`):

- Makes a Direct3D 11 device (Direct3D is Windows' graphics card interface; WGC delivers pictures into the card's memory and
  needs a device to do so) wrapped as the Windows Runtime `IDirect3DDevice`, with PyWinRT's own
  `winrt.windows.graphics.directx.direct3d11.interop.create_direct3d11_device()` (plan step 1 found it; no ctypes call into
  `d3d11.dll` is needed).
- Creates a free-threaded frame pool of two buffers at the window's current size, and a session with cursor capture off
  (`IsCursorCaptureEnabled` false) and, where Windows has the setting, the yellow border off (`IsBorderRequired` false), and
  starts it (review 12). `IsCursorCaptureEnabled` exists from Windows 10 version 2004, which becomes the minimum (decision 4);
  `IsBorderRequired` exists from Windows 10 build 20348 and in Windows 11, and is set only when Windows reports it present
  (`Windows.Foundation.Metadata.ApiInformation.IsPropertyPresent`). Where it is absent Windows may draw its border around the
  game, a gap the capability records.
- On each `FrameArrived`, keeps that picture as the newest (on the graphics card, without copying it) and closes the one it
  replaces, so the pool's two buffers are never both held, noting the time it arrived (`time.monotonic()`).
- **Size changes (review 1).** When a picture's `ContentSize` differs from the size the frame pool was made with, the wrapper
  calls `Direct3D11CaptureFramePool.Recreate` with the new size and drops that picture, so the next picture fills a buffer of the
  right size. Until it arrives there is no usable picture (the grab waits, decision 1's rule below).
- **Copying a picture to ordinary memory (review 12).** `grab()` copies the newest picture through
  `SoftwareBitmap.CreateCopyFromSurfaceAsync` (plan step 1: 20.6 ms median, 24.5 ms slowest at 2560 × 1440, so no staging
  texture is needed), waiting for it with the operation's `completed` callback and a time limit rather than an asyncio loop.
  The memory is Windows', not LeafPeek's, and its rows may be longer than the picture's width × 4 bytes: the row length in
  bytes is the bitmap plane's stride (equal to width × 4 in every picture seen, but honoured anyway). The copy reads each row
  using that length, drops the alpha channel, cuts out the drawing area (decision 3), and writes a new contiguous
  blue-green-red NumPy array that LeafPeek owns, all before the buffer reference is closed; PyWinRT refuses to close it while
  a view of it is held, so no view may outlive the copy. The `Frame` never points into Windows' memory.
- **A picture replaced while it is read.** A newer picture may arrive while a grab reads the newest one. The held picture is
  then closed only when the read ends; if it was closed before the read began, the grab takes the newer one
  (`capture.Replaced`).
- **COM apartment.** Plan step 1 records which COM apartment (Windows' threading mode for these objects) PyWinRT puts the
  calling thread in, and the wrapper is written so that `grab()` and `close()` work from the threads LeafPeek calls them on.

**Which picture `grab()` returns (review 7).** WGC sends a picture when the window's contents change; the game draws
continuously while it has focus (pictures 20.8 ms apart in the survey), but whether it keeps drawing without focus, and whether
WGC sends anything for a window whose contents do not change, are measured in plan step 1. The rule:

- **If pictures keep arriving** at least once a second whether or not the window has focus or changes: the newest picture is
  returned if it arrived less than 1 second ago and after the window last changed size or position. Otherwise `grab()` waits up
  to its `timeout` for the next one. A picture older than a second is never returned, so a stalled session cannot hand out an old
  picture as new.
- **If pictures stop when nothing changes** (on the game without focus, or on LeafPeek's own still window): the newest picture is
  returned whatever its age, as long as it arrived after the window last changed size or position and the session has reported
  no error, because an unchanged window's last picture is still its current picture. To catch a session that has silently
  stopped, a session with no picture for 10 seconds is stopped and started again once; its first picture (WGC always sends one
  when a session starts) is then current.

Plan step 1 records which applies, and the plan's later steps build that one. **Step 1 chose the second rule** (comment of
2026-12-12T16:41): a still window gets no pictures at all once the first has come, while the game draws about every 16 ms even
without focus. A size or position change is noticed only at a grab, so "after the window last changed" is taken as "after the
grab that last saw the old geometry": a picture between that grab and the change is still used, since its contents do not
depend on the window's position, and a picture from before a size change has the old size, which decision 3 refuses. A
session restarted for silence may be restarted again only after it has sent a picture. A grab that ends with a reason
(minimized, hidden, off screen, gone) also counts as a change: no picture from before it is used, so one from before a
minimize is not returned as new after the restore; and the session of a window that is gone is stopped (review round 1).
On a size change the held picture, of the old size, is given back at once rather than left for a grab to refuse, and no
picture is offered after the session is stopped (review round 1, fix 6).

**After a wait (review 11).** When `grab()` has waited for a picture and none came within its timeout, it checks the window's
state again (decision 2's table) before answering: a window closed or minimized during the wait gives `window_gone` or
`minimized`, not `timed_out`.

**One session per window, started on the first grab and kept.** A grab for a different window (a new handle) stops the old
session and starts one for the new window. A session whose capture item reports `Closed`, or whose window was found gone, is
dropped; if Windows reuses the handle for a new window of class `MapleStoryClass` (the game restarted), the next grab starts a new
session for it rather than reusing the old one (review 11). A grab during the first 170-190 ms waits like any other.

**No BitBlt fallback.** The screen-copying route the survey also measured (`mss`, which copies the screen with BitBlt: 13.8 ms,
but it includes anything on top of the game, so `sees_through_other_windows` would be false) is not added. WGC is present on
every Windows version that still receives updates, the source reports `failed` with Windows' message when it is not, and a second
capture path would double what the platform-layer review must cover for no case seen. DXGI Desktop Duplication (the survey's
third route, which copies a whole monitor) is not used for the same reason. Both stay possible later as their own item if a
player's PC cannot use WGC.

### 2. Finding the window (`leafpeek/platform/win/windows.py`)

**Rules**, from survey points 3 and 7, mirroring the Mac's (design 5.3):

- List every top-level window (`EnumWindows`) and keep those whose class name (`GetClassNameW`) is exactly `MapleStoryClass`,
  that are visible (`IsWindowVisible`), not minimized (`IsIconic` false), and whose drawing area is at least 800 × 600.
  The largest drawing area wins. Titles are never used to match (as on Mac: a Discord window was once taken for the game).
  The class name is a constructor argument (`WinWindowFinder(window_class="MapleStoryClass")`), so the live tests can find a
  window LeafPeek makes itself (decision 7); no LeafPeek command changes it.
- **Never open the game's process.** Nothing here asks which process owns a window (`GetWindowThreadProcessId` becomes a
  forbidden name, decision 5). The window's title is read with `InternalGetWindowText`, which reads the title Windows keeps and
  sends nothing to the window; `GetWindowTextW` is not used, because for some windows it sends the window a message.
- `GameWindow` on Windows: `id` is the window handle (an integer); `owner` is the class name `MapleStoryClass` (the process
  name is not asked for, so the class stands in for the Mac's owning application); `title` is the title as read above;
  `screen` is the drawing area's screen position in physical pixels; `drawing` is its size in pixels.
- **The drawing area** is `GetClientRect` (the window's inside, without title bar or border) placed on the screen with
  `ClientToScreen`. Screen positions may be negative (the owner's second monitor is at x −2560, survey point 2).

**`refresh(window)`** returns `None` (gone) when `IsWindow` is false or the class name is no longer `MapleStoryClass`: Windows
reuses handles, so a handle alone does not prove it is still the game. While the window is minimized its inside measures 0 × 0,
so `refresh` returns the window with its last known geometry, and the frame source reports `minimized`. A handle reused by a new
game window (the game restarted) is taken as the same window, with a new capture session (decision 1); the engine's identity
check after a gap (design 7.4) handles a different character.

**Full screen and windowed (review 10).** Whether the game keeps its window handle when switched between full screen and
windowed mode is not known; the QA plan records it. If it makes a new window, LeafPeek sees `window_gone` and then a new window,
which starts a new stint: acceptable, since the switch is rare and the stint's values are read again at once.

**Reasons without a picture** (`grab()` checks these first, in this order, from the same calls, and again after a wait that
found no picture):

| Check | Reason |
|---|---|
| `IsWindow` false, or class changed | `window_gone` |
| `IsIconic` true | `minimized` |
| `DwmGetWindowAttribute(DWMWA_CLOAKED)` non-zero | `off_screen`, detail "hidden by Windows" |
| `MonitorFromRect(drawing area, MONITOR_DEFAULTTONULL)` gives no monitor | `off_screen` |

A **cloaked** window is one Windows keeps but does not draw on any screen: a window on another virtual desktop is one case, and
Windows cloaks windows for other reasons too, so the detail does not name a cause (review 11). It is `off_screen`, not
`minimized`, because it is drawn on no screen; both are a gap with the stint kept (design 5.2), so the choice changes only the
reason recorded.

The choice among windows, and the reason table, are pure functions over plain records (class, visible, minimized, cloaked,
inside rectangle, monitor found), tested on any computer with made-up records, as tests/test_mac_windows.py does for the Mac.

### 3. Display scaling

**Display scaling** is Windows' setting (100%, 125%, 150%...) that enlarges programs on a monitor. A program that has not told
Windows it handles scaling itself is shown enlarged, and the sizes it is told are shrunk to match ("DPI virtualization"; DPI,
dots per inch, is how Windows measures the scaling: 96 at 100%). **Per-monitor-v2 awareness** is the setting by which a program
tells Windows it handles each monitor's scaling itself, so every size and position it is told is in physical pixels.

- **Where it is set (review 4).**
  - **The process, only in LeafPeek's own commands**: `leafpeek.platform.prepare_process()`, a new function, is called first
    thing in `leafpeek.cli.main()` (leafpeek/cli.py), before any command, and nowhere else: not in `platform()` or `current()`.
    A program that embeds LeafPeek keeps its own process setting (an unaware Tk window stays as its author made it). On Windows
    `prepare_process()` calls `SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)`; elsewhere it does
    nothing. Windows allows this only once, before the process makes its first window, so a failure is logged once at debug level
    and is not an error. The live tests call it themselves before making their window.
  - **Each call that measures windows**: the finder and the frame source wrap their window calls in
    `SetThreadDpiAwarenessContext(PER_MONITOR_AWARE_V2)`, putting the thread's previous setting back afterwards. This holds
    whatever the process chose, so an embedding program still gets physical pixels from LeafPeek. If Windows refuses the
    thread's setting, the finder raises OSError rather than measure in other units, and a grab gives `failed`; a setting that
    cannot be put back is logged once (review rounds 1 and 2).
- **Frames at the window's drawing size.** The survey found the game per-monitor aware (point 3), so its inside measures its
  true drawing size in physical pixels, and WGC pictures it at that size. The frame source checks this on every grab: the
  picture WGC delivers must be the size of the window's frame as the Desktop Window Manager reports it
  (`DWMWA_EXTENDED_FRAME_BOUNDS`, the visible window without its invisible resize border). If they differ (Windows is enlarging
  the window itself, which happens only to a program that is not scaling-aware, or a size change is under way), the source waits
  for a picture of the right size up to its timeout and otherwise returns `failed` naming both sizes. It never resizes a picture:
  a resized picture would match no template (design 5.1).
- **The drawing area inside the picture.** WGC pictures the window's visible frame. The drawing area's offset inside it is the
  inside's screen position (`ClientToScreen`) minus the frame's top-left (`DWMWA_EXTENDED_FRAME_BOUNDS`). In the survey's full
  screen they are equal (offset 0, 0); in windowed mode the title bar and border are cut off this way.
- **`backing_scale()`** returns 1.0: on Windows a screen unit is a physical pixel to a per-monitor-aware thread.
- **What the mixed-scaling check asserts (review 5).** It checks LeafPeek, not the game: on a monitor at 150%, and straddling a
  150% and a 100% monitor, the frame equals the window's inside size as LeafPeek measures it in physical pixels, and the picture is
  not enlarged (no pixel doubling beyond the game's own, the HP bar's colour patch reads as in the Mac's test). Which size the game
  chooses, and whether it keeps its 2× interface at 150%, are recorded as information for design 6.2, not passed or failed. The
  check needs the owner to change a monitor's scaling, so it is in the QA plan; the build checks the same rule on LeafPeek's own
  window at 100% (decision 7).

### 4. Permissions and `close()`

- **Permissions** (`leafpeek/platform/win/permissions.py`). Windows 11 asks no permission for WGC (survey point 7).
  `missing()` returns `None` when `GraphicsCaptureSession.IsSupported()` is true and `IsCursorCaptureEnabled` is present, and
  otherwise a plain sentence: Windows 10 version 2004 or newer is needed (review 12). `request()` does nothing. Newer Windows
  builds have a privacy setting that can block screen capture by desktop programs; when starting a session or copying a picture
  fails with "access denied", `grab()` returns `permission_missing` with a detail naming Settings › Privacy & security and the
  screen capture entry there, and keeps returning it until a later session starts successfully.
- **`close()` within a second.** `close()` sets a "closed" flag and wakes any waiting `grab()` (which returns `failed`,
  "the frame source is closed", as the Mac's does, leafpeek/platform/mac/capture.py:110-111). It then stops the session and frame
  pool on a separate thread and waits at most 0.8 seconds for that to finish, so `close()` returns within a second even if
  Windows is slow to stop; that thread is a daemon and is named, so the test guard reports it if it never ends. Grabs after
  `close()` return `failed` at once.

### 5. Rules check: the Windows names (`leafpeek/tools/rules.py`)

**Matching.** A forbidden name also matches when followed by a single `A` or `W` (`PostMessageW`, `SetWindowsHookExA`), and the
report names the form found. Whole-word matching otherwise stays as it is (`my_CGEventPostLater` still does not match).

**Added names**, from survey point 7, review 8, and the rule "asking the operating system anything about the game process other
than its windows" (design section 2):

- opening, reading or writing another process, or attaching to it: `NtOpenProcess`, `ZwOpenProcess`, `VirtualQueryEx`,
  `VirtualAllocEx`, `VirtualProtectEx`, `CreateRemoteThread`, `NtReadVirtualMemory`, `ZwReadVirtualMemory`,
  `NtWriteVirtualMemory`, `Toolhelp32ReadProcessMemory`, `DebugActiveProcess`;
- asking about another process: `QueryFullProcessImageName`, `GetProcessImageFileName`, `K32GetProcessImageFileName`,
  `EnumProcesses`, `K32EnumProcesses`, `EnumProcessModules`, `EnumProcessModulesEx`, `K32EnumProcessModules`,
  `GetModuleFileNameEx`, `K32GetModuleFileNameEx`, `CreateToolhelp32Snapshot`, `Process32First`, `Process32Next`,
  `NtQueryInformationProcess`, `NtQuerySystemInformation`, `GetWindowThreadProcessId`, and the Windows Runtime class
  `ProcessDiagnosticInfo`;
- its network connections: `GetExtendedTcpTable`, `GetExtendedUdpTable`, `GetTcpTable`, `GetTcpTable2`, `GetTcp6Table`,
  `GetTcp6Table2`, `GetUdpTable`, `GetUdp6Table`;
- sending it input or messages: `PostThreadMessage`, `SendMessageTimeout`, `SendNotifyMessage`, `SendMessageCallback`,
  `AttachThreadInput`, `PrintWindow` (it asks the window to draw itself into LeafPeek's picture, which is a message to the game),
  the Windows Runtime's `InputInjector` and its PyWinRT methods `inject_keyboard_input` and `inject_mouse_input`, and
  `SetCursorPos` and `BlockInput` (LeafPeek has no use for either);
- watching its input: `SetWindowsHookEx`, because it watches input meant for the game (listening for the user's hotkeys uses
  `RegisterHotKey`, which is not on the list).

(`OpenProcess`, `ReadProcessMemory`, `WriteProcessMemory`, `SendInput`, `keybd_event`, `mouse_event`, `PostMessage` and
`SendMessage` are already listed.)

**Our own legitimate uses: no exemption mechanism.** The scan has one exemption, rules.py itself, and keeps it. A legitimate
need is met by a function that is not on the list: `RegisterHotKey` for listening (design 2 already allows listening), and for
LeafPeek's own windows the functions that act on them directly (`UpdateLayeredWindow`, `SetWindowPos`, `InvalidateRect`) rather
than `SendMessage`. A per-line exemption comment would let any author silence the early warning, which the command offers to
plugin authors precisely to catch. If a later part finds it truly needs a listed name, that part changes the list in a reviewed
change to design section 2.

**Not scanned**: compiled packages (PyWinRT is generated code we do not edit). Design section 2 already says the human review
covers dependencies (decision 6).

### 6. Package and imports

- `leafpeek/platform/win/` (named `win`, not `windows`, so it is never confused with the `windows.py` window-finding modules):
  `__init__.py` (`platform()`), `_system.py` (ctypes declarations of the user32 and dwmapi functions used, built only when
  first called; the device comes from PyWinRT, so there are no d3d11 declarations), `windows.py` (finder and pure choice
  logic), `session.py` (the interface between the frame source and a capture session: `Session`, `Picture`, `Replaced`, and
  the Windows error codes), `wgc.py` (the session), `capture.py` (`WinFrameSource`, pure cropping and picture-age logic),
  `permissions.py`, `dpi.py`.
- **Safe on a Mac**: no module imports `winrt` or touches `ctypes.windll` / `ctypes.WinDLL` at import time; they do so inside
  functions that only Windows calls. So the pure functions import and are tested on the Mac. The Windows-only tests are
  skipped off Windows (`sys.platform != "win32"`).
- **`leafpeek.platform.current()` (review 3)** gains `if system == "Windows":`. Inside the same `try` that turns a missing package
  into `UnsupportedPlatform`, it imports `winrt` itself as well as `leafpeek.platform.win`, so a PC without the Windows packages
  gets the message `capture on Windows needs the optional Windows packages: pip install -e ".[windows]"` rather than an error at
  the first grab. The test blocks `winrt` (an entry of `None` in `sys.modules`), not LeafPeek's own module, and on the Mac it
  reaches no Windows system call: `current()` touches nothing native before that import, and `prepare_process` is tested with a
  fake setter.
- `pyproject.toml` gains a `windows` extra listing the PyWinRT packages, each with the marker `; sys_platform == "win32"`, so the
  extra installs nothing on other systems. Exact packages and version pins (`==`) come from plan step 1.
- **The review of the extra (review 9).** The person's rules review of design section 2 covers it: the exact pinned version of
  each `winrt-*` package and of every package they bring in (from `pip install --dry-run --report` on Windows, recorded in the
  step 1 comment); that LeafPeek's code reaches only the Windows Runtime classes this spec names (`GraphicsCaptureItem`,
  `GraphicsCaptureSession`, `Direct3D11CaptureFramePool`, `Direct3D11CaptureFrame`, the Direct3D interop, `SoftwareBitmap` if
  used, `ApiInformation`); and that installing the extra adds nothing else.

### 7. Contract tests

`tests/platform_contract/test_mac_capture.py` becomes `tests/platform_contract/test_contract.py`, for whichever platform
`platform.current()` gives, skipped unless `LEAFPEEK_LIVE=1` and the game is open. Its three tests stay, unchanged in what they
check, and it gains a test that starts and closes three frame sources one after another in one process and grabs from each.

**Live tests on a window LeafPeek makes itself (review 6).** Design section 2 allows LeafPeek to act on its own windows, so the
geometry rules are tested on Windows with no game and no owner: `tests/platform_contract/test_win_own_window.py`, skipped off
Windows and unless `LEAFPEEK_LIVE=1` (it shows windows on the screen, so it is not part of an ordinary run). It calls
`prepare_process()`, makes a Tk window with a title bar whose inside is filled with a known colour and a 10 × 10 marker at its
top-left, and uses `WinWindowFinder(window_class=<Tk's class>)` and a `WinFrameSource` on it:

- the frame equals the inside's size in physical pixels, and its top-left 10 × 10 is the marker (the title bar and border are
  cut off: the offset of decision 3);
- after the window is resized, the next frame has the new size (the frame pool is recreated, decision 1);
- moved to another monitor (the second monitor at x −2560 when there is one; skipped with a reason when there is only one), the
  frame is unchanged in size and content;
- moved wholly off every monitor, `off_screen`; cloaked with `DwmSetWindowAttribute(DWMWA_CLOAK)` where Windows allows it on
  LeafPeek's own window (skipped with a reason otherwise), `off_screen` with "hidden by Windows";
- minimized (`iconify`), `minimized`; restored, a frame again;
- destroyed, `window_gone`, also when the source was waiting (decision 1, "after a wait");
- `close()` returns within a second while a grab waits;
- whether WGC sends pictures while the window does not change (the measurement that decides decision 1's rule).

**What only the owner can do** (closing the game, the game's own full screen and windowed switch, a monitor at 150%, the
launcher, the privacy setting) has no test that waits for the owner. Those checks are in the QA plan, done at the end with the
owner's other QA (review 14).

### 8. Documents

- **README**: a "Setup on Windows" section: uv (`uv python install 3.14`; plan step 1 found PyWinRT wheels for 3.12, 3.13
  and 3.14), `.venv\Scripts\python -m pip install -e ".[windows,dev]"`, commands as `.venv\Scripts\leafpeek`, no permission prompt,
  and, until part .../2026-12-12-leafpeek-s-tests-pass-on-windows settles it, that the tests need `TMPDIR`, `TEMP` and `TMP`
  pointing outside the home folder, for example `C:\Temp\leafpeek-tests`. Commands are written for Windows PowerShell 5.1, the
  PC's default shell (review 13): `$env:TEMP = "C:\Temp\leafpeek-tests"`, `$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest ...`.
- **docs/recordings.md**: one paragraph near its top: on Windows, `.venv/bin/leafpeek` is `.venv\Scripts\leafpeek` and `~` is
  the user's folder (`%USERPROFILE%`). How to watch `tasks/events.jsonl` on Windows is part 3's (overlay and `leafpeek run`).
- **design.md**: 5.1 says a screen position on Windows is in physical pixels; a new 5.3a "Windows implementation" records
  decisions 1 to 4 in brief, as 5.3 does for the Mac, with step 1's findings; section 2's list of example names mentions the
  `A`/`W` forms.
- **tests/conftest.py**: `_inside` compares `os.path.normcase` of both paths, so letter case cannot hide a protected folder on
  Windows, and returns `False` when `os.path.commonpath` raises `ValueError` (paths on different drives cannot be inside one
  another; review 13). This changes nothing on the Mac, where `normcase` returns the path unchanged and there are no drives.

### 9. System-specific code only in leafpeek/platform (added at the owner's request, during implementation)

The owner asked (2026-12-12) that operating-system-specific logic sit behind abstraction layers. In this part:

- Inside `leafpeek/platform/win/`, system calls are kept in their own modules (`_system.py` declares the ctypes functions, and
  `windows.py`'s `look` builds the ctypes structures it passes them; `wgc.py` and `permissions.py` use PyWinRT) and the logic in
  plain functions over plain records; the capture session's interface is its own module (`session.py`), so
  the frame source depends only on it and the Windows.Graphics.Capture session implements it.
- `tests/test_os_boundary.py` fails when code under `leafpeek/` outside `leafpeek/platform/` uses `sys.platform`, the
  standard `platform` module, `os.name`, `os.startfile`, `os.killpg` and the other one-system `os` functions, POSIX signals
  and Windows console events, the one-system process settings (`start_new_session`, `preexec_fn`, `creationflags`...) or a
  one-system module (`ctypes`, `winreg`, `msvcrt`, `fcntl`, `termios`, `_winapi`, `objc`, `AppKit`, `Quartz`,
  `ScreenCaptureKit`, `winrt`...), following aliases, from-imports and `getattr` with a written name; and also when a site on
  its allow-list goes away, so the list stays exact. The list holds today's sites (desktop.py,
  frames/recording.py, host/logs.py, host/plugins.py, host/process.py, tools/browser_app.py, tools/browser_share.py); parts
  .../2026-12-12-leafpeek-s-tests-pass-on-windows and .../2026-12-12-overlay-and-leafpeek-run-on-windows move them behind
  interfaces in `leafpeek/platform/` (child processes, graceful stop, opening a file, describing the system, and
  `platform.here()` in recording.py) and empty it.

### Which computer the pictures come from

This part adds no way of its own to say that pictures come from Windows. It builds on
leafpeek.work/2026-12-12-development-plugin-a-task-file-can-say-which-computer-it-is-for-mac-windows-or-any-and-the-panel-shows-only,
which is committed before this part is built (review 13): `leafpeek.platform.here()` gives `"windows"` on Windows, and
`LocalCapture.pictures_from` gives `here()`, so local capture on Windows reports `"windows"` with no change here. This part adds
only the `"Windows"` branch of `current()` and `prepare_process()` beside them. The capture agent and frame stream (part
.../2026-12-12-a-capture-agent-on-windows-feeds-an-engine-on-another-computer, and milestone 4) must report the agent's own
`here()` to the engine, which sets the frame-stream input's `pictures_from` from it.

### Sweep

Every place that assumes macOS and the platform layer touches was searched (`grep -rn "sys.platform\|platform.system\|darwin"
leafpeek tests`). In scope here: leafpeek/platform/__init__.py, `current()`. Left to the other parts, and named in their
requests: leafpeek/host/plugins.py:244 and :404 (`start_new_session`, `os.killpg`), leafpeek/tools/browser_share.py:216 and
leafpeek/tools/browser_app.py:35-49 and leafpeek/host/process.py:202-209 (signals; `SIGTERM` exists on Windows but is delivered
differently), leafpeek/desktop.py:58 (opening programs). leafpeek/frames/recording.py:63 already writes `windows` in a recording's
header. leafpeek/host/logs.py:64 already handles non-Mac systems.

## Acceptance criteria

1. On the Mac: `.venv/bin/pytest` passes, with the new Windows tests of pure logic running and the Windows-only tests skipped;
   `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `python -c "import leafpeek.platform.win.windows,
   leafpeek.platform.win.capture, leafpeek.platform.win.permissions, leafpeek.platform.win.dpi, leafpeek.platform.win.wgc"`
   succeeds.
2. `tests/test_rules.py` shows `PostMessageW`, `SendMessageA` and `SetWindowsHookExW` found and reported with their form,
   `my_CGEventPostLater` and `PostMessageWx` not found, and every name added in decision 5 found.
3. Tests with made-up records and fake sessions, run on any computer, show: only class `MapleStoryClass`, visible, not minimized,
   at least 800 × 600 is chosen; the largest of two wins; a title containing "MapleStory" on another class is never chosen; the
   reason table of decision 2 gives each reason; a handle whose class changed is gone; the drawing-area offset is inside minus
   frame; decision 1's picture rule (whichever step 1 chose) holds, and a picture from before a size change is never returned; a
   picture whose `ContentSize` changed makes the frame pool be recreated with the new size and is not returned; a window closed
   or minimized during a wait gives `window_gone` or `minimized`, not `timed_out`; a session whose item closed is replaced on the
   next grab for the same handle; the copy honours a row length longer than the width and returns a contiguous array of its own;
   a picture whose size differs from the frame bounds gives `failed` naming both sizes; `close()` returns within 1 second while a
   grab waits and with a fake whose stopping takes 2 seconds; `current("Windows")` with `winrt` blocked raises
   `UnsupportedPlatform` naming `.[windows]`; `prepare_process` is not called by `platform()` or `current()`; `_inside` returns
   `False` for paths on different drives.
4. On the Windows PC, with no game and no owner, `LEAFPEEK_LIVE=1` and `tests/platform_contract/test_win_own_window.py` passes
   (decision 7), and three frame sources one after another in one process each grab frames without a crash.
5. With the game open on the Windows PC in full screen at 2560 × 1440: `tests/platform_contract/test_contract.py` passes;
   `leafpeek doctor` prints the window (class `MapleStoryClass`), a drawing size of 2560 × 1440, and a capture time; `leafpeek
   record` makes a recording whose header says `windows` and whose frames replay with `leafpeek events`; and in 10 minutes of
   `leafpeek record` at 4 pictures a second no capture fails while the game is shown, and the process's memory use at the end is
   within 50 MB of its use after the first minute. The implementer runs these if the game is already open during the build;
   otherwise they are done in QA, and the implement record says which.
6. The owner-only checks of the QA plan pass at QA (minimize and restore, covering window, windowed mode and whether the handle
   is kept, mixed scaling as decision 3 states it, cloaking, closing the game, the launcher, the privacy setting if present, and
   an embedding program's local capture).
7. No file under `leafpeek/` names a function on the forbidden list in any form (criterion 1's scan), and nothing in the
   platform layer asks which process owns a window.
8. The README, docs/recordings.md, design 5.1, 5.3a and section 2 say what decision 8 lists.
9. `tests/test_os_boundary.py` passes, finds a new system-specific site outside `leafpeek/platform/` (shown on made-up files),
   and fails when an allowed site goes away (decision 9).

## Risks

- **PyWinRT may lack a piece** (a device from Python, or a fast copy to ordinary memory). Plan step 1 finds out before anything
  is built on it; if it does, the work stops for a decision (decision 1).
- **The privacy setting that blocks capture** has not been seen on the owner's PC; its exact error is assumed to be "access
  denied". The QA plan asks the owner to try it, if the setting exists on that build.
- **Windowed mode, the launcher, and minimize and restore of the game have not been seen** (survey "owner steps still needed");
  the build checks the same rules on LeafPeek's own window, and the QA plan on the game. The launcher is assumed to have another
  class name; if it is `MapleStoryClass` too, the 800 × 600 limit keeps it out only if it is smaller.
- **A game that is not scaling-aware** in some mode (for example windowed) would be enlarged by Windows, and its frames refused
  as `failed` (decision 3) rather than read blurred. The QA plan's mixed-scaling check shows whether this happens.
- **The game may stop drawing without focus**, which would make the strict picture-age rule report `timed_out` on a game that is
  merely in the background. Step 1 measures it, and decision 1 has the rule for each answer; if the game was not open during
  step 1, the own-window measurement decides and QA confirms it on the game.
- **The game may not be open during the build.** Then criterion 5 moves to QA, and the first sight of the game through the new
  layer is at QA; the own-window tests cover the same code paths beforehand.
