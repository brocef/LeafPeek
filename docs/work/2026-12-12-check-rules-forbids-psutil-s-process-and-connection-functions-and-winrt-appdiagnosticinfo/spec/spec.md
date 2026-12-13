# Spec: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

## Capability changes

- `tools/check-rules` (changed): it reports more names: psutil's, the Windows Runtime's app and process diagnostics, the
  `GetWindowTextLength` message, and the five functions that change which window has the focus.
- No other record changes. The boundary test is a test of LeafPeek's own code, not a capability.

## Problem

- `leafpeek/tools/rules.py:22-99` (`FORBIDDEN_NAMES`) has no psutil name, no `AppDiagnosticInfo`, no `GetWindowTextLength`, and
  none of `SetForegroundWindow`, `SetActiveWindow`, `SetFocus`, `BringWindowToTop`, `SwitchToThisWindow`. Matching is by whole
  word, with an optional `A` or `W` after (rules.py:103), so `GetWindowTextLengthW` is not found today: `GetWindowText`
  followed by `Length` fails the word-end check.
- `tests/test_os_boundary.py` resolves imports and attributes (`_Finder`, lines 65-128) but does not see: `__import__` and
  `importlib.import_module` with a system module's name; star imports (`from os import *` gives no name to follow); a name
  assigned from a module (`s = signal`); the modules `posix`, `nt`, `curses`, `win32gui`, `pythoncom`, `comtypes`;
  `sysconfig.get_platform`, `sys.winver`, `time.tzset`; `os.sep` compared with a constant;
  `asyncio.WindowsSelectorEventLoopPolicy` (and the other `asyncio.Windows*` names); `multiprocessing.set_start_method("fork")`;
  the process settings of `KEYWORDS` (line 39) written as keys of a dictionary literal passed as `**kw`.
- None of these names or forms is used in leafpeek/ outside leafpeek/platform/ today (grep, 2026-12-13), except
  `from importlib import import_module` in `leafpeek/__init__.py:15`, which loads LeafPeek's own modules by name for the
  package's public names.

## Goals

1. `check-rules` reports, as whole words (and with an `A` or `W` form where the name is a Windows function taking text):
   `psutil`, `process_iter`, `net_connections`, `memory_maps`, `AppDiagnosticInfo`, `AppDiagnosticInfoWatcher`,
   `request_info_for_app_async`, `request_info_for_package_async`, `GetWindowTextLength`, `SetForegroundWindow`,
   `SetActiveWindow`, `SetFocus`, `BringWindowToTop`, `SwitchToThisWindow`.
2. The boundary test reports each form listed in the Problem, outside leafpeek/platform/, as a site of its own kind.
3. Neither check reports code allowed today: leafpeek/ stays clean for both, and `multiprocessing.Process`, a comment with the
   word "connections", `import_module(name)` with a name built at run time, and `os.sep` used to build a path are not reported.
4. design.md section 2 names the additions to the rules check.

## Non-goals

- psutil's generic names alone (`Process`, `pids`, `connections`): `multiprocessing.Process` and ordinary words would be
  reported. Forbidding the word `psutil` covers every use through the module (`psutil.Process`, `import psutil`), and the
  distinctive names cover the rest. *Assumption: nobody imports psutil's functions under other names to hide them; the check
  is an early warning, as it says.*
- `from importlib import import_module` alone (leafpeek/__init__.py needs it); only a call whose argument is a constant naming
  a system module is a site.
- Names built while the program runs, for either check.

## Design

- **rules.py**: the new names added to `FORBIDDEN_NAMES` under the existing headings (psutil and the diagnostics under
  "asking the operating system about another process"; `GetWindowTextLength` beside `GetWindowText`; the five focus
  functions under a new heading, "changing which window has the focus"). The module docstring is unchanged; the `A`/`W`
  matching already covers `GetWindowTextLengthA/W` and `SetFocusA`-style forms harmlessly.
- **test_os_boundary.py**:
  - `SYSTEM_MODULES` gains `posix`, `nt`, `curses`, `_curses`, `win32gui`, `win32con`, `win32process`, `pythoncom`,
    `comtypes`.
  - `SYSTEM_NAMES` gains `sysconfig.get_platform`, `sys.winver`, `time.tzset`.
  - `_kind`: an `asyncio.Windows*` name is a site "asyncio Windows policy".
  - `visit_Call`: `__import__("x")`, `importlib.import_module("x")` (however imported) with a constant first argument notes
    `x`; `multiprocessing.set_start_method` or `multiprocessing.get_context` with the constant `"fork"` or `"forkserver"` is a
    site "fork start method".
  - `visit_ImportFrom`: `from os import *`, `from sys import *`, `from signal import *`, `from platform import *`, or a star
    import of a system module, is a site "star import of <module>".
  - `visit_Assign`: a name assigned a module or a dotted name the finder knows (`s = signal`, `k = os.killpg`) is followed
    like an import alias.
  - `visit_Compare`: `os.sep`, `os.altsep`, `os.pathsep` or `os.linesep` compared with anything is a site "os separator
    test".
  - `visit_Dict`: a key that is the constant name of one of `KEYWORDS` is a site, the same kind as the keyword form.
  - Each new form gets an entry in `NEW_SITES` (the existing table of source and expected sites), and the allowed forms of goal
    3 an entry in a new table of sources that must report nothing.
- **tests/test_rules.py**: each new name is found in a line naming it, with the form found; `multiprocessing.Process` and
  "connections" in a comment are not.
- **design.md section 2**: the bullet on the source scan names psutil, the Windows Runtime's diagnostics and the focus
  functions.

## Acceptance criteria

1. `leafpeek check-rules leafpeek/` exits 0, and `rules.find_names` returns each goal-1 name (with `W` for
   `GetWindowTextLengthW`) from a line that names it (a test per name).
2. `rules.find_names` returns nothing for `multiprocessing.Process(target=f)`, `# the connections are closed`, and
   `self.process_iterator`.
3. Every new `NEW_SITES` entry reports exactly its expected kinds; every entry of the new allowed table reports nothing; the
   whole of leafpeek/ outside platform/ reports no site (the existing test, `ALLOWED` still empty).
4. design.md section 2 names psutil, `AppDiagnosticInfo` and the focus functions.
5. The suite passes on 3.14 on both computers; `tcw validate` reports no errors.

## Risks

- A name added to `FORBIDDEN_NAMES` could match an allowed word in some author's plugin (for example a variable called
  `memory_maps`). `check-rules` is advice for plugin authors; the name in the report says why.
- Following assignments can mistake a reassigned name (`s = signal` then `s = "x"`); the finder keeps the last assignment it
  saw, which for a warning is acceptable.
