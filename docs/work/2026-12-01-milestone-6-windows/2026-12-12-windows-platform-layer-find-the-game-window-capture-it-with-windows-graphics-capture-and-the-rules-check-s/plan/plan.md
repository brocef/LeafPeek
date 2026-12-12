# Plan: Windows platform layer: find the game window, capture it with Windows.Graphics.Capture, and the rules check's Windows names

Revised after plan review 1 (comment of 2026-12-12T16:14), findings 1 to 14.

**Who does what.** The Windows session (`lp-win`) writes the code on the Windows PC, on the branch `windows-platform-layer`,
pushed to GitHub after each step. The Mac session reviews each step's diff, runs the Mac checks on it, and commits the TCW
records. **No step needs the owner (review 14).** The owner is away and asks for in-game actions only through `win-` collection
tasks, so the build uses windows LeafPeek makes itself (design section 2 allows acting on our own windows), and the game only
when it is already open; everything only the owner can do is in the QA plan, done at the end with the owner's other QA.

Each step says where it runs:

- **Mac or Windows**: pure logic tested with made-up records and fake sessions; its tests run on both, and the Mac session reruns
  them in review.
- **Windows**: needs Windows but not the game; may show LeafPeek's own windows on the screen.
- **Windows + game if open**: uses the game only if it is already open on the Windows PC. `lp-win` never starts, focuses, moves or
  closes the game, and sends it nothing; it only takes pictures. If the game is not open, the check moves to QA and the implement
  record says so.

**Bugs outside the platform layer** that the build finds on Windows (in the test guard, the host, the tools) are not fixed here:
`lp-win` adds each, with how it showed, as a comment on part .../2026-12-12-leafpeek-s-tests-pass-on-windows, which owns them
and tests/conftest.py on Windows. The one exception is `_inside` in step 8, which this part's own tests need.

**Commands on Windows** are written for Windows PowerShell 5.1 (review 13). The tests need the temporary folder outside the home
folder (the guard refuses otherwise; part 2 settles this), so each Windows session starts with:

```powershell
New-Item -ItemType Directory -Force C:\Temp\leafpeek-tests | Out-Null
$env:TMPDIR = "C:\Temp\leafpeek-tests"; $env:TEMP = "C:\Temp\leafpeek-tests"; $env:TMP = "C:\Temp\leafpeek-tests"
```

After every step: `.venv/bin/pytest` passes on the Mac, `leafpeek check-rules leafpeek/` exits 0 on both computers, and on
Windows `.venv\Scripts\pytest tests\test_rules.py tests\test_platform_base.py tests\test_win_*.py` passes.

## Step 1: check the capture route on Windows before building on it (Windows; Windows + game if open)

A scratch script **outside the repository** (in the session's own scratch folder; never committed), using PyWinRT only, answers:

1. Which Python (3.14, 3.13 or 3.12, all through uv) has wheels for every PyWinRT package needed: `winrt-runtime`,
   `winrt-Windows.Foundation`, `winrt-Windows.Foundation.Metadata`, `winrt-Windows.Graphics`, `winrt-Windows.Graphics.Capture`,
   `winrt-Windows.Graphics.Capture.Interop`, `winrt-Windows.Graphics.DirectX`, `winrt-Windows.Graphics.DirectX.Direct3D11`,
   `winrt-Windows.Graphics.Imaging`, and any interop package the device needs. Record the exact versions, and the full list of
   what installing them brings in (`pip install --dry-run --report`), for the review of the `windows` extra (review 9).
2. A capture item from a window handle (`create_for_window`), and a Direct3D device: PyWinRT's own interop if it has a function
   for it, otherwise `D3D11CreateDevice` plus `CreateDirect3D11DeviceFromDXGIDevice` through ctypes.
3. A session with cursor capture off and, through `ApiInformation.IsPropertyPresent`, the border off where present; the first
   picture's delay; pictures' interval.
4. Copying the newest picture to ordinary memory at 2560 × 1440 (or the largest size available), both ways of spec decision 1 if
   the first is over 30 ms: median and slowest of 100. Record the `RowPitch` (or stride) seen and whether it is longer than
   width × 4 (review 12).
5. Three sessions one after another in one process, each started, used for 5 seconds and fully stopped before the next starts:
   no crash.
6. Stopping a session and frame pool while a wait is under way: how long it takes.
7. Resizing the window while a session runs: the pictures' `ContentSize` changes, and `Recreate` on the frame pool gives pictures
   of the new size (review 1).
8. Whether pictures keep arriving when the window's contents do not change (review 7). Measured on a still Tk window LeafPeek
   makes itself, and, if the game is open, on the game while it does not have focus: the time between pictures over 30 seconds.
   To take focus from the game, `lp-win` brings its own Tk window to the front (`focus_force` on LeafPeek's window; nothing is
   sent to the game). This answer chooses the picture rule of spec decision 1.
9. Which COM apartment PyWinRT puts the calling thread in, on the main thread and on a new thread (review 13).
10. Whether the picture's arrival time (`SystemRelativeTime`) is on the same clock as `time.monotonic()` (for information only;
    spec decision 1 uses `time.monotonic()` either way).

