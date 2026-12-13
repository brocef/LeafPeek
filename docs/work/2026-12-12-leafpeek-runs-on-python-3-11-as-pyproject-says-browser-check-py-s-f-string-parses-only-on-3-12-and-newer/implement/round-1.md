# Implement round 1: LeafPeek's minimum Python is 3.13, and that is kept true

The first implement round; there is no earlier rejection to answer. The plan changed during the round (below); the plan and
spec now describe what was built.

## What was done, by plan step

1. **The line-51 fix.** `leafpeek/tools/browser_check.py:51` now writes `(s.name if s.count is None else f'{s.name} {s.count}')`.
   The first version (`f"{s.name} {s.count}"`, double quotes inside the double-quoted outer f-string) was itself 3.12-only:
   Python 3.11 refused it ("f-string: unmatched '('"). The inner quotes now differ from the outer.
2. **The future import everywhere**, committed on its own (b6eae0b): `from __future__ import annotations` added to 138 tracked
   files, by a scratch script that skipped any file holding the line anywhere, and `tests/fixtures/rules/forbidden_example.py`.
   Only lines were added; check-rules exited 0.
3. **The minimum is 3.13.** `pyproject.toml` `requires-python = ">=3.13"`; README.md:15 and :31; design.md's dependencies line;
   the README's development section names `uv python install 3.13`. tests/test_conftest.py's link-chmod skip, added in b6eae0b
   for Windows' 3.11 (`os.chmod(follow_symlinks=False)` exists on Windows only from 3.13), is removed.
4. **The version tests**, new `tests/test_python_version.py` (12 tests): the minimum read from `requires-python`;
   `find_oldest_python` (the running Python, `uv python find`, `pythonX.Y` on the PATH; never installs); the compile test, which
   fails with "run `uv python install 3.13`" when uv has none and is skipped with a warning only when uv is missing; unit tests
   of the search's outcomes; the future-import test with `EXCEPT`, and a test that a file without the import is named.
5. **The full suite on 3.13**: Windows below; the Mac by the Mac session.
6. **design.md open question 4** settled, with the reason for 3.13 and the tests that keep it.

## Acceptance criteria

1. **Met.** On CPython 3.13.18 (Windows, a scratch venv with `.[windows,dev]`'s requirements), `python -m leafpeek --help` and
   `leafpeek browser-check --help` print their help. The Mac: by the Mac session.
2. **Met.** Windows, CPython 3.13.18: 2200 passed, 246 skipped (the same as 3.14). The Mac, CPython 3.13.18 at efa4b79 (before
   this change's tests; the Mac session): 2392 passed, 45 skipped, 0 failed.
3. **Met.** On 3.14 the compile test found 3.13 through uv (`find_oldest_python()` gave uv's 3.13 path) and passed. With
   `except ValueError, TypeError:` appended to leafpeek/tools/info.py it failed with
   "leafpeek/tools/info.py:111: multiple exception types must be parenthesized"; the file was put back.
4. **Met.** `test_the_search_finds_the_oldest_in_order_and_says_whether_uv_is_there` (6 cases),
   `test_a_python_of_another_version_is_not_taken`, `test_uv_without_the_oldest_fails_and_asks_for_it`,
   `test_no_uv_and_no_oldest_skips_with_a_warning`.
5. **Met.** The future-import test passes; with the import removed from leafpeek/tools/rules.py it failed naming that file
   (put back); `test_a_file_without_the_import_is_named`.
6. **Met.** `leafpeek check-rules leafpeek/` exits 0; `tcw validate` 0 errors.
7. **Met.** design.md open question 4 is settled; README.md and design.md say 3.13; the README names `uv python install 3.13`.

## Test results (run just now, 2026-12-13, Windows)

- Whole suite on CPython 3.13.18: 2200 passed, 246 skipped. On CPython 3.14: 2200 passed, 246 skipped.
- Before the minimum changed, the real 3.11.18 suite on Windows (with steps 1-2 and the encoding fix below): 2185 passed,
  247 skipped. Its first run had found 3 failures: my new test's two `text=True` calls without an encoding (fixed), the
  link-chmod case (Windows 3.11 can't), and a detached-program test that passed alone (my own `git stash` had taken the
  uncommitted files away during that run).

## What the plan or spec got wrong

- The plan kept 3.11. The Mac's real 3.11 suite failed (112 failed, 51 errors) from `os.waitid`, which macOS's Python has only
  from 3.13 (leafpeek/platform/posix.py:36, :53). The spec and plan were rewritten for 3.13 (both documents say so).
- My first report to the Mac that "the suite passes on 3.11" was wrong: the wrapper I used ran 3.14's pytest. Corrected to the
  Mac the same day; the counts above are from the real interpreters.
- The first line-51 fix was 3.12-only (step 1).
- Acceptance criterion 3's sample (the old line 51) compiles on 3.13, so the guard was shown with PEP 758 syntax instead.

## Records changed

pyproject.toml, README.md, design.md (dependencies, open question 4). No capability record names a Python version.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`. Evaluated against the whole
change: README.md (setup, development) and design.md updated; CLAUDE.md names no Python version and is unchanged.

## Autonomous decisions

- The minimum (2026-12-13): the Mac session decided 3.13 after its 3.11 failure list; this session agreed (see the spec's
  decisions). **Flagged for the owner at qa: players now need Python 3.13 or newer.**
- Keeping the line-51 fix at 3.13, where it isn't needed: harmless, and the Mac session agreed.
