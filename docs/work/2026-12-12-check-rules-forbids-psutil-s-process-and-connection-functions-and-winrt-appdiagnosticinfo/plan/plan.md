# Plan: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

(Revised 2026-12-13 after review, with the spec.) The two checks are independent; each step leaves the suite passing.

## Step 1: the rules check's names

- `tests/test_rules.py`: a parametrised test that `rules.find_names` finds each goal-1 name in a line naming it
  (`import psutil`, `psutil.process_iter()`, `p.net_connections()`, `p.memory_maps()`, `AppDiagnosticInfo.request_info_async()`,
  `AppDiagnosticInfoWatcher`, `.request_info_for_app_async(`, `.request_info_for_package_async(`, `user32.GetWindowTextLengthW(h)`
  giving `GetWindowTextLengthW`), and that it finds nothing in `multiprocessing.Process(target=f)`,
  `# the connections are closed` and `self.process_iterator`. Seen failing first.
- `leafpeek/tools/rules.py`: the names added to `FORBIDDEN_NAMES` under the headings the spec gives; the docstring says what
  the check can't see.
- Done when: those tests pass; `leafpeek check-rules leafpeek/` exits 0.

## Step 2: the boundary test's forms

- `tests/test_os_boundary.py`: first the new `NEW_SITES` entries (the new modules and names, an `asyncio.Windows*` name,
  `__import__("ctypes")`, `importlib.import_module("winreg")`, `import_module(name="msvcrt")` after
  `from importlib import import_module`, `from os import *`, `from sys import *`, `from signal import *`), and the allowed
  forms in `test_what_is_not_system_specific_is_not_a_site` (`importlib.import_module(name)`,
  `from importlib import import_module`). Seen failing for the new sites.
- Then the finder's changes, as the spec's Design lists.
- Done when: every entry passes, and `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list` still passes with
  `ALLOWED` empty (so leafpeek/__init__.py's `import_module(_PUBLIC[name])` is not reported).

## Step 3: the follow-up item

- A new item: check-rules names whole packages that break the rules by their module word (pymem, ReadWriteMemory, frida;
  pyautogui, pynput, pydirectinput, pywinauto; scapy, pyshark, pydivert) and shell commands (netstat, lsof, tasklist,
  Get-NetTCPConnection, Get-Process).

## Documentation Sync

CLAUDE.md has no Documentation Sync section; the project declares no `work.documentation`. Documents this change touches:
- **design.md section 2**, "How the rules are checked", first bullet: name psutil, the Windows Runtime's app diagnostics and
  `GetWindowTextLength`, and say what the check can't see.
- **docs/plugins.md**, the check-rules paragraph: what it can't see.
- **docs/capabilities/tools/check-rules**: its description gains the new kinds of names and the limit (capabilities.yaml
  declares it changed).

## Verification

QA plan scenario 1 by hand: a scratch folder with the four lines, `leafpeek check-rules` on it (5 reports: one line names two
forbidden words), and on leafpeek/.
