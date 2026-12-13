# Spec: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

(Revised 2026-12-13 after the Mac session's combined review: the focus functions left out of check-rules; the boundary
test's new forms cut down; what check-rules can't see stated.)

## Capability changes

- `tools/check-rules` (changed): it reports more names (psutil's, the Windows Runtime's app diagnostics, `GetWindowTextLength`),
  and its description says what it can't see.
- No other record changes. The boundary test is a test of LeafPeek's own code, not a capability.

## Problem

- `leafpeek/tools/rules.py:22-99` (`FORBIDDEN_NAMES`) has no psutil name, no `AppDiagnosticInfo` (in `Windows.System`) and no
  `GetWindowTextLength`. Matching is by whole word, with an optional `A` or `W` after every name (rules.py:103), so
  `GetWindowTextLengthW` is not found today: `GetWindowText` followed by `Length` fails the word-end check.
- `tests/test_os_boundary.py` resolves imports and attributes (`_Finder`, lines 65-128) but does not see: `__import__` and
  `importlib.import_module` with a system module's name as a constant; star imports of `os`, `sys` and `signal` (`from os
  import *` gives no name to follow); the modules `posix`, `nt`, `curses`, `win32gui`, `pythoncom`, `comtypes`;
  `sysconfig.get_platform`, `sys.winver`, `time.tzset`; `asyncio.WindowsSelectorEventLoopPolicy` and the other Windows names
  of asyncio.
- None of these names or forms is used in leafpeek/ outside leafpeek/platform/ today (grep, 2026-12-13), except
  `from importlib import import_module` in `leafpeek/__init__.py:15`, which loads LeafPeek's own modules by name for the
  package's public names.
- `check-rules` reads only the `.py` files in the folder it is given; nothing says so to the plugin author who runs it.

## Goals

1. `check-rules` reports, as whole words (each also with an `A` or `W` after it, as for every name): `psutil`, `process_iter`,
   `net_connections`, `memory_maps`, `AppDiagnosticInfo`, `AppDiagnosticInfoWatcher`, `request_info_for_app_async`,
   `request_info_for_package_async`, `GetWindowTextLength`.
2. The boundary test reports, outside leafpeek/platform/: the new modules and names of the Problem; the asyncio Windows names
   (`asyncio.Windows*`); `__import__` and `import_module` (however imported) called with a constant naming a system module,
   given by position or as `name=`; and `from os import *`, `from sys import *`, `from signal import *`, each reported as a
   kind of its own, "from os import *" (and likewise), since no kind names the whole module.
3. Neither check reports code allowed today: leafpeek/ stays clean for both, and `multiprocessing.Process`, a comment with the
   word "connections", `self.process_iterator`, `import_module(name)` with a name built at run time, and
   `from importlib import import_module` alone are not reported.
4. What check-rules can't see is said in rules.py's docstring, design.md section 2 and docs/plugins.md: it reads only the
   `.py` files in the folder it is given, never the packages they import or the commands they run, and names built while the
   program runs escape it.

## Non-goals

- The functions that change which window has the focus (`SetForegroundWindow`, `SetActiveWindow`, `SetFocus`,
  `BringWindowToTop`, `SwitchToThisWindow`). Design section 2 and docs/plugins.md forbid reading memory, sending input,
  touching files and the network, not focus; check-rules sends authors to section 2, where there is no such rule; and
  `SetFocus` is also wxPython's ordinary method. Keeping LeafPeek's own windows from taking the focus is LeafPeek's design,
  guarded by its own tests, not a rule for plugins.
- psutil's generic names alone (`Process`, `pids`, `connections`): `multiprocessing.Process` and ordinary words would be
  reported. The word `psutil` covers every use through the module, and the distinctive names cover the rest. *Assumption:
  nobody imports psutil's functions under other names to hide them; the check is an early warning, as it says.*
- A bare `import winrt.windows.system.diagnostics` in a plugin: check-rules doesn't report it (no forbidden word). In LeafPeek's
  own code the boundary test already reports any winrt import outside leafpeek/platform/.
- Forms the boundary test still doesn't catch (deferred; the reviewer's examples): following assignments
  (`o = import_module("os")`, `s = signal`), separator comparisons (`os.path.sep == "\\"`), the process settings as dictionary
  keys (`kw["creationflags"] = x`), `asyncio.ProactorEventLoop`, `import asyncio.windows_events`, and
  `set_start_method(method="fork")`.
- Whole packages and shell commands that break the rules (pymem, pyautogui, scapy, netstat, ...): a separate item.

## Design

- **rules.py**: the new names added to `FORBIDDEN_NAMES` under the existing headings (psutil and the diagnostics under "asking
  the operating system about another process"; `GetWindowTextLength` beside `GetWindowText`). The module docstring gains what
  the check can't see (goal 4).
- **test_os_boundary.py**:
  - `SYSTEM_MODULES` gains `posix`, `nt`, `curses`, `_curses`, `win32gui`, `win32con`, `win32process`, `pythoncom`, `comtypes`.
  - `SYSTEM_NAMES` gains `sysconfig.get_platform`, `sys.winver`, `time.tzset`; a name beginning `asyncio.Windows` is a site of
    its own kind.
  - `visit_Call`: `__import__` or `importlib.import_module` (however imported) whose first argument, or `name=`, is a
    constant: the call is noted as an import of that module, so a system module is a site as if imported.
  - `visit_ImportFrom`: a star import of `os`, `sys` or `signal` is a site of the kind "from os import *" (and likewise);
    a star import of a system module already notes the module. (Changed in the implement round: the first wording, "the
    module's own kind", named a kind that doesn't exist.)
  - Each new form gets an entry in `NEW_SITES`; the allowed forms of goal 3 join the existing
    `test_what_is_not_system_specific_is_not_a_site` (one place for what must report nothing).
- **tests/test_rules.py**: each new name found in a line naming it; `multiprocessing.Process`, "connections" in a comment and
  `self.process_iterator` not.
- **design.md section 2**: the source-scan bullet names psutil, the Windows Runtime's app diagnostics and
  `GetWindowTextLength`, and says what the check can't see. **docs/plugins.md**: the check-rules paragraph says what it can't
  see.
- **Blocked-by**: the item names the Windows platform-layer item, which is at qa; its code is merged on main, so this can be
  built now.

## Acceptance criteria

1. `leafpeek check-rules leafpeek/` exits 0, and `rules.find_names` returns each goal-1 name (with `W` for
   `GetWindowTextLengthW`) from a line that names it (a test per name).
2. `rules.find_names` returns nothing for `multiprocessing.Process(target=f)`, `# the connections are closed`, and
   `self.process_iterator`.
3. Every new `NEW_SITES` entry reports exactly its expected kinds; every allowed form of goal 3 reports nothing; the whole of
   leafpeek/ outside platform/ reports no site (the existing test, `ALLOWED` still empty).
4. design.md section 2 names psutil, `AppDiagnosticInfo` and `GetWindowTextLength`; rules.py's docstring, design.md section 2
   and docs/plugins.md say what check-rules can't see.
5. The suite passes on 3.14 on both computers; `tcw validate` reports no errors.

## Risks

- A name added to `FORBIDDEN_NAMES` could match an allowed word in some author's plugin (for example a variable called
  `memory_maps`). `check-rules` is advice for plugin authors; the name in the report says why.

## Autonomous decisions

- The focus functions (review, 2026-12-13): the adversarial reviewer found them outside section 2's rules and `SetFocus`
  a certain false alarm; Codex accepted the first draft. Chosen: left out (non-goal), since check-rules enforces section 2.
- The boundary test's scope (same review): following assignments, separator comparisons and dictionary keys deferred as
  non-goals, with examples; the rest kept. One table for what must not be a site (the existing test), not two.
