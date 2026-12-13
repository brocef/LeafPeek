# Plan: LeafPeek runs on Python 3.11

Each step leaves the suite passing on 3.14. Step 1 makes it pass on 3.11 too. (Revised 2026-12-13 after the Mac session's
combined review: the tokenizer test is dropped; the compile test is the guard; the future-import test is added.)

## Step 1: the fix

- Change `leafpeek/tools/browser_check.py:51`: `f'{s.name} {s.count if s.count is not None else ''}'.strip()` becomes
  `(s.name if s.count is None else f"{s.name} {s.count}")`, inside the same `_grouped(...)` call. The two give the same text:
  the old form's trailing space, when there is no count, was removed by `.strip()`, and an item's name never begins or ends
  with a space.
- Done when: CPython 3.11 compiles every tracked `.py` file; `import leafpeek.cli`, `leafpeek --help` and
  `leafpeek browser-check --help` work on 3.11 (from the scratch venv with `.[windows,dev]`'s requirements); the existing
  tests of browser_check pass on 3.14.

## Step 2: the compile test

- New file `tests/test_python_version.py`:
  - `tracked_python_files()`: `git ls-files -z '*.py'` from the repository's root, as paths.
  - `find_python_3_11(running=sys.executable, which=shutil.which, run=subprocess.run)`: the Python running the tests if its
    version is 3.11; else, if `which("uv")`, `uv python find 3.11` (exit 0, and the path's `--version` starts "Python 3.11");
    else `which("python3.11")`. Returns `(path or None, uv_found: bool)`. Never runs `uv python install`.
  - `compile_errors(python, files)`: runs `python` once (timeout 120 s) on a script given with `-c` that reads one path per
    line from standard input and calls `compile(source, path, "exec")` on each, printing `path:line: message` for each
    SyntaxError; returns those lines.
  - `test_every_file_compiles_with_python_3_11`: found → assert no errors (the message lists them); not found with uv →
    `pytest.fail("no Python 3.11: run `uv python install 3.11`")`; not found without uv → `warnings.warn(...)` then
    `pytest.skip(...)`, both saying what was looked for.
  - `test_the_search_has_three_outcomes`: `find_python_3_11` and the test's decision with stand-ins for `which` and `run`:
    found (via the running Python, via uv, via python3.11), uv without 3.11, neither.
- Done when: on Windows it runs and passes on 3.14; with the old line 51 put back it fails naming
  `leafpeek/tools/browser_check.py:51` (seen once, then undone; written in the implement round).

## Step 3: the future import everywhere (its own commit)

- A one-off script (in the scratchpad, not committed) adds `from __future__ import annotations` to each of the 139 tracked
  `.py` files without it: after the module docstring and any comment lines that open the file, before the first other
  statement, with one blank line after it where the file's style has one. Not to `tests/fixtures/rules/forbidden_example.py`.
- Then the whole suite on 3.14 and on 3.11 (Windows), and `leafpeek check-rules leafpeek/`.
- Done when: both suites pass as before; `git diff --stat` shows only added lines.

## Step 4: the future-import test

- In `tests/test_python_version.py`: `EXCEPT = {"tests/fixtures/rules/forbidden_example.py": "a test checks its line numbers"}`;
  `missing_future_import(files)` returns each file whose syntax tree has no `from __future__ import annotations` among its
  first statements (after the docstring); `test_every_file_imports_annotations_from_the_future` asserts it returns only
  `EXCEPT`'s files, and that every `EXCEPT` file still exists.
- `test_a_file_without_the_import_is_named`: on a temporary folder with one file lacking it and one having it.
- Done when: both pass; removing the import from any tracked file makes the first fail naming it (seen once, then undone).

## Step 5: the full suite on 3.11

- On Windows: the whole suite from the scratch venv (CPython 3.11.18, `.[windows,dev]`'s requirements). On the Mac: the Mac
  session, with `.[mac,dev]`.
- Any 3.11-only failure is fixed in this step. Windows already passed after step 1 (2173 passed, 246 skipped), before steps 2-4.
- Done when: both runs pass apart from tests skipped on 3.14 on that computer; the counts are written in the implement round.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`, so the documents this change
touches are chosen here:
- **design.md, section 17, open question 4** ("Python version"): marked settled: 3.11 is the minimum, checked on both
  computers on 2026-12-13 (CPython 3.11.18; PyObjC 13.1 on the Mac), and kept by tests/test_python_version.py; library calls
  newer than 3.11 are found only by running the suite on 3.11.
- **README.md**, the developers' setup: add `uv python install 3.11` (for the compile test), on both computers' lines.
  README.md:15 and :31 ("Python 3.11 or newer") stay.
- **design.md, the dependencies line (1773)**: unchanged.
- **docs/capabilities/**: no record names a Python version; none changes.

## Verification

- What the tests can't check: that a player following the README on 3.11 gets a working install. QA plan scenario 1 does it
  by hand on each computer: a fresh 3.11 venv, the README's install line, `leafpeek --help`, `leafpeek doctor` with the game
  open.
- That the compile test doesn't skip: it runs on both computers (each has uv's 3.11), and the round records it.
