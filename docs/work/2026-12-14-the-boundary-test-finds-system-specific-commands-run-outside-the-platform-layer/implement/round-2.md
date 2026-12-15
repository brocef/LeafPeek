# Implement round 2

Answers review round 1 (rejected): all seven findings, each with a test seen to fail before its fix.

## What was done, by finding

1. **A `:=` in a comprehension** (tests/test_os_boundary.py): `_Finder.walrus` collects the `:=` assignments made inside a
   comprehension; `_in_scope(..., comprehension=True)` makes them again in the scope around it once the comprehension's own
   names are put back, and passes them on outwards through a comprehension inside another. A function or lambda starts with
   no list, so a `:=` inside a lambda inside a comprehension stays in the lambda. Tests: `command = ["git"]` then
   `[(command := ["open"]) for _ in [0]]` then a run is an `open command`; the same nested in a dictionary comprehension in a
   function; swapped (`git` in the comprehension) is nothing; and the lambda form is nothing. The first three failed before.
2. **Chained comparisons**: `visit_Compare` looks at each pair of neighbouring operands by itself. Tests:
   `mp.get_start_method() == "spawn" in ("spawn", "fork")` and `os.sep == sep in ("/", "\\")` are nothing; both failed before.
   Every existing comparison case still passes.
3. **Spaces before `(` and string prefixes** (leafpeek/tools/rules.py): `_PREFIX` (`r`, `R`, `b`, `u` and the `rb`/`br`
   pairs, any capitals; not `f`) before the quotation mark in `_IMPORTER` and in the list and run-function forms of
   `_COMMAND_ONLY`, and `\s*` before `(`. Tests: the five forms Codex named and `import_module(R'mouse')`, `[r"ps", "-A"]`;
   and `subprocess.run(f"ps")` must not be found.
4. **More run functions and keywords**: `_RUNS` gains `getoutput`, `getstatusoutput`, `create_subprocess_exec` and
   `create_subprocess_shell`; `_RUN_KEYWORDS` allows `args=`, `command=`, `cmd=` or `program=` before the text, the boundary
   test's `COMMAND_KEYWORDS`. Tests for each, and `create_subprocess_exec(program="/usr/bin/ps")`.
5. **A name an import made is never read as a command**: must-not-report cases `from webbrowser import open` then
   `subprocess.run([open, p], timeout=5)`, and `import cmd` then `subprocess.run([cmd.x], ...)` and `subprocess.run([cmd], ...)`.
   They pass on the code as it was (the behaviour was already right); each was seen to fail against three mutations: reading
   a plain name whose text is in `COMMANDS`, and reading the last or first part of a dotted name the same way.
6. **`create_subprocess_exec`'s program is a whole path**: `_command_word(node, whole=...)`; `visit_Call` passes
   `whole=True` for `asyncio.create_subprocess_exec`, for its first argument or `program=`. Tests: both forms with
   `"C:\\Program Files\\PowerShell\\7\\pwsh.exe"` are a `pwsh command`; both failed before.
7. **`_PATH`** is `(?:(?:/usr)?/bin/)?`. Tests: `["/usrps"]` and `subprocess.run("/usrps")` are not found; both failed before.

The spec's Design A1, B and C1/C3 say the same now (each marked "review round 1").

## Comparisons (run just now, same scripts as round 1)

- Boundary, origin/main's test against this branch's, over every `.py` file in leafpeek/ (platform included) and tests/ and
  every source in both copies' `NEW_SITES`: 452 files and sources, 1775 results the same, 33 added, **0 lost**. All 33
  additions are this item's own `NEW_SITES` sources (round 1's 29 and this round's 4). No file in leafpeek/ or tests/ gains
  or loses anything.
- check-rules, origin/main's rules.py against this branch's: leafpeek/ 0 → 0, examples/ 0 → 0, tools/ 0 → 0, tests/ 99 → 131
  (all 32 added are example lines in tests/test_rules.py, 13 more than round 1, all this round's new cases), site-packages
  22 → 24 (Pygments' `get-process` in lexers/lisp.py:1882 and `gps` in lexers/shell.py:687, as in round 1), standard library
  9 → 9. **None lost.**

## Test results (run just now)

- tests/test_os_boundary.py and tests/test_rules.py: 121 passed.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, with other builders running):
  3133 passed, 46 skipped, none failed (19 minutes).
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings.

## Records changed

- The spec (Design A1, B, C1, C3). No capability or taxonomy change beyond round 1's.
- New item, low priority, no parent: leafpeek.work/2026-12-14-the-boundary-test-finds-commands-in-a-conditional-expression-at-the-call-text-built-with-or-format-a-walrus
  (the reviewer's four forms, and the two accepted risks).

## Rejections answered

Review round 1: findings 1 to 7 above, all fixed.

## Autonomous decisions

- String prefixes: `r`, `b`, `u` and `rb`/`br` in any capitals; `f` left out, since an f-string's text is built while the
  program runs (and a literal `f"ps -A"` is still found by the "start of a command" form, which never looked at prefixes).
- check-rules' run-function keywords mirror the boundary test's `COMMAND_KEYWORDS` (`args`, `command`, `cmd`, `program`),
  not only the reviewer's `args=`, so the two checks name the same places. Only text right after `(` is read, as before:
  `run(timeout=5, args="ps")` is still not found.
- A `:=` in a comprehension is made again in the scope around it with the same "kept if an import made it" rule as any
  assignment there.
- A name assigned a whole program path (`program = "C:\\Program Files\\...\\pwsh.exe"`, then `create_subprocess_exec(program)`)
  is still read as a command line, by its first word: the name table holds what a name stands for before it knows which
  function will run it. Left as is; not one of the review's findings.
- The review's two accepted risks (`gps` matching Python names, `import mouse` after a colon in prose) are recorded in the new
  low-priority item, not changed here.
