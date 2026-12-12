---
verdict: rejected
judges: 2
---

# Review, round 2

Multi review of af10cb7 (implement round 2): Codex, read-only (six of its eight findings fixed, two partly; NOT DONE), and an
adversarial code reviewer (NOT DONE), decided by the orchestrator after checking the code. On the Mac at af10cb7: 2072 passed,
19 skipped; check-rules exit 0; `tcw validate` clean. Both reviewers agree the remaining fixes are small; round 3 is checked by
confirming each landed, not by a full review.

## To fix in implement round 3

1. `_system.py:55`: the DwmGetWindowAttribute declaration is inside the comment (a literal PowerShell `` `n ``), so it never runs
   and round 2's fix 7 is not in the code (both reviewers; confirmed). Split the line. Add a Windows test that the declared
   result and argument types are set, so this cannot come back silently. Search the branch for other literal `` `n `` or `` `t ``.
2. tests/test_os_boundary.py misses `os.waitid`, `os.P_*` and `os.W*`, used in host/plugins.py:269, 272 and 402 (with
   `hasattr(os, "waitid")`), so ALLOWED is not exact. Add those names (and `os.add_dll_directory`, `os.O_BINARY`,
   `os.getloadavg`), count any `hasattr`, or `getattr` with a default, on `os`, `sys` or `signal` as a site, and recount ALLOWED.
3. wgc.py: if stop() raises inside `__init__`'s clean-up, the original start-up error must still be the one raised (so
   access_denied() sees it); if the copy's operation fails to close, the bitmap is still released (Codex b).
4. capture.py `access_denied`: also recognise an error carrying the code only as `.hresult` (Codex f).
5. Tests that passed with the old code: fix 8's tests (put the decimal-code path of `copy_out` under test with a fake operation
   whose `error_code` is -2147024891); fix 6's start-up test (run the real `__init__` with stubbed winrt modules and one step
   raising). Each must be seen failing against round 1's code; say so in round-3.md.
6. The window finder can now raise OSError when Windows refuses the thread's display-scaling setting: say so in spec decision 3,
   design 5.3a and base.WindowFinder's docstring.
7. tests/conftest.py `_plain`: treat `\\.\UNC\` like `\\?\UNC\`.
8. Notes to settle in the same pass: rename or comment the contract test of closing while a grab waits (it now tests closing in the
   middle of grabs; waiting is covered by the own-window test); spec decision 1 says the held old-size picture is given back at once
   on a size change.

## Separate changes

- More forms the boundary test misses that the code does not use today (`__import__`, importlib, star imports, aliases by
  assignment, posix/nt, sysconfig, sys.winver, os.sep, curses, win32gui, pythoncom, comtypes, asyncio's Windows policy,
  multiprocessing's start method, time.tzset, process settings in a `**kw` dictionary): for part 2, which empties ALLOWED.
- The conftest guard does not see through `\\?\Volume{...}\` and `\\?\GLOBALROOT\` paths: for part 2, which owns conftest.
- GetWindowTextLength (and A/W) on the rules list: added to the psutil rules item.
