# Implement round 2

Answers review round 1 (review/round-1.md, rejected with 13 fixes). Done on the Windows PC, on branch
`windows-platform-layer`. The rejected finding (pictures from between the previous grab and a move stay usable) is left as
step 1 decided.

The new tests below were written with or after their fixes, so they were not all seen to fail first; where a test replaces
an old expectation (fix 6), the old test is changed and says why.

## The fixes

1. **tests/test_os_boundary.py reads the syntax tree.** It follows `import x as y`, `from x import y [as z]` and
   `import a, b`, resolves each name to its full dotted name, and counts `getattr`/`hasattr` with a written name
   (desktop.py's `getattr(os, "startfile")` is now found). Sites: `sys.platform`, every use of the standard `platform` module,
   one-system `os` functions (`os.name`, `uname`, `killpg`, `setsid`, `setpgrp`, `startfile`, `geteuid`, `fork`, `kill` and
   others), POSIX signals and Windows console events (`signal.SIG*`, `Signals`, `pthread_kill`, `CTRL_*`), the Windows flags of
   `subprocess`, the keywords `preexec_fn`, `start_new_session`, `process_group`, `creationflags` and `startupinfo`, and any
   import of a one-system module (ctypes, winreg, msvcrt, _winapi, fcntl, termios, pwd, grp, objc, AppKit, Quartz,
   ScreenCaptureKit, winrt and others). A name used above its import in a function is still resolved; `leafpeek.platform`
   and a local variable called `platform` are not sites. ALLOWED recounted: 11 sites in 7 files (desktop.py's
   `os.startfile` and the `platform` module in host/logs.py are new to the list; recording.py, plugins.py and process.py have
   one more line each, the `hasattr` checks and recording.py's `_platform.platform()`). New tests: every form the review
   listed (24 made-up sources), what is not a site (5), and the platform layer not counted.
2. **conftest `_inside`** takes `\\?\` (and `\\.\`) off a path, and turns `\\?\UNC\server\...` into `\\server\...`, before
   comparing; forward slashes count as backslashes; `ValueError` (different drives) is still "not inside". On a Mac a
   backslash is part of a name and nothing is changed. New test
   `test_the_guard_sees_through_a_windows_path_written_with_its_long_path_prefix` in tests/test_conftest.py.
3. **Two grabs at once start one session.** `_session_for` runs under a lock of its own (`_starting`), so a second grab waits
   for the first one's session and uses it; `_lock` still guards the fields only briefly, so `close()` never waits on a
   session being made. Test `test_two_grabs_at_once_start_one_session` (a factory that takes 0.2 s).
4. **No picture from before a reason.** A grab that ends with a reason (window gone, minimized, hidden, off screen), before or
   after its wait, sets the earliest usable arrival time to now (`_no_picture`), so a picture from before a minimize is not
   returned as new after the restore. Design 5.3a now says this, and that a Windows frame's `time` is when its picture
   arrived. Test `test_after_a_minimize_and_restore_the_picture_from_before_is_not_returned`.
5. **The session of a window that is gone is stopped** (`_no_picture`, for `window_gone` on the session's own handle). Test
   `test_a_session_whose_window_is_gone_is_stopped`.
6. **wgc.py.**
   - Building a session releases what it made if a step fails part way (`__init__` calls `stop()` and raises the
     original error); test `test_a_session_that_fails_part_way_through_starting_releases_what_it_made`.
   - `stop()` removes both handlers, closes the session, drops the held picture, closes the pool and **closes the Direct3D
     device**, each step tried even if one before it failed, the first failure raised at the end; the capture item has no
     `close` in PyWinRT. Test `test_stopping_a_session_releases_everything_even_when_one_step_fails`.
   - The copy's async operation is closed where PyWinRT offers `close`.
   - `Newest` publishes nothing after `drop()` (test `test_nothing_is_published_after_a_drop`), takes one picture at a time,
     and on a size change gives back the held picture of the old size at once, instead of leaving it to be refused by its
     size (the resize test is changed to say so).
7. **Measurements are checked.**
   - windows.py `look` returns None (no window) when `GetClientRect` or `ClientToScreen` fails, so a failed measurement is
     never a window of size zero at (0, 0).
   - `DwmGetWindowAttribute` was declared to return `ctypes.HRESULT`, which raises on failure, so its existing checks
     (`!= 0`) never ran; it now returns a plain number and they do.
   - `dpi.physical_pixels()` raises OSError when Windows refuses the thread's setting, so nothing is measured in other units;
     `WinFrameSource.grab` turns that into `failed`. A setting that cannot be put back is logged once as a warning. Tests:
     three in tests/test_win_dpi.py and `test_a_window_that_cannot_be_measured_fails_the_grab_without_raising`.
8. **Access denied keeps its code.** PyWinRT gives an async operation's `error_code` as an `int` subclass, so the old message
   held it in decimal, which `access_denied` did not recognise. The copy now raises an OSError carrying the code as
   `winerror`, with the text `0x80070005`; a session's own error keeps the code in Windows' form (`session.described`); and
   `access_denied` recognises the code signed or unsigned. Tests: `test_access_denied_is_recognised_in_every_form_windows_gives_it`
   and `test_an_access_denied_copy_gives_permission_missing`.
9. **GetWindowText is on the rules list** (with its A and W forms). The comments in `_system.py` and windows.py that named it
   now describe it instead, so check-rules still exits 0.
10. **`_system.py` imports on a Mac**: the EnumWindows callback type is built on first use (`enum_windows_proc()`).
11. **Tests that passed while finding nothing.** tests/test_win_windows.py's finder test now skips when the game is not
    open. The contract test of `close()` first takes a frame (so the capture is running), then closes while another thread
    grabs in a loop, and checks that the thread ends within a second with `failed`; it runs the same on a Mac, whose `grab`
    also fails once closed.
12. **Spec**: decision 6's module list names `session.py`; decision 9 says `windows.py`'s `look` builds the ctypes structures
    and `permissions.py` uses PyWinRT, and lists the forms the boundary test now finds; decision 1 says a grab with a reason
    counts as a change and a gone window's session is stopped.
13. **For the rules review.**
    - `pip install --dry-run --ignore-installed --report` of `.[windows]` on Python 3.14.10, win32: leafpeek, numpy 2.5.5,
      opencv-python-headless 5.1.0.95, PyYAML 6.0.4, typing_extensions 4.16.0, winrt-runtime 4.2.1,
      winrt-Windows.Foundation 4!10.0.28000.2957, winrt-Windows.Foundation.Collections 4!10.0.28000.2957,
      winrt-Windows.Foundation.Metadata 4!10.0.28000.2957.1, winrt-Windows.Graphics 4!10.0.28000.2957.1,
      winrt-Windows.Graphics.Capture 4!10.0.28000.2957, winrt-Windows.Graphics.Capture.Interop 4.0.0,
      winrt-Windows.Graphics.DirectX 4!10.0.28000.2957.1, winrt-Windows.Graphics.DirectX.Direct3D11 4!10.0.28000.2957,
      winrt-Windows.Graphics.DirectX.Direct3D11.Interop 4.1.0, winrt-Windows.Graphics.Imaging 4!10.0.28000.2957,
      winrt-Windows.Storage.Streams 4!10.0.28000.2957. That is the 13 pinned packages and LeafPeek's three own
      dependencies, nothing else.
    - **The 595 MB of `leafpeek record`** is not frames: recording writes each frame before taking the next and holds no
      queue. Measured on this PC (private memory of the process itself):

      | Stage | Private memory | Working set |
      |---|---|---|
      | Python started | 9 MB | 16 MB |
      | numpy and cv2 imported | 504 MB | 32 MB |
      | a Direct3D 11 device made (then closed) | 560 MB (526 MB) | 70 MB (54 MB) |
      | first grab: session, pool, one copy | 587 MB | 104 MB |
      | after 40 more grabs at 4 a second | 576 MB | 94 MB |

      Importing numpy alone adds 492 MB; with `OPENBLAS_NUM_THREADS=1` it adds 9 MB. So about 490 MB is OpenBLAS's memory
      reserved for its threads (about 31 MB for each of the 16 logical processors), committed but barely touched: the
      working set grows by 16 MB. Capture adds about 70 MB: the Direct3D device and driver, the frame pool's two buffers on
      the graphics card, and one 14 MB copy at a time. Nothing grows over ten minutes (round 1). The Mac's figure is not
      known here; its numpy uses Accelerate rather than OpenBLAS, so this reservation is probably Windows' (and Linux's)
      only.

## Test result (run just now, on Windows, with the game open)

- `LEAFPEEK_LIVE=1`, `TMPDIR`/`TEMP`/`TMP` = `C:\Temp\leafpeek-tests`: `.venv\Scripts\pytest tests\test_rules.py
  tests\test_os_boundary.py tests\test_platform_base.py tests\test_win_*.py tests\platform_contract tests\test_conftest.py
  tests\test_platform_here.py`: 127 passed, 1 skipped (the colour patch, measured at 1366 × 768).
- `.venv\Scripts\leafpeek check-rules leafpeek\`: "No forbidden names found.", exit 0.

## Records changed

- docs/design.md 5.3a ("Which picture": a grab with a reason, the frame's time, a gone window's session).
- This item's spec.md (fixes 4, 5, 12).

## Files

leafpeek/platform/win/{_system,dpi,windows,session,capture,wgc}.py, leafpeek/tools/rules.py, tests/conftest.py,
tests/test_conftest.py, tests/test_os_boundary.py, tests/test_win_{capture,wgc_logic,dpi,windows}.py,
tests/platform_contract/test_contract.py, docs/design.md, this item's spec.md and this record.
