# Plan: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

The two checks are independent; each step leaves the suite passing.

## Step 1: the rules check's names

- `tests/test_rules.py`: a parametrised test that `rules.find_names` finds each goal-1 name in a line naming it
  (`import psutil`, `psutil.process_iter()`, `p.net_connections()`, `p.memory_maps()`, `AppDiagnosticInfo.request_info_async()`,
  `AppDiagnosticInfoWatcher`, `.request_info_for_app_async(`, `.request_info_for_package_async(`, `user32.GetWindowTextLengthW(h)`
  giving `GetWindowTextLengthW`, and the five focus functions), and that it finds nothing in `multiprocessing.Process(target=f)`,
  `# the connections are closed` and `self.process_iterator`. Seen failing first.
- `leafpeek/tools/rules.py`: the names added to `FORBIDDEN_NAMES` under the headings the spec gives.
- Done when: those tests pass; `test_leafpeek_names_no_forbidden_function` still passes (`leafpeek check-rules leafpeek/` exits
  0).

## Step 2: the boundary test's forms

- `tests/test_os_boundary.py`: first the new `NEW_SITES` entries, one per form of the spec's Problem, and a new table
  `NOT_SITES` of sources that must report nothing (`import importlib\nimportlib.import_module(name)\n`,
  `import os\nos.path.join("a", os.sep)\n`, `import multiprocessing\nmultiprocessing.set_start_method("spawn")\n`,
  `from importlib import import_module\n`, `d = {"timeout": 3}\n`), with `test_no_allowed_form_is_found`. Seen failing for the
  new sites.
- Then the finder's changes, as the spec's Design lists: the new modules and names, `asyncio.Windows*`, `__import__` and
  `import_module` with a constant, the fork start method, star imports, assignments, separator comparisons, and dictionary
  keys.
- Done when: every `NEW_SITES` and `NOT_SITES` entry passes, and `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list`
  still passes with `ALLOWED` empty (so leafpeek/__init__.py's `import_module(_PUBLIC[name])` is not reported).

## Documentation Sync

CLAUDE.md has no Documentation Sync section; the project declares no `work.documentation`. Documents this change touches:
- **design.md section 2**, "How the rules are checked", first bullet: name psutil, the Windows Runtime's app and process
  diagnostics, `GetWindowTextLength`, and the functions that change the focus (`SetForegroundWindow` and its family).
- **docs/capabilities/tools/check-rules**: its description gains the new kinds of names (capabilities.yaml declares it
  changed).
- tests/test_os_boundary.py's docstring: unchanged (it describes the approach, not the list).

## Verification

QA plan scenario 1 by hand: a scratch folder with the four lines, `leafpeek check-rules` on it, and on leafpeek/.
