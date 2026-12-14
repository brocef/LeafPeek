# The boundary test finds the system-specific forms it still misses

(Written 2026-12-14 from the evidence, with the owner away. Each assumption is marked *Assumption*; nothing here was asked of
the owner.)

## What and why

`tests/test_os_boundary.py` holds the owner's rule of 2026-12-12 (design section 5): code that is specific to one operating
system lives only in leafpeek/platform/, and everything else reaches the system through the interfaces there. The test reads
each file's syntax tree and reports such code elsewhere. The reviewers of the item that last widened it (2026-12-13) found
forms it still misses. The ask is to find the ones LeafPeek's code could plausibly use:

- a module or name reached through an assignment: `o = import_module("os")` then `o.killpg(...)`; `s = signal` then
  `s.SIGTERM`;
- comparing a path separator to text, the usual way to ask "is this Windows?" without naming the system:
  `os.path.sep == "\\"`, and `os.sep`, `os.altsep`, `os.pathsep`, `os.linesep` the same way;
- a process setting that differs between systems written as a dictionary key: `kw["creationflags"] = x`,
  `{"start_new_session": True}` passed as `**kw` (LeafPeek's own tests already write it this way, in tests/test_processes.py);
- asyncio's Windows parts under other names: `asyncio.ProactorEventLoop`, `import asyncio.windows_events`,
  `from asyncio import windows_events`;
- the fork start method, which Windows does not have: `multiprocessing.set_start_method("fork")`,
  `set_start_method(method="fork")`, `get_context("fork")`;
- importing by name through `builtins.__import__("ctypes")` and `importlib.__import__("ctypes")`;
- the rest of pywin32 (`win32com.client`, `win32file`, `win32event` and the others);
- `from os.path import *`, which brings in the separators without naming them.

And one false report: a `__import__` the file defines itself is still treated as the built-in one (harmless, but wrong).

Measured on 2026-12-14 against the test as it is: each form above is missed, except that `k = os.killpg`, which the filed
request also listed, is already reported (the right-hand side names `os.killpg`), so it is left out here.

## Product changes

None. The boundary test is a test of LeafPeek's own code; no user can see it. A developer whose change adds one of these
forms outside leafpeek/platform/ gets a failing test, as for the forms it finds today.

## Out of scope

- An f-string or bytes module name (`__import__(f"ctypes")`, `__import__(b"ctypes")`), which the reviewers also named.
  Python refuses a bytes name (`TypeError: module name must be a string`, measured), so that form cannot import anything; an
  f-string with nothing to fill in is a form nobody writes, and one with something to fill in is a name built while the
  program runs, which the test says it cannot see. *Assumption: the owner accepts leaving both out.*
- Any name built while the program runs, a use inside a function above the assignment it depends on, and other forms the
  reviewers did not find: the test stays an early warning, as it says.
- check-rules (the rules of design section 2): its own item,
  leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules.
- Changing LeafPeek's code: none of these forms is in leafpeek/ outside leafpeek/platform/ today (measured).

## Constraints

- The test must not report code that is allowed: the code outside leafpeek/platform/ stays clean and `ALLOWED` stays empty,
  and portable uses (for example joining a path with `os.sep`, or `multiprocessing.get_context("spawn")`) are not reported.
- The suite must pass on both the Mac and the Windows PC (Python 3.14).

## References

- leafpeek.work/2026-12-12-check-rules-forbids-psutil-s-process-and-connection-functions-and-winrt-appdiagnosticinfo: its
  spec's "Non-goals" and its review round 1, where these forms were found.
- tests/test_os_boundary.py: the test.
- docs/design.md section 5 and its testing list (the "Boundary test" line).
- Asked; none provided beyond these (the owner is away).
