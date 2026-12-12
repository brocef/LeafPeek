# Implement round 3

Answers review round 2 (review/round-2.md, rejected with 8 small fixes). Done on the Windows PC, on branch
`windows-platform-layer`.

## The fixes

1. **The DwmGetWindowAttribute declaration is code again.** In round 2 a PowerShell replacement wrote a literal `` `n ``, so the
   declaration sat at the end of the comment above it and never ran (`_system.py:55`). The line is split. New Windows test
   `test_every_system_function_has_its_result_and_argument_types_declared` (tests/test_win_windows.py): DwmGetWindowAttribute
   returns `ctypes.c_long` with four arguments, and every user32 function used has its arguments declared. It fails on round
   2's `_system.py` and passes now. Every file the branch changes was searched for a literal `` `n `` or `` `t `` followed by
   anything but a lower-case letter: this was the only one in code (design.md's and the review's are Markdown).
2. **The boundary test finds `os.waitid` and its flags.** New sites: `os.waitid`, `os.add_dll_directory`, `os.O_BINARY`,
   `os.getloadavg`, the `os.P_*` and `os.W*` flags (one kind, "os.P_*/os.W*"), and any `hasattr`, or `getattr` with a default
   (third argument or `default=`), on `os`, `sys` or `signal` ("probe of os" and so on), whatever the name asked about; a
   `getattr` without a default asks nothing of the system and is not a site. ALLOWED recounted: 16 sites in 7 files (new:
   desktop.py's probe of os; plugins.py's `os.waitid` 3 lines, `os.P_*/os.W*` 2, probe of os 2; process.py's probe of signal 1).
   Seven new forms in the test that a new site is found.
3. **wgc.py.** If `stop()` raises during `__init__`'s clean-up, it is ignored and the start-up error is raised, so
   `access_denied()` still sees it. In `copy_out` the bitmap is closed in a `finally` that runs even when closing the operation
   raises; the reading of the bitmap moved to `_read`, and making the copy's error to `copy_failed`. Tests:
   `test_a_clean_up_that_fails_does_not_hide_the_start_up_error` and `test_the_bitmap_is_released_even_when_closing_the_copy_fails`
   both fail on round 2's wgc.py and pass now.
4. **`access_denied` reads `.hresult`** when there is no `.winerror`. Added to
   `test_access_denied_is_recognised_in_every_form_windows_gives_it`.
5. **Tests of the real paths**, with made-up `winrt` modules put in `sys.modules`, so they run on any computer
   (tests/test_win_wgc_logic.py, `fake_winrt`):
   - `test_a_copy_refused_by_windows_raises_an_error_access_denied_recognises` runs the real `copy_out` with an operation whose
     `error_code` is -2147024891, as PyWinRT gives it.
   - `test_starting_a_session_that_fails_part_way_releases_what_it_made_and_raises_the_start_up_error` runs the real
     `WgcSession.__init__`, with making the capture session refused (access denied) after the item, device and pool are made.

   With round 1's wgc.py (f6a2f69) put back for the run, both fail, as do round 2's `test_a_session_that_fails_part_way_
   through_starting_releases_what_it_made` and fix 3's clean-up test. With today's, all pass. The bitmap test passes on round 1's
   code, which never closed the operation, and fails on round 2's (above).
6. **The finder may raise OSError** when Windows refuses the thread's display-scaling setting: `base.WindowFinder`'s docstring,
   spec decision 3 and design 5.3a say so (and that a grab then gives `failed`).
7. **conftest `_plain`** treats `\\.\UNC\server\...` like `\\?\UNC\server\...`; a case added to the long-path test.
8. The contract test is now `test_close_returns_within_a_second_in_the_middle_of_grabs`, with a comment saying that closing
   while a grab waits is tested on a still window of the tests' own. Spec decision 1 says the held picture of the old size is
   given back at once on a size change, and none is offered after the session stops.

## Test result (run just now, on Windows, with the game open)

- `LEAFPEEK_LIVE=1`, `TMPDIR`/`TEMP`/`TMP` = `C:\Temp\leafpeek-tests`: `.venv\Scripts\pytest tests\test_rules.py
  tests\test_os_boundary.py tests\test_platform_base.py tests\test_win_*.py tests\platform_contract tests\test_conftest.py
  tests\test_platform_here.py`: 132 passed, 1 skipped (the colour patch, measured at 1366 × 768).
- `.venv\Scripts\leafpeek check-rules leafpeek\`: "No forbidden names found.", exit 0.
- `git diff --check`: clean.

## Records changed

- docs/design.md 5.3a (display scaling: the finder's OSError).
- This item's spec.md (decisions 1 and 3).

## Files

leafpeek/platform/base.py, leafpeek/platform/win/{_system,capture,wgc}.py, tests/conftest.py, tests/test_conftest.py,
tests/test_os_boundary.py, tests/test_win_{capture,wgc_logic,windows}.py, tests/platform_contract/test_contract.py,
docs/design.md, this item's spec.md and this record.
