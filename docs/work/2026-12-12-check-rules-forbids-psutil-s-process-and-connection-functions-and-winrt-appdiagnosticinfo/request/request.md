# check-rules forbids psutil's process and connection functions and WinRT AppDiagnosticInfo

## What and why

The rules check (design section 2, `leafpeek check-rules`) lists the system functions that reach another program's process or
its network connections, but not the ways a Python author would most likely use: `psutil` (`process_iter`, `Process(...)` and
its `memory_maps`, `connections`/`net_connections`, `pids`), on every platform, and the Windows Runtime's `AppDiagnosticInfo`,
which leads to process information through snake-case methods. Add them, with tests, and say so in design section 2.

Added by later comments on this item (2026-12-12):
- `GetWindowTextLength` (with its A and W forms): it may send WM_GETTEXTLENGTH to the window, like `GetWindowText`.
- `SetForegroundWindow`, `SetActiveWindow`, `SetFocus`, `BringWindowToTop` and `SwitchToThisWindow`: a static backstop for
  never changing the game's focus.
- Forms that tests/test_os_boundary.py (operating-system code only under leafpeek/platform/) does not catch yet, unused in the
  code today: `__import__("ctypes")`; `importlib.import_module("platform")` and `from importlib import import_module`;
  `from os import *` and `from signal import *`; an alias by assignment (`s = signal; s.SIGTERM`); `import posix` /
  `import nt`; `sysconfig.get_platform()`; `sys.winver`; `os.sep == "\\"`; `curses`, `win32gui`, `pythoncom`, `comtypes`;
  `asyncio.WindowsSelectorEventLoopPolicy`; `multiprocessing.set_start_method("fork")`; `time.tzset`; process settings
  passed in a `**kw` dictionary.

## Product changes

None for players. For anyone writing LeafPeek's code or a plugin: `leafpeek check-rules` reports these names too, and the
boundary test reports these forms outside leafpeek/platform/.

## Out of scope

Catching names built while the program runs (both checks are early warnings, as they say). Changing what LeafPeek itself does:
none of these names or forms is used in the code today (checked 2026-12-13).

## Constraints

- Both checks must not report code that is allowed, for example `multiprocessing.Process` or the word "connections" in a
  comment: a check that cries wolf gets ignored. *Assumption: where a name is too common to forbid alone, the distinctive
  ones (and the `psutil` module itself) are enough.*
- The Windows platform layer and Windows parts 2 and 3 are merged (they changed rules.py and test_os_boundary.py), so the
  item can be built now.

## References

- leafpeek/tools/rules.py and tests/test_rules.py: the list and its tests.
- tests/test_os_boundary.py: the boundary test.
- docs/design.md section 2: the rules, and the check that backs them.
- Review round 1 of the Windows platform layer (2026-12-12), its round 2, and the reviews of Windows parts 2 and 3: where
  each addition came from.
