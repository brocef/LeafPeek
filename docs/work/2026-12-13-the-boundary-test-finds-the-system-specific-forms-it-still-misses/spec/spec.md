# Spec: the boundary test finds the system-specific forms it still misses

## Capability changes

None. `tests/test_os_boundary.py` is a test of LeafPeek's own code; no capability or taxonomy entry describes it.

## Problem

All line numbers are of tests/test_os_boundary.py at 7f0ed00. Each "missed" below was measured on 2026-12-14 by calling
`sites_in` on the form (it returned an empty count).

1. **Assignments are not followed.** `_Finder.names` (line 79) is filled only by `visit_Import` and `visit_ImportFrom`
   (lines 86-100). After `s = signal`, `s.SIGTERM` resolves to nothing; after `o = import_module("os")`, `o.killpg(1, 9)` is
   missed. (`k = os.killpg` is already found: the right-hand side names `os.killpg`. It is left out.)
2. **Separator comparisons.** `os.path.sep == "\\"`, and the same with `os.sep`, `os.pathsep`, `os.linesep`, are missed:
   none of them is in `SYSTEM_NAMES` (lines 31-36), and comparing them to text is how code asks "is this Windows?" without
   naming the system. `os.altsep` is `None` on the Mac (measured) and `"/"` on Windows, so any use of it behaves differently
   by system; it is missed too.
3. **Process settings as dictionary keys.** `KEYWORDS` (line 46) is checked only as keyword arguments of a call
   (lines 132-134). `kw["creationflags"] = x` and `{"start_new_session": True}` are missed. LeafPeek's own tests write the
   second form (tests/plugins/escapes/main.py:34), so it is a form this project uses.
4. **asyncio's Windows parts.** `_kind` (lines 70-71) finds only names beginning `Windows`. `asyncio.ProactorEventLoop`,
   `import asyncio.windows_events`, `from asyncio import windows_events` and `asyncio.windows_utils` are missed. On the Mac,
   importing either module fails with `ImportError: win32 only`, and `asyncio` has no `ProactorEventLoop` (measured).
