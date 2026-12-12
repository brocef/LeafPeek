---
verdict: rejected
judges: 1
---

# Review, round 1

Multi review of f6a2f69 against main: an adversarial code reviewer (NOT DONE) and Codex, read-only (NOT DONE), decided by the
orchestrator after checking each finding against the code. Both found nothing that reaches the game's process or sends its
window a message; the windows extra matches the step 1 list (13 packages, `==`, `sys_platform == 'win32'`). On the Mac at
f6a2f69: 2057 passed, 19 skipped; check-rules exit 0; `tcw validate` clean.

## To fix in implement round 2

1. tests/test_os_boundary.py misses most forms of the owner's rule (reviewer, confirmed with made-up files): aliases
   (`import platform as p`), from-imports (`from platform import system`, `from sys import platform`, `from os import killpg`,
   `from signal import SIGKILL`), `signal.Signals`, `import os, ctypes`, `os.name`, `os.setsid`, `os.startfile` (desktop.py:51
   slips past today), `preexec_fn=`, `creationflags`, `platform.mac_ver()`, `os.uname()`, and imports of winreg, msvcrt, fcntl,
   termios, _winapi, objc, AppKit, Quartz, ScreenCaptureKit and winrt. Walk the syntax tree with `ast`, resolving aliases and
   from-imports; recount ALLOWED; add these forms to the test that a new site is found.
2. tests/conftest.py `_inside`: a path spelled `\\?\C:\...` is judged not inside `C:\...`, so the guard lets a write in the
   owner's data folder or home through. Strip `\\?\` (and turn `\\?\UNC\` into `\\`) before normcase; keep "False on
   ValueError" only for different drives; test that `\\?\C:\Users\Owner\LeafPeekData\x` is inside `C:\Users\Owner\LeafPeekData`.
3. capture.py: two grabs at once can both build a session; one is overwritten and never stopped (Codex). Build under the lock,
   or stop the one that loses.
4. capture.py: after a minimize (or cloak, or off screen) and restore, a grab can return the picture from before it (reviewer).
   When a grab returns a reason, set `_changed_at` to now. Add to design 5.3a that a Windows frame's time is when the picture
   arrived.
5. capture.py: a session whose window was found gone is dropped, as the spec says (reviewer 4).
6. wgc.py: release everything already made when building a session fails part way; close the Direct3D device; a failure while
   closing the session must not skip closing the pool and releasing pictures; close the copy's async operation; no picture is
   published after drop() or for the old size after a resize (Codex 2, 3).
7. windows.py and dpi.py: check the results of GetClientRect and ClientToScreen, and of setting and restoring the thread's
   display-scaling awareness; a failed measurement is not turned into a zero-size or misplaced window (Codex 4, 5).
8. An access-denied error from copying or starting a session keeps its code, so it gives permission_missing, not failed
   (wgc.py turns the code into decimal text that access_denied() does not recognise) (Codex 7).
9. rules.py: add GetWindowText (the code avoids it on purpose) (Codex 6).
10. _system.py: `ctypes.WINFUNCTYPE` runs at import and fails on a Mac; build the callback type inside the function.
11. Tests that pass while finding nothing: tests/test_win_windows.py:76-79 when no game window exists (skip instead); the
    contract test's close-while-waiting closes before the session exists on Windows (wait until the grab waits, as the
    own-window test does).
12. Spec: decision 6's module list gains session.py; decision 9 says windows.py also builds ctypes structures.
13. round-1 (or round 2) records the `pip install --dry-run --report` package list for the person reviewing the rules, and says
    what the 595 MB private memory of `leafpeek record` is made of, compared with the Mac if known.

## Rejected

- Codex 2: pictures from between the previous grab and a move may be used. This is the refinement decided in step 1 and
  written into the spec: a picture's contents do not depend on the window's position, and one of the wrong size is refused.

## Separate changes

- The rules list lacks psutil (process_iter, net_connections, Process.memory_maps) and WinRT AppDiagnosticInfo, on every
  platform: a new item.
- Every `leafpeek` command is per-monitor aware on Windows, so Tk windows (label tool, overlay) do not rescale between monitors
  of different scaling: check in part 3 and its QA.
