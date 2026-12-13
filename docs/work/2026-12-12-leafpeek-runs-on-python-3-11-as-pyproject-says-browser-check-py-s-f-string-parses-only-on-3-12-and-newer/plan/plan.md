# Plan: LeafPeek's minimum Python is 3.13, and that is kept true

Each step leaves the suite passing on 3.14. (Revised 2026-12-13, twice: after the Mac session's review the tokenizer test was
dropped; after the Mac's 3.11 suite the minimum became 3.13.)

## Step 1: the line-51 fix

- `leafpeek/tools/browser_check.py:51`: `f'{s.name} {s.count if s.count is not None else ''}'.strip()` becomes
  `(s.name if s.count is None else f'{s.name} {s.count}')` inside the same `_grouped(...)` call (inner quotes differ from the
  outer, so it compiles on any Python 3). Same text: the old form's trailing space was removed by `.strip()`.
- Done when: the existing browser_check tests pass on 3.14.

## Step 2: the future import everywhere (its own commit, b6eae0b)

- A one-off script (scratchpad) added `from __future__ import annotations` to the 138 tracked `.py` files without it, skipping
  any file holding the line anywhere and `tests/fixtures/rules/forbidden_example.py`.
- Done when: only lines were added; the suite passes on 3.14 and on 3.11 (Windows); check-rules exits 0.

## Step 3: the minimum is 3.13

- `pyproject.toml` `requires-python = ">=3.13"`; README.md:15 and :31; design.md's dependencies line; the README's development
  section names `uv python install 3.13`.
- tests/test_conftest.py: the link-chmod skip added in b6eae0b is removed (every supported Python can change a link itself).
- Done when: the text says 3.13 everywhere it named 3.11.

## Step 4: the version tests

- `tests/test_python_version.py`: the minimum read from `requires-python`; `find_oldest_python` (the running Python, uv, the
  PATH); `compile_errors`; `check_compiles` (found, uv without it, no uv); the future-import test with `EXCEPT`; unit tests of
  the search and of a file without the import.
- Done when: all pass on 3.14; the compile test fails naming a file given `except A, B:` without brackets (seen once, undone);
  the future-import test fails naming a file whose import was removed (seen once, undone).

## Step 5: the full suite on 3.13

- Windows: the whole suite from a scratch venv (CPython 3.13.18, `.[windows,dev]`'s requirements). The Mac: the Mac session,
  with `.[mac,dev]`.
- Done when: both pass apart from tests skipped on 3.14 there; the counts are written in the implement round.

## Step 6: design.md open question 4

- Marked settled, with the reason for 3.13 and the tests that keep it.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`, so the documents this change
touches are chosen here: design.md (open question 4, the dependencies line), README.md (setup and development). No capability
record names a Python version.

## Verification

- QA plan scenario 1, by hand on each computer: a fresh 3.13 venv, the README's install line, `leafpeek --help`,
  `leafpeek doctor` with the game open.
- The compile test doesn't skip on either computer (each has uv's 3.13).