5. **The fork start method.** `multiprocessing.set_start_method("fork")`, `set_start_method(method="fork")` and
   `get_context("fork")` are missed. The Mac offers `spawn`, `fork` and `forkserver` (measured,
   `multiprocessing.get_all_start_methods()`); Windows offers only `spawn` (Python's documentation for `multiprocessing`).
6. **Other importers.** `IMPORTERS` (line 40) holds `__import__` and `importlib.import_module`, so
   `builtins.__import__("ctypes")` and `importlib.__import__("ctypes")` are missed.
7. **The rest of pywin32.** `SYSTEM_MODULES` (lines 27-29) names `win32api`, `win32gui`, `win32con`, `win32process`,
   `pywintypes` and `pythoncom`. pywin32 312 (its wheel for Python 3.14, downloaded and listed on 2026-12-14, not installed)
   puts about fifty more modules at the top level, nearly all named `win32…` (`win32file`, `win32event`, `win32com`,
   `win32service`, `win32pipe`, `win32job`, …) or `_win32…`, plus a few others (`winerror`, `servicemanager`, `winxpgui`,
   and ordinary words such as `timer`, `odbc`, `dde`, `perfmon`, `shell`). All are missed except the six listed.
8. **`from os.path import *`** brings in `sep`, `altsep` and the rest without naming them, and is missed: `STARRED` (line
   38) holds `os`, `sys` and `signal` only.
9. **A false report.** The bare name `__import__` is always taken as the built-in (line 127). A file that defines its own
   `__import__` and calls it with `"ctypes"` is reported as importing ctypes.

None of these forms is in leafpeek/ outside leafpeek/platform/ today (grep and a prototype of this design, 2026-12-14).

## Goals

The test reports, outside leafpeek/platform/:

1. A use through a plain name assigned from something the test already resolves: `s = signal` then `s.SIGTERM` is
   `signal.SIG*`; `o = import_module("os")` (or another importer of `IMPORTERS` with a constant name) then `o.killpg(...)`
   is `os.killpg`. The kind is the kind of the resolved name; the assignment line itself is a site only if its right-hand
   side already is one. The bare `__import__("os.path")` returns the top-level module `os`, so a name assigned from it
   stands for the top-level name only (`importlib.import_module("os.path")` returns `os.path` and stands for that). When an
   assignment's right-hand side does not resolve, a name that an earlier assignment set is forgotten in that scope; a
   name made by an import is kept (names are scoped; see the non-goals). Every check in the file that resolves names (`sites_in`, `starts_in`, `picture_calls_in` and
   `console_events_in`) follows assignments the same way, so `w = cv2.imwrite` then `w(p, x)`, and
   `run = subprocess.run` then `run(["x"])` with no timeout, are found.
2. A comparison (`==`, `!=`, `in`, `is` and the rest) in which one side is `os.sep`, `os.pathsep`, `os.linesep`,
   `os.path.sep` or `os.path.pathsep` (however imported) and another side is a text constant: one site of the kind
   "separator comparison". `os.altsep` and `os.path.altsep` are sites wherever used, each its own kind.
3. A text constant that is one of the process settings of `KEYWORDS`, used as a key of a dictionary display or as the index
   of a subscript: a site of the same kind as the keyword argument (`"creationflags="`, `"start_new_session="`, …), so a
   line counts once per setting whichever way it is written.
4. `asyncio.ProactorEventLoop`, and any import or use of `asyncio.windows_events` or `asyncio.windows_utils` (as
   `import asyncio.windows_events`, `from asyncio import windows_events`, or `from asyncio.windows_utils import …`): the
   existing kind "asyncio Windows names".
5. A call of `multiprocessing.set_start_method` or `multiprocessing.get_context` (however imported) whose method, given by
   position or as `method=`, is a text constant other than `"spawn"`: a site of the kind "start method other than spawn".
6. (Dropped after review: `builtins.__import__` and `importlib.__import__`. See non-goals.)
7. Any module whose top-level name begins `win32` or `_win32`, and `winerror`, `servicemanager` and `winxpgui`: a site whose
   kind is the top-level name, as for the modules listed today.
8. (Dropped after review: `from os.path import *`. See non-goals.)
9. (Dropped after review: a file's own `__import__`. See non-goals.)

And it does not report (goal 10): `os.sep.join(parts)`, `"a" + os.sep + "b"`, `text.split(os.linesep)`, `c == os.sep` with
`c` a variable, `multiprocessing.get_context("spawn")`, `multiprocessing.get_context(method="spawn")`,
`multiprocessing.set_start_method("spawn")`, `multiprocessing.get_context()`, `p = os.path` then
`p.join("a", "b")`, a dictionary with other keys (`{"timeout": 5}`, `kw["env"]`), the word `"creationflags"` in an ordinary
string, `asyncio.SelectorEventLoop()`, `import asyncio.events`, and a name reused for ordinary text in another
function: `def a(parts):` / `sep = os.sep` / `return sep.join(parts)` followed by `def b(line):` / `sep = ","` /
`if sep == ";": ...`. Every form the test finds or passes today keeps its result.

## Non-goals

- An f-string or bytes module name (`__import__(f"ctypes")`, `__import__(b"ctypes")`): Python refuses a bytes name
  (`TypeError: module name must be a string`, measured), and an f-string with nothing to fill in is a form nobody writes;
  one with something to fill in is a name built at run time.
- Following anything but a plain `name = value` assignment (or `name: type = value`, or `(name := value)`): not
  attribute targets (`self.o = os`), function return values, or a name assigned in another function through `global` or
  `nonlocal` (an import of a name the function declares `global` is followed: it is the module's, review round 2).
  Names are scoped (review round 1, decisions 2 and 3): a function, a lambda, a comprehension and a class body start from
  the names around them, and what they assign or import is forgotten when they end. A function written in a class body
  starts from the names around the class, not the class body's, but knows the names the class body's own imports made
  (review round 2). Inside a scope, an assignment of something unresolved, a parameter, a loop's or comprehension's
  variable, a name in a tuple target, a `with ... as` or `except ... as` name, a name a `case` pattern captures and a `def`
  or `class` of that name each forget a name an assignment made. A name an import made is kept against all of these, in its scope and
  every scope inside it (`from cv2 import imread` / `imread = None` / `imread(p)` is still reported), so that the test
  finds every use the version before assignments were followed found (decision 1).
  *What this still misses, and where it still reports portable code:*
  - an alias used in a function written above the assignment that makes it, or assigned in a function through `global`
    and used elsewhere (`def setup(): global run; run = subprocess.run`), or held in an attribute
    (`self.run = subprocess.run`);
  - an alias forgotten in one branch is forgotten after it, whichever branch runs (`s = signal` / `if x: s = None` /
    `s.SIGTERM` is not reported);
  - a name made by an import inside a function (one it does not declare `global`) is not known in another function that
    uses the same name, even when that name holds the same module there (`Quartz = _quartz()`, where `_quartz` imports
    Quartz, is not followed; the version before scopes found it by the name alone, and the file is still reported at the
    import);
  - a name an import made is still followed after a parameter, loop variable or assignment reuses it, so code that reuses
    an imported name for something portable is reported (`from os import sep` / `def f(sep): sep == ";"`); errs towards
    reporting;
  - `+=` and `del` do not forget an alias an assignment made (`sep = os.sep` / `sep += ","` / `sep == ";"` is reported).
  The measured run of leafpeek/ outside platform/ is clean.
- Separators compared with something other than a constant, and the separators of `ntpath` and `posixpath` (both modules
  import on either system).
- Process settings reached any other way: `kw.get("creationflags")`, `kw.setdefault(...)`, `dict.update` with a dictionary.
  (`dict(creationflags=...)` is a keyword argument and is already found.)
- Other start-method routes: `multiprocessing.context`, `concurrent.futures.ProcessPoolExecutor(mp_context=...)` given a
  context made elsewhere.
- `asyncio.IocpProactor` and `asyncio.unix_events`: no reviewer found them and LeafPeek has no use for either.
- pywin32's modules with ordinary names (`timer`, `odbc`, `dde`, `perfmon`, `shell`, `mmapfile`, and its helpers such as
  `commctrl` and `afxres`): a top-level module of that name could be another package's. Code that imports them uses a
  `win32…` module too.
- check-rules (design section 2): leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules.
- Dropped after review (B3), because no example of them exists in any code and goal 9 added a way to miss things:
  `builtins.__import__` and `importlib.__import__` (old goal 6), `from os.path import *` (old goal 8), and treating the
  bare `__import__` as something else in a file that defines its own (old goal 9; such a file is still reported, which errs
  towards reporting). Problems 6, 8 and 9 above stay as they are.
- System-specific commands run as a subprocess (`["open", "-R", path]` outside leafpeek/platform/):
  leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer.
- Scanning tests/ for system-specific code: tests legitimately differ by system (the test's own comment, line 318-319).

## Design

All in tests/test_os_boundary.py; nothing else changes.

- **Module-level tables**: `SYSTEM_MODULES` gains `winerror`, `servicemanager`, `winxpgui`; `SYSTEM_NAMES` gains
  `os.altsep`, `os.path.altsep`. `STARRED` and `IMPORTERS` do not change. New: `SEPARATORS` (the five names of goal 2), `START_METHODS` (the two functions of goal 5).
- **One test for "is this a system module"**: a small function `_system_module(top)` (in `SYSTEM_MODULES`, or beginning
  `win32` or `_win32`) replaces the three `in SYSTEM_MODULES` tests (lines 60, 89, 100).
- **`_kind`**: the asyncio rule also takes `asyncio.ProactorEventLoop` and any name whose second part is `windows_events`
  or `windows_utils`.
- **`visit_Import`**: notes an `import asyncio.…` line too, so `import asyncio.windows_events` is a site; `import asyncio`
  and `import asyncio.events` resolve to no kind.
- **`_Finder`**: a helper that gives the module a call imports, if the call is an importer with a constant name (used by
  `visit_Call` and `visit_Assign`); `visit_Assign` and `visit_AnnAssign` (goal 1), which record which names they set so
  that an unresolved assignment forgets only those; scopes for functions, lambdas, comprehensions and classes, each
  starting from a copy of the names around it and reading its own imports first (non-goals, after review round 1); `visit_Compare` (goal 2); `visit_Dict` and `visit_Subscript` (goal 3); the start-method
  check in `visit_Call` (goal 5).
- **One way of resolving names for every check**: a function that reads the module's own imports first and then visits the whole
  tree in order with a `_Finder` (as `sites_in` does today). `starts_in`, `picture_calls_in` and `console_events_in` each
  become a small `_Finder` subclass run through it, so they follow assignments exactly as `sites_in` does, in place of
  their own `ast.walk` loops.
- **Tests**: each form of goals 1-5 and 7 becomes a `NEW_SITES` entry with its exact count; each form of goal 10 joins
  `test_what_is_not_system_specific_is_not_a_site`. The module docstring keeps "It is an early warning"; the comment above
  `NEW_SITES` gets a line naming this item, as the previous item did (line 212).

### Order with the check-rules item

The two items touch no file in common: this one changes only tests/test_os_boundary.py; the check-rules item changes
leafpeek/tools/rules.py, tests/test_rules.py, docs/design.md section 2, docs/plugins.md, README.md and two record
descriptions. The check-rules item lands first because plugin authors see it; this item does not depend on it, may be built
at the same time, and no blocker is recorded.

## Acceptance criteria

1. Every new `NEW_SITES` entry reports exactly its expected kinds and counts (`test_every_form_of_a_new_site_is_found`).
   The entries are at least these, with these results:
   - `from importlib import import_module` / `o = import_module("os")` / `o.killpg(1, 9)`: `{"os.killpg": 1}`
   - `import signal` / `s = signal` / `s.SIGTERM`: `{"signal.SIG*": 1}`
   - `o = __import__("os.path")` / `o.killpg(1, 9)`: `{"os.killpg": 1}` (the bare `__import__` gives the top-level module)
   - `import os` / `if os.path.sep == "\\":` / `pass`: `{"separator comparison": 1}`
   - `from os import sep, linesep, pathsep` / `sep != "/"` / `linesep == "\r\n"` / `";" in pathsep`:
     `{"separator comparison": 3}`
   - `import os` / `os.altsep` / `os.path.altsep is None`: `{"os.altsep": 1, "os.path.altsep": 1}`
   - `kw = {}` / `kw["creationflags"] = 8`: `{"creationflags=": 1}`
   - `kw = {"start_new_session": True}` / `f(**kw)`: `{"start_new_session=": 1}`
   - `import asyncio` / `asyncio.ProactorEventLoop()`; `import asyncio.windows_events`; `from asyncio import windows_events`;
     `from asyncio.windows_utils import pipe`: each `{"asyncio Windows names": 1}`
   - `import multiprocessing` / `multiprocessing.set_start_method("fork")`;
     `from multiprocessing import set_start_method` / `set_start_method(method="forkserver")`;
     `import multiprocessing as mp` / `ctx = mp.get_context("fork")`: each `{"start method other than spawn": 1}`
   - `import win32com.client, win32file, win32event`: `{"win32com": 1, "win32file": 1, "win32event": 1}`
   - `from win32com.client import Dispatch` / `import winerror, servicemanager, winxpgui`:
     `{"win32com": 1, "winerror": 1, "servicemanager": 1, "winxpgui": 1}`
2. Each form of goal 10 reports nothing, among them the two-function example (`sep = os.sep` in one function, `sep = ","`
   compared with `";"` in the next), `multiprocessing.set_start_method("spawn")` and
   `multiprocessing.get_context(method="spawn")`.
2a. The other checks follow assignments (goal 1): `starts_in` of `import subprocess` / `run = subprocess.run` /
   `run(["x"])` is `{"subprocess.run without timeout=": 1}`; `picture_calls_in` of `import cv2` / `w = cv2.imwrite` /
   `w(p, x)` is `[2, 3]`; `console_events_in` of `import os` / `k = os.kill` / `k(1, 0)` is `{"os.kill": 2}`. Every
   existing case of those three checks keeps its result.
3. Every `NEW_SITES` entry and every case of `test_what_is_not_system_specific_is_not_a_site` that exists today passes
   unchanged; leafpeek/ outside platform/ reports no site and `ALLOWED` stays empty.
4. `.venv/bin/pytest` passes on the Mac; on the Windows PC, `.venv\Scripts\pytest tests/test_os_boundary.py` passes (the
   test reads syntax only, so it should not differ, but the suite must pass on both computers); `tcw validate` reports no
   errors.

(Every expected result above was checked on 2026-12-14 against a prototype of this design kept outside the repository; the
prototype also reported no site in leafpeek/ outside platform/ and kept every existing result.. The cases added after review, 2a and the
new cases of 2, are checked by the tests written in implement.)

## Risks

- Following assignments makes the test report more in future code: an alias made in one function counts in another. The
  message already says to add a platform interface, and the measured run is clean, so a new report is a real use or a
  rename away from clean.
- A future LeafPeek module named `win32…` outside platform/ would be reported. None exists; the name would be a poor choice
  outside the platform layer anyway.

## Autonomous decisions

- `os.altsep` reported wherever used, rather than only when compared: its value differs by system, so every use does.
- The bytes and f-string forms dropped (non-goal, with the measurement).
- pywin32 found by the `win32`/`_win32` prefix plus three distinctive names, rather than by its full list, from its wheel's
  listing; its ordinary-word modules left out.
- No blocker between the two items; the check-rules item first.
- After review (Codex: ACCEPT; the adversarial spec reviewer: NOT READY), decided by the orchestrator on 2026-12-14:
  - B1 (accepted, blocking): following assignments reported portable code when a name was reused (the two-function `sep`
    example). An unresolved assignment now forgets a name an earlier assignment set; names made by imports are kept.
  - B3 (accepted): goals 6, 8 and 9 dropped; no example of them exists, and goal 9 added a way to miss things.
  - B4 (decided): every check resolves names the same way; `starts_in` and `picture_calls_in` follow assignments too.
    The implementer applied the same to `console_events_in`, the fourth check that resolves names, since the decision
    says every check.
  - B5 (accepted): a name assigned from the bare `__import__("os.path")` stands for `os` only.
  - B6 (accepted): the dictionary-key form is cited from tests/plugins/escapes/main.py:34.
  - B7 (accepted): `set_start_method("spawn")` and `get_context(method="spawn")` are must-report-nothing cases.
  - B2 (separate): system-specific command words run as a subprocess go to a new item,
    leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer.
- After code review round 1 (the adversarial code reviewer: REJECT), decided by the orchestrator on 2026-12-14
  (review/round-1.md): an assignment never replaces a name an import made (1); names are scoped by function, lambda,
  comprehension and class, parameters, loop and comprehension variables, annotated assignments and tuple targets forget an
  assigned name, and an import inside a function is local to it (2 and 3); the non-goal above says what is still missed;
  five rules gain a test each (4); `os.sep in ("\\",)` and `multiprocessing.get_start_method() == "fork"` go to a new
  low-priority item (5). The implementer added: a `def` or `class` of a name forgets it too, and a name an import made in
  an enclosing scope is kept against parameters and assignments, as one made in the same scope is.
- After code review round 2 (the adversarial code reviewer: NOT DONE), decided by the orchestrator on 2026-12-14
  (review/round-2.md): a method starts from the names around its class plus the class body's import-made names (1);
  `with ... as`, `except ... as` and `case` names forget an assigned name (2); three rules gain a test each, the class
  body as a scope, a comprehension variable not leaking, and function defaults being visited (3). The implementer added:
  `:=` is an assignment, and an import of a name a function declares `global` is read as the module's, which origin/main's
  copy found and round 2 missed (implement/round-3.md).
