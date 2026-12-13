# The boundary test finds the system-specific forms it still misses

`tests/test_os_boundary.py` reports system-specific code outside leafpeek/platform/. These forms still slip past it (each
checked by a reviewer, 2026-12-13):

- following an assignment: `o = import_module("os")`, `s = signal`, `k = os.killpg`;
- comparing a separator: `os.path.sep == "\\"`, `os.sep`, `os.altsep`, `os.pathsep`, `os.linesep`;
- a process setting as a dictionary key: `kw["creationflags"] = x`, `{"start_new_session": True}` passed as `**kw`;
- asyncio's Windows parts named otherwise: `asyncio.ProactorEventLoop`, `import asyncio.windows_events`,
  `from asyncio import windows_events`;
- the fork start method: `multiprocessing.set_start_method("fork")`, `set_start_method(method="fork")`, `get_context("fork")`;
- importing by name other ways: `builtins.__import__("ctypes")`, `importlib.__import__("ctypes")`, an f-string or bytes name;
- the rest of pywin32: `win32com.client`, `win32file`, `win32event` and the others;
- `from os.path import *`.

A `__import__` the file defines itself is still reported (harmless, but wrong).

## Origin

Left out of leafpeek.work/2026-12-12-check-rules-forbids-psutil-s-process-and-connection-functions-and-winrt-appdiagnosticinfo
(its spec's non-goals), and found by its reviewers (the Mac session's adversarial reviewer; the Windows reviewer), 2026-12-13.

## References

- That item's spec, "Non-goals", and its review round 1.
