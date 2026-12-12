# Implement round 1

Answers no rejection: this is the first round. Done on the Windows PC (Windows 11 Home build 26300, two 2560 × 1440 monitors at
100%, the second to the left of the first), on branch `windows-platform-layer`, one commit per plan step. tcw is not installed
there, so this record and the comments were written by hand; `tcw validate` is run on the Mac.

## Decisions made while building, for the reviewers

1. **Picture rule 2** (spec decision 1). Plan step 1 (comment 2026-12-12T16:41) found that a still window gets no pictures once
   its first has come (2 pictures in 30 s for an unchanging window of LeafPeek's own), while the game draws about every 16 ms
   even without focus (1873 pictures in 30 s). So a grab returns the newest picture whatever its age, provided it came after the
   window last changed size or position, and a session silent for 10 s is started again once.
2. **"After the window last changed" is taken as "after the grab that last saw the old geometry".** The frame source notices a
   change only at a grab, so it cannot know when between two grabs it happened. A picture from between them is still used: its
   contents do not depend on the window's position, and a picture from before a size change has the old size, which decision 3
   refuses. The spec's decision 1 says so. A session restarted for silence may be restarted again only after it has sent a
   picture, so a window that sends nothing is not restarted on every grab.
3. **A picture replaced while it is read** (wgc.py `Held`, capture.py `Replaced`, from session.py). A newer picture can arrive
   while a grab reads the newest. The old one is then closed only when the read ends; if it was closed before the read began,
   `read` raises `Replaced` and the grab takes the newer one. Tests: `test_win_wgc_logic.py` and
   `test_a_picture_replaced_before_its_read_gives_way_to_the_newer_one` in `test_win_capture.py`. In the spec.
4. **The copy goes through `SoftwareBitmap.CreateCopyFromSurfaceAsync`**, not a staging texture: 20.6 ms median, 24.5 ms slowest
   at 2560 × 1440, under the spec's 30 ms. Waited for with the operation's `completed` callback, an event and a 2 s limit, not
   asyncio. PyWinRT refuses to close a buffer reference while a view of it is exported, so `cut` deletes its views before
   returning; the frame owns its pixels.
5. **The device comes from PyWinRT** (`create_direct3d11_device()`), so `_system.py` declares only user32 and dwmapi; no
   `d3d11()`. Spec and plan step 3 corrected.
6. **Python 3.14** (uv's CPython 3.14.10, which includes Tk); PyWinRT has wheels for 3.12, 3.13 and 3.14. The `windows` extra
   pins 13 packages with `==`, each only for `sys_platform == 'win32'`.
7. **The finder keeps the frame bounds in its record** (`Seen.frame`, from `DWMWA_EXTENDED_FRAME_BOUNDS`), since the frame
   source needs them to cut the drawing area out; and the frame source takes the window class from `GameWindow.owner`, which
   the finder sets to the class, so a test's own window can be pictured by its class without a second finder setting.
8. **System-specific code only in leafpeek/platform (the owner's request, 2026-12-12; spec decision 9).** Inside
   `platform/win/`, ctypes is only in `_system.py` and `windows.py`'s `look`, PyWinRT only in `wgc.py` and `permissions.py`, and
   the logic is in plain functions tested on any computer. The capture session's interface moved to its own module,
   `session.py` (commit 4fa1a0c): before, capture.py and wgc.py imported each other. New `tests/test_os_boundary.py` (commit
   6871cee) fails on `sys.platform`, `platform.system()`, `os.killpg`, POSIX signals, `start_new_session` or `ctypes` under
   `leafpeek/` outside `leafpeek/platform/`, and also when a site on its allow-list goes away. The list holds today's 9 sites in
   7 files; parts 2 and 3 empty it.

## What was done, step by step

1. **The capture route** (05d9e31, comment 2026-12-12T16:41). PyWinRT 4.2.1/10.0.28000 installs; `create_for_window`,
   `create_direct3d11_device` and the `IsBorderRequired` property all work; three sessions in a row and a stop while another
   thread waits, no crash; resizing works with `recreate`; the clock of `SystemRelativeTime` is `time.monotonic()`'s (−3 ms
   median). A ready-made package (windows-capture) crashed on its second session in one process, and is not used.
2. **Rules check** (36e34fd). Every Windows name of the spec added to `FORBIDDEN_NAMES`; each also matches with one trailing `A`
   or `W` and is reported in the form found. Three new tests in test_rules.py, which failed first.
3. **Skeleton, display scaling, `current()`** (92000dd). `leafpeek/platform/win/` (`platform()` builds nothing on import),
   `_system.py`, `dpi.py` (`set_process_awareness`, which logs a failure once, and the `physical_pixels()` context manager);
   `platform.prepare_process()`, called first by `cli.main()` only; `current()` on Windows, with the `.[windows]` message when
   PyWinRT is missing; the extra in pyproject.toml. Tests: test_win_dpi.py (4) and three in test_platform_base.py.
4. **Finding the window** (7b40b05). windows.py: `Seen`, `choose`, `reason`, `window_from`, `refreshed` as plain functions,
   `look` and `top_level_windows` calling Windows, `WinWindowFinder`. 9 tests, one on the real system. On the PC: a Tk window of
   1000 × 700 has its inside at 8 px and 31 px from the frame; the game is `MapleStoryClass`, "MapleStory", a `WS_POPUP` of
   2560 × 1440 at (0, 0) (comment 2026-12-12T16:45).
5. **The frame source's logic** (2a149b4). capture.py: `drawing_offset`, `cut`, `size_problem`, `access_denied`,
   `WinFrameSource` (the order of checks in its docstring). About 26 tests with a fake session.
6. **The Windows.Graphics.Capture session** (ddce0b8). wgc.py: `Held`, `Newest`, `copy_out`, `WgcSession` (pointer and yellow
   border off; the frame pool made again on a size change and that picture dropped; `stop()` idempotent). 6 logic tests with
   fakes, and test_win_wgc.py (live): three frame sources in a row, 20 frames each, checking a known colour; `close()` within a
   second while a grab waits.
7. **Permissions** (9bf1fb5). permissions.py: `missing()` is None on Windows 10 version 2004 or newer (and names it otherwise,
   also when the check itself fails); `request()` does nothing. 5 tests.
8. **Contract tests and `_inside`.** `_inside` (63e57b2) was done first, before step 6, because every Windows test run failed
   on it: paths on other drives and `\\?\` paths raised in `os.path.commonpath`. It now compares with `normcase` and treats a
   `ValueError` as not inside; new test in test_conftest.py with `ntpath`. Then (b353438) `tests/platform_contract/
   test_mac_capture.py` became `test_contract.py`, skipped only without `LEAFPEEK_LIVE` and on an unsupported system, with a
   new test of three frame sources in a row; and `test_win_own_window.py`, 10 live tests on a Tk window the tests make: physical
   size and a marker pixel, resize, another monitor, off screen, cloaked, minimized then restored, destroyed, destroyed while
   a grab waits, closed while a grab waits, and a still window sending no pictures.
9. **The game** (the owner left it open, full screen 2560 × 1440, UI Size Ideal). Nothing was sent to it, and it was never
   focused, moved or resized.
   - The finder found it (handle 133052, 2560 × 1440).
   - `LEAFPEEK_LIVE=1 pytest tests/platform_contract/test_contract.py`: 3 passed, 1 skipped (the colour patch test is measured
     at 1366 × 768).
   - `leafpeek doctor`: drawing 2560 × 1440, the captured size matches, 20 captures mean 21.2 ms, slowest 29.1 ms.
   - `leafpeek record win-record-check --duration 60`: 240 frames, 0 failures; the header says `"platform": "windows"`.
   - `leafpeek events win-record-check` and `leafpeek read`: EXP, HP, MP and the character's name are read, but **not the
     level or the job**. Recorded on part 4 by the Mac session; not chased here.
   - `leafpeek record --duration 600`: 2393 frames, 0 failures. The recording process's private memory was 594.6 MB after one
     minute and 595.4 MB near the end (595 s); its working set rose from 114.6 MB to 615.3 MB as that memory came into use, so
     nothing grows over time. `recording moments` found one moment, a map change or black picture at 443.8 s (an earlier run of
     the same length: 2398 frames, 0 failures; its memory figures measured the launcher, not the recording, and were dropped).
   - All recordings and overview pictures made for this step were deleted from the data folder afterwards.
10. **Documents and records.** README ("Setup on Windows"; the Windows test commands), docs/recordings.md (a Windows paragraph),
    docs/design.md (5.1 physical pixels; new 5.3a "Windows implementation"; section 2's Windows names, A/W forms and
    `RegisterHotKey`; 14.4 the shared contract file and the own-window tests), this item's spec (decisions above; new decision
    and criterion 9) and plan step 3, and the capability records below.
11. **Final checks**: below.

## Test result (run just now, on Windows)

- With the game open and `LEAFPEEK_LIVE=1`, `TMPDIR`/`TEMP`/`TMP` = `C:\Temp\leafpeek-tests`: `.venv\Scripts\pytest
  tests\test_rules.py tests\test_os_boundary.py tests\test_platform_base.py tests\test_win_*.py tests\platform_contract
  tests\test_conftest.py tests\test_platform_here.py`: 112 passed, 1 skipped (the colour patch, measured at 1366 × 768).
- `.venv\Scripts\leafpeek check-rules leafpeek\`: "No forbidden names found.", exit 0.
- The whole suite is not run on Windows in this part (its failures, A to K, are part 2's; below). On the Mac, the session there
  ran the whole suite on this branch at b353438: 2054 passed, 19 skipped; check-rules exit 0; `tcw validate` clean.

## What the plan or spec got wrong

- The spec offered a staging texture or a SoftwareBitmap copy, and `D3D11CreateDevice` through ctypes if PyWinRT had no device
  function; step 1 settled both (decisions 4 and 5).
- The spec's decision 1 did not say when "after the window last changed" is measured from (decision 2).
- The race of a picture replaced during its read was not foreseen (decision 3).
- `_inside` was planned for step 8 but had to come before step 6.
- The colour patch contract test assumes 1366 × 768 and skips at the owner's 2560 × 1440; left as it is.

## Not done here, and why

- **The failures of the whole suite on Windows** (A to K in the item's comments: temporary folders inside the home folder,
  path and locale differences, files that cannot be deleted while open, `cv2` and non-ASCII paths, signals, `HOME` against
  `USERPROFILE`, and five plugin tests that hang without `os.killpg`) belong to part 2, leafpeek.work/2026-12-01-milestone-6-
  windows/2026-12-12-leafpeek-s-tests-pass-on-windows. On Windows the tests are run with `TMPDIR`, `TEMP` and `TMP` set to a
  folder outside the home folder (README).
- **The owner's checks in the game** (the launcher's window class, windowed mode, minimizing, 150% scaling, the shop window)
  need the owner; they go to the QA plan, or to `win-` collection tasks once `leafpeek run` works on Windows (part 3).
- The overlay and hotkeys on Windows (part 3).

## Records changed

- Capabilities: `leafpeek.capabilities/frames/local-capture` (description: "same Mac or Windows PC"; gaps: cloaked windows,
  the yellow border before Windows 10 build 20348, no hotkeys) and `leafpeek.capabilities/tools/check-rules` (description: Mac
  and Windows names), as capabilities.yaml declares.
- Taxonomy: none.
- This item's spec.md and plan.md (above), and comments 2026-12-12T16:41 (step 1) and T16:45 (step 4).

## Files

leafpeek/platform/__init__.py, leafpeek/platform/win/{__init__,_system,dpi,windows,session,capture,wgc,permissions}.py,
leafpeek/tools/rules.py, leafpeek/cli.py, pyproject.toml, tests/conftest.py, tests/test_conftest.py, tests/test_rules.py,
tests/test_platform_base.py, tests/test_win_{dpi,windows,capture,wgc_logic,wgc,permissions}.py, tests/test_os_boundary.py,
tests/platform_contract/test_contract.py (was test_mac_capture.py), tests/platform_contract/test_win_own_window.py, README.md,
docs/recordings.md, docs/design.md, docs/capabilities/frames/local-capture/{description.md,tcw-capability.yaml},
docs/capabilities/tools/check-rules/description.md.