Items 2 to 7 and 9 use a Tk window LeafPeek makes itself, and the game too if it is open.

**Done when** the answers are posted as a comment on this item (`tcw work comment`), with the picture rule chosen. If PyWinRT
fails any of items 2, 4 or 5, stop there and post the findings for a decision (spec decision 1: there is no fallback). The script
and every picture are deleted.

## Step 2: the rules check's Windows names (Mac or Windows)

- `leafpeek/tools/rules.py`: the added names of spec decision 5 (with `SetWindowsHookEx`'s group comment "watching input meant
  for the game"); the pattern accepts one trailing `A` or `W`; `Match.name` holds the form found; the module docstring says so.
- `tests/test_rules.py`: the cases of acceptance criterion 2, and one test that every name in `FORBIDDEN_NAMES` is found in its
  plain, `A` and `W` forms.
- `tests/fixtures/rules/forbidden_example.py` is unchanged (the existing exit-code test relies on its single match).

**Done when** `pytest tests/test_rules.py` passes and `leafpeek check-rules leafpeek/` exits 0. This step lands before any
Windows code, so every later step is scanned against the full list.

## Step 3: the package skeleton, display scaling and `current()` (Mac or Windows)

- `leafpeek/platform/win/__init__.py`: `platform()` returning
  `Platform(windows=WinWindowFinder(), frames=WinFrameSource(), permissions=WinPermissions(), overlay=None)` (imports inside the
  function, as `leafpeek/platform/mac/__init__.py` does). It does **not** call `prepare_process()` (review 4).
- `leafpeek/platform/win/_system.py`: one function per system library (`user32()`, `dwmapi()`; step 1 found the device in PyWinRT, so no `d3d11()`) that builds and caches
  the ctypes declarations (argument and result types) of the functions spec decisions 2 to 4 use, on first call. No module-level
  `ctypes.windll` or `ctypes.WinDLL`.
- `leafpeek/platform/win/dpi.py`: `set_process_awareness(setter=None)` and a context manager `physical_pixels()` that sets the
  thread's awareness to per-monitor v2 and puts the old one back (spec decision 3). Failure of the process call is logged once at
  debug level.
- `leafpeek/platform/__init__.py`: `prepare_process(system=None, setter=None)` (calls `win.dpi.set_process_awareness` on
  Windows, nothing elsewhere), and the `"Windows"` branch of `current()`: inside the `try` that turns `ImportError` into
  `UnsupportedPlatform`, `import winrt` and then `leafpeek.platform.win`, with the message `capture on Windows needs the optional
  Windows packages: pip install -e ".[windows]"` (review 3). `here()` and `pictures_from` are already there (spec, "Which
  computer the pictures come from") and are left alone.
- `leafpeek/cli.py`: `main()` calls `platform.prepare_process()` before parsing arguments. Nothing else calls it.
- `pyproject.toml`: the `windows` extra with step 1's packages and `==` pins, each marked `; sys_platform == "win32"`.
- `tests/test_win_dpi.py`: `prepare_process("Darwin")` touches nothing (a fake setter records calls); on `"Windows"` with a fake
  setter it calls it once; a failing setter is not an error. No test on the Mac reaches a real Windows call.
- `tests/test_platform_base.py`: `current("Windows")` with `monkeypatch.setitem(sys.modules, "winrt", None)` raises
  `UnsupportedPlatform` naming `.[windows]`; `win.platform()` and `current()` do not call `prepare_process` (a fake records
  calls).

**Done when** the tests pass on the Mac and on Windows, and on the Mac
`python -c "import leafpeek.platform.win, leafpeek.platform.win.dpi, leafpeek.platform.win._system"` succeeds.

## Step 4: finding the window (Mac or Windows; then Windows)

- `leafpeek/platform/win/windows.py`: a plain record `Seen` (handle, class name, title, visible, minimized, cloaked, inside
  rectangle on screen, frame bounds, monitor found); pure `choose(seen, window_class)` and `reason(seen_or_none)` (spec
  decision 2's rules and table, with the detail "hidden by Windows" for a cloaked window); `window_from(seen)` building the
  `GameWindow`; and `WinWindowFinder(window_class="MapleStoryClass")` whose `find_game_window`, `refresh` and `backing_scale`
  (1.0) gather `Seen` records through `_system` inside `dpi.physical_pixels()`. Titles through `InternalGetWindowText`; nothing
  that names a process.
- `tests/test_win_windows.py` (runs everywhere): acceptance criterion 3's window cases, with records modelled on the survey
  (the game at (0, 0, 2560, 1440); a second monitor at x −2560; a Discord-like window titled "MapleStory" of another class;
  a minimized game; a cloaked game; a reused handle whose class changed).
- A Windows-only test in the same file (skipped elsewhere) that `WinWindowFinder().find_game_window()` returns `None` or a
  window of class `MapleStoryClass`, without the game needed.

**Done when** the tests pass on both computers, and `lp-win` runs `find_game_window()` once on a Tk window of its own (with
`window_class` set to Tk's class) and, if the game is open, once on the game, and posts the results (handle, drawing size,
screen position) as a comment.

## Step 5: the frame source's own logic (Mac or Windows)

- `leafpeek/platform/win/capture.py`: pure functions `drawing_offset(inside, frame_bounds)`, `cut(buffer, row_length, size,
  offset, drawing)` (reads rows `row_length` bytes apart, drops alpha, returns a new contiguous blue-green-red array; review 12),
  `usable(...)` (the picture rule step 1 chose, spec decision 1), `size_problem(picture_size, frame_bounds)` (the `failed` detail
  of spec decision 3), and `WinFrameSource`, taking a session factory and a window-state function so tests can give it fakes.
  `grab()` follows the order: closed → reason table → session for this handle (a new one if the old one's item closed) → newest
  usable picture or wait → if none, reason table again, else `timed_out` (review 11) → size check → cut → `Frame`. `close()` as
  in spec decision 4.
- `tests/test_win_capture.py` (runs everywhere, with a fake session that hands out made-up pictures): acceptance criterion 3's
  picture cases; a closed source returns `failed` at once; `close()` returns within 1 second while a grab waits on a fake that
  never delivers, and with a fake whose stopping takes 2 seconds (review 13); "access denied" from the fake gives
  `permission_missing`; a grab for a new handle stops the old fake session; a fake whose item closes is replaced on the next grab
  for the same handle; the window state changing to gone or minimized during a wait gives that reason; `cut` with a row length
  of width × 4 + 64 gives the right pixels and an array that owns its memory (`flags.owndata` and C-contiguous).

**Done when** the tests pass on both computers and the test guard reports no thread left running.

## Step 6: the Windows.Graphics.Capture session (Windows) — the riskiest step

- `leafpeek/platform/win/wgc.py`: the session of spec decision 1 (device, frame pool of two buffers, cursor off, border off where
  present, `FrameArrived` keeping only the newest picture and closing the one it replaces, `Recreate` when `ContentSize`
  changes, the copy to ordinary memory chosen in step 1 calling step 5's `cut` before the mapping is released, the restart after
  10 seconds without a picture if step 1 chose that rule, a stop that can be run on another thread and finishes before a new
  session starts), behind the same interface as step 5's fake session. Imports `winrt` only inside its functions. The handling
  of `FrameArrived` takes its frame pool and frames as plain arguments, so it is tested with fakes.
- `tests/test_win_wgc_logic.py` (runs everywhere, with a fake frame pool and fake frames; review 1): a frame whose `ContentSize`
  differs from the pool's size makes the handler call `Recreate` with the new size and keep no picture; the next frame of the
  new size is kept; each replaced frame is closed.
- `tests/test_win_wgc.py` (Windows only; skipped unless `LEAFPEEK_LIVE=1`): on a Tk window of its own, three `WinFrameSource`s
  one after another in one process, each grabbing 20 frames; `close()` under 1 second while a grab waits.

**Done when** these tests pass on Windows, and step 5's tests and the new logic test pass on both computers.

## Step 7: permissions (Mac or Windows)

- `leafpeek/platform/win/permissions.py`: `WinPermissions.missing()` and `request()` as in spec decision 4 (Windows 10 version
  2004 or newer), with `IsSupported()` and the property check behind a function a test can replace.
- `tests/test_win_permissions.py`: supported gives `None`; unsupported, or the cursor property absent, gives the sentence naming
  Windows 10 version 2004.

**Done when** the tests pass on both computers.

## Step 8: the contract tests and the test guard's `_inside` (Mac or Windows, then Windows)

- `git mv tests/platform_contract/test_mac_capture.py tests/platform_contract/test_contract.py`: the skip becomes "unless
  `LEAFPEEK_LIVE=1`", on any system `platform.current()` supports; the fixture is renamed from `mac` to `live`. Add the test of
  three sources in a row (spec decision 7).
- `tests/platform_contract/test_win_own_window.py` (Windows only, `LEAFPEEK_LIVE=1`; review 6): the tests of spec decision 7 on a
  Tk window of 1000 × 700 the test makes (with `prepare_process()` called first, so Tk's sizes are physical pixels), filled with
  one colour and a 10 × 10 marker at the inside's top-left, found with `WinWindowFinder(window_class=<Tk's class>)`. Moving uses
  Tk's `geometry`, minimizing `iconify` and `deiconify`, closing `destroy`; the monitors are listed to find the second one; cloaking
  uses `DwmSetWindowAttribute(DWMWA_CLOAK)` on the test's own window, skipped with the reason if Windows refuses it. None of these
  names is on the forbidden list, and the file is under `tests/`, not `leafpeek/`. Its module docstring says it needs no game.
- `tests/conftest.py`: `_inside` compares `os.path.normcase` of both paths, and returns `False` when `os.path.commonpath` raises
  `ValueError` (review 13). Tests in `tests/test_conftest.py`, with `ntpath` standing in for `os.path`: `C:\Users\Owner\LeafPeekData\x`
  is inside `c:\users\owner\leafpeekdata`; `D:\data` is not inside `C:\Users\Owner`, without an error.

**Done when** `.venv/bin/pytest` passes on the Mac (the live tests skipped), and on Windows, with no game needed:

```powershell
$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract\test_win_own_window.py tests\test_win_wgc.py
Remove-Item Env:LEAFPEEK_LIVE
```

passes, with each skip named with its reason in the implement record. The Mac's own live contract tests are run later, at QA.

## Step 9: the game, if it is open (Windows + game if open)

Only if the game is already open in full screen at 2560 × 1440 (`lp-win` checks with `find_game_window()`):

```powershell
$env:LEAFPEEK_LIVE = "1"; .venv\Scripts\pytest tests\platform_contract\test_contract.py
Remove-Item Env:LEAFPEEK_LIVE
.venv\Scripts\leafpeek doctor
.venv\Scripts\leafpeek doctor --save win-doctor-check
.venv\Scripts\leafpeek record win-record-check --duration 60
.venv\Scripts\leafpeek events win-record-check
.venv\Scripts\leafpeek record win-ten-minutes --duration 600
.venv\Scripts\leafpeek recording moments win-ten-minutes
```

The ten-minute recording checks acceptance criterion 5: no capture failure entry while the game was shown, and the recording
process's memory after 1 minute and at the end (`Get-Process python | Select-Object Id, WorkingSet64`, the recording process
only). Every recording made here, including `doctor --save`'s, is in `%USERPROFILE%\LeafPeekData\recordings\` and is deleted
afterwards (docs/recordings.md "After each recording"; nothing is kept): they are whole frames with other players' names.

**Done when** the output is posted as a comment, or, if the game was not open, a comment says so and these checks are left to
the QA plan.

## Step 10: Documentation Sync and records (Mac or Windows)

AGENTS.md has no Documentation Sync section; the documents this change must update follow from AGENTS.md's rule to keep
docs/design.md current and from spec decision 8:

- `README.md`: "Setup on Windows" (spec decision 8, commands for PowerShell 5.1), and in "Development" that on Windows the tests
  need `TMPDIR`, `TEMP` and `TMP` outside the home folder until part 2 settles it.
- `docs/recordings.md`: the Windows paragraph near its top (paths only; watching `tasks/events.jsonl` on Windows is part 3's).
- `docs/design.md`: 5.1 (physical pixels on Windows), new 5.3a (Windows implementation: decisions 1 to 4, with step 1's findings
  and the picture rule chosen), section 2 (the `A`/`W` forms; `RegisterHotKey` as the way to listen), 14.4 (the contract tests
  are one shared file, plus the Windows own-window tests).
- Capability records: `tcw capabilities set leafpeek.capabilities/frames/local-capture` and
  `.../tools/check-rules` with the descriptions and gaps of the spec's "Capability changes".

**Done when** `tcw validate` passes and the Mac session has reviewed the wording.

## Step 11: final checks (Mac and Windows)

On the Mac: `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. On Windows: the subset named at the
top, step 8's own-window tests, step 9's if the game is open, and `check-rules`. The full Windows suite is not expected to pass
yet (part 2).

## Verification beyond the tests

- **The rules review** (design section 2): a person reads every file under `leafpeek/platform/win/` and the `windows` extra
  against the rules before the branch is merged, including the exact pinned version of each `winrt-*` package and of every
  package they bring in (step 1's list), that LeafPeek's code reaches only the Windows Runtime classes spec decision 6 names, and
  that the extra installs nothing else (review 9). The Mac session asks for it in the review stage and does not merge without it.
- **What the tests cannot show**: that nothing is sent to the game. The review checks that no Windows function called takes the
  game's window as a target of a message or input, only as the subject of a question (`GetClientRect`, `IsIconic`,
  `DwmGetWindowAttribute`, `MonitorFromRect`, `ClientToScreen`, `GetClassNameW`, `InternalGetWindowText`, `IsWindow`,
  `IsWindowVisible`) or of WGC's capture item. Calls that change a window (`DwmSetWindowAttribute`, Tk's `geometry`, `iconify`,
  `focus_force`) are made only in tests and step 1's script, and only on LeafPeek's own windows.
- Pictures taken in steps 1 and 9 are whole frames with other players' names: they stay on the Windows PC and are deleted
  as each step says.
- **The owner-only checks** are in the QA plan (comment replacing the QA plan of 2026-12-12T16:06), done at the end.

## Traceability

| Acceptance criterion | Steps |
|---|---|
| 1 Mac tests, scan, imports | 3, 4, 5, 6, 7, 8, 11 |
| 2 rules test | 2 |
| 3 made-up-record and fake-session tests | 3, 4, 5, 6, 8 |
| 4 own-window live tests | 6, 8 |
| 5 the game, if open (else QA) | 9 |
| 6 owner-only checks | QA plan |
| 7 no forbidden names, no process questions | 2, 4, review |
| 8 documents | 10 |
