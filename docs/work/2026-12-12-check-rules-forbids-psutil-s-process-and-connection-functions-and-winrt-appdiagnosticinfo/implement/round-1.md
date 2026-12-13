# Implement round 1: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **The rules check's names.** tests/test_rules.py gained
   `test_psutil_the_app_diagnostics_and_the_window_text_length_are_found` (9 lines, each with the names it must report) and
   `test_ordinary_words_and_the_focus_functions_are_not_found` (`multiprocessing.Process(target=f)`,
   `# the connections are closed`, `self.process_iterator`, `user32.SetForegroundWindow(h)`, `self.text.SetFocus()`). The 9
   failed first. leafpeek/tools/rules.py: `AppDiagnosticInfo`, `AppDiagnosticInfoWatcher`, `request_info_for_app_async`,
   `request_info_for_package_async`, `psutil`, `process_iter` and `memory_maps` under "asking the operating system about
   another process"; `net_connections` under network connections; `GetWindowTextLength` beside `GetWindowText`. The docstring
   says what the check can't see.
2. **The boundary test's forms.** tests/test_os_boundary.py: 13 `NEW_SITES` entries and 6 allowed forms in
   `test_what_is_not_system_specific_is_not_a_site`, seen failing first; then `SYSTEM_MODULES` (posix, nt, curses, _curses,
   win32gui, win32con, win32process, pythoncom, comtypes), `SYSTEM_NAMES` (sysconfig.get_platform, sys.winver, time.tzset),
   `_kind`'s "asyncio Windows names", `STARRED` (a star import of os, sys or signal is the site "from <module> import *"), and
   `IMPORTERS` (`__import__` and `importlib.import_module`, however imported, with a constant name by position or as `name=`,
   noted as an import of that module).
3. **The follow-up item** was filed before this round, at the spec review:
   leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules.

## Acceptance criteria

1. **Met.** `leafpeek check-rules leafpeek/` exits 0 ("No forbidden names found."); each goal-1 name is found (tests).
2. **Met.** The ordinary words give nothing (test), and the focus functions too.
3. **Met.** Every new entry and allowed form passes; `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list`
   passes with `ALLOWED` empty, so leafpeek/__init__.py's `import_module(_PUBLIC[name])` is not reported.
4. **Met.** design.md section 2 names psutil and its three functions, `AppDiagnosticInfo`, `GetWindowText` and
   `GetWindowTextLength`, and says what the check can't see; so do rules.py's docstring and docs/plugins.md.
5. **Met on Windows** (below); the Mac's run is asked of the Mac session at review.

## Test results (run just now, 2026-12-13, Windows, CPython 3.14)

- `pytest tests/test_rules.py`: 21 passed. `pytest tests/test_os_boundary.py`: 15 passed.
- The whole suite: 2200 passed, 246 skipped (`own_console.py -q -rf`, the repository venv).
- QA scenario 1 by hand: a folder with the four lines gives 5 reports (line 2 names two words) and exit 1; scenario 4's file
  (`SetForegroundWindow`, `SetFocus`, `multiprocessing.Process`, a comment on connections) gives "No forbidden names found."
  and exit 0.
- `tcw validate`: 0 errors.

## What the plan or spec got wrong

- The spec said a star import of os, sys or signal "replaces the `os.*`-style note with the module's own kind". There is no
  kind named just "os", so the kind is "from os import *" (and likewise for sys and signal). The plan's list is unchanged.
- Otherwise nothing: the code matched the spec's description of it (the matching's `A`/`W` forms, the finder's imports-first
  walk, `ALLOWED` empty).

## Records changed

- docs/capabilities/tools/check-rules/description.md: names psutil's and the app diagnostics, and that the scan reads only
  the folder's `.py` files (capabilities.yaml declares it changed).
- design.md section 2; docs/plugins.md "The rules".

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`. Evaluated against the whole
change: design.md section 2 and docs/plugins.md updated (above); README.md unchanged (it doesn't list forbidden names);
docs/recordings.md unrelated.

## Autonomous decisions

- Spec review (Mac session, 2026-12-13): Codex accepted; the adversarial reviewer found the focus functions outside section 2
  and the boundary scope too wide. Chosen: focus functions left out, the boundary forms cut down (see the spec's decisions).
- The star import's kind name (above): chosen without consulting, as a naming detail.
