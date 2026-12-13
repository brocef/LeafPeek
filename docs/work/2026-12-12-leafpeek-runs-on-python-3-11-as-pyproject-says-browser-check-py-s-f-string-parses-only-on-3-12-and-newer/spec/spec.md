# Spec: LeafPeek runs on Python 3.11, as it says it does

## Capability changes

None. No capability record names a Python version. What changes is that the promise in `pyproject.toml` and README.md
(Python 3.11 or newer) becomes true, and that design section 17's open question 4 ("Python version") is settled.

## Problem

- `pyproject.toml:10` says `requires-python = ">=3.11"`; README.md:15 says "You need Python 3.11 or newer"; design.md:1773
  says "Python 3.11 or newer".
- `leafpeek/tools/browser_check.py:51` writes `f'{s.name} {s.count if s.count is not None else ''}'` inside a
  replacement field of another f-string: a nested string with the enclosing f-string's own quote, valid only from Python 3.12
  (PEP 701). `leafpeek/cli.py` imports every tool's module to build its commands, so on 3.11 every `leafpeek` command fails
  with a SyntaxError.
- Compiling every tracked `.py` file (`git ls-files '*.py'`: 125 under leafpeek/, 119 under tests/, 7 under tools/, 7 under
  examples/) with CPython 3.11.18 finds that line and no other (checked 2026-12-13).
- Nothing stops such a line from coming back: the tests run on CPython 3.14, which accepts it, and
  `ast.parse(source, feature_version=(3, 11))` on 3.14 does not refuse this form either (checked 2026-12-13). There is no CI.
- design.md:1957, open question 4: "The minimum of 3.11 is a guess to check against PyObjC." The Mac session checked on
  2026-12-13: `.[mac,dev]` installs on CPython 3.11.18 with pyobjc 13.1, and ScreenCaptureKit, Quartz, objc and tkinter import.

## Goals

1. Every `leafpeek` command starts on Python 3.11, and the whole test suite passes on 3.11 on both computers, with each
   computer's extra installed (`.[mac,dev]` on the Mac, `.[windows,dev]` on Windows).
2. A test compiles every tracked `.py` file with a real Python 3.11, and fails, rather than skipping quietly, when it can't
   find one but could have.
3. A test requires `from __future__ import annotations` in every tracked `.py` file, apart from files named in it with a
   reason, so that an annotation naming something defined later in the file (`def f(x: Later)` above `class Later`), which
   3.14 accepts (PEP 649) and 3.11 refuses when the module is imported, can't come back. Compiling doesn't catch that.
4. Design open question 4 is marked settled for both computers.

## Non-goals

- Python older than 3.11.
- A hand-written check of Python 3.11's grammar (an earlier draft had one, built on the tokenizer: the reviews found cases it
  missed and a valid form it refused; the real compiler is exact).
- Library calls that only exist from 3.12 (for example `itertools.batched`, `typing.override`). No test here finds them; the
  full-suite runs on 3.11 on both computers are this item's check of them (goal 1), and anything they find is fixed in this
  item. Keeping 3.11 is a lasting promise that these tests guard only in part.
- Installing a Python from a test. The compile test never downloads or installs one.
- Changing the Python the README recommends (3.14).

## Design

- **The fix.** `browser_check.py:51` builds the same text without a nested string in a replacement field: the name alone when
  there is no count, else the name, a space and the count. The output is unchanged.
- **The compile test (goal 2)**, in a new `tests/test_python_version.py`. It finds a Python 3.11 in this order: the Python
  running the tests, when it is itself 3.11; `uv python find 3.11`, when `uv` is on the PATH; `python3.11` on the PATH. It never
  runs `uv python install`. Then:
  - found: it runs that interpreter once, as a child program the test starts (with a timeout), on a short script that reads
    the file list from standard input and `compile()`s each file (never importing one), and fails listing `path:line: message`
    for each failure;
  - not found, but `uv` is on the PATH: it fails with "no Python 3.11: run `uv python install 3.11`";
  - not found and no `uv`: it is skipped, and also warns (`warnings.warn`, which pytest's summary shows, since the project's
    `addopts` don't print skip reasons), saying what it looked for.
  Both computers have uv's 3.11 now, so the test runs on both.
- **The future-import test (goal 3)**, in the same file, reads each tracked file's syntax tree and requires
  `from __future__ import annotations` among its first statements (after the docstring), except files named in an
  `EXCEPT` table with a reason: `tests/fixtures/rules/forbidden_example.py` (a test checks its line numbers). The 139 files
  without it get it, in a commit of their own, placed after the module docstring and before other imports. Nothing in the
  code reads annotations at run time (`get_type_hints`, `__annotations__`, `inspect.signature`: none, grep 2026-12-13).
- **The file set** of both tests is `git ls-files '*.py'` from the repository's root: leafpeek/, tests/, tools/ and examples/.
- **Records.** design.md:1957's open question 4 is marked settled: 3.11 is the minimum, checked on both computers, with
  PyObjC 13.1 on the Mac; the README's setup for developers names `uv python install 3.11`, so the compile test can run.
  README.md:15 and :31 already say 3.11 and stay.

## Acceptance criteria

1. On CPython 3.11, `python -c "import leafpeek.cli"` succeeds, and `leafpeek --help` and `leafpeek browser-check --help`
   print their help (run on Windows from the 3.11 venv; on the Mac by the Mac session).
2. The whole suite on CPython 3.11 passes with `.[windows,dev]` on Windows and with `.[mac,dev]` on the Mac, apart from tests
   already skipped on 3.14 there. Any failure that is 3.11-specific is fixed in this item.
3. On CPython 3.14 on Windows, the compile test runs (not skipped) and passes; with the old line 51 put back it fails naming
   `leafpeek/tools/browser_check.py:51` (seen once, then undone; written in the implement round).
4. The compile test's three outcomes are each tested by giving it a stand-in for the search (found, uv without 3.11, no uv):
   fails with the files' errors; fails with "run `uv python install 3.11`"; skipped with a warning.
5. The future-import test passes; a file without the import, not in `EXCEPT`, makes it fail naming the file (tested on a
   temporary file list).
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.
7. design.md's open question 4 says it is settled, naming both computers and the PyObjC version checked, and the README's
   developer setup names `uv python install 3.11`.

## Risks

- The future import changes annotations to strings in every module. Nothing reads them at run time today; code that does
  later must use `typing.get_type_hints`.
- Library calls newer than 3.11 are found only by running the suite on 3.11, which is not done regularly after this item
  (non-goal): keeping 3.11 is a lasting promise that is only partly guarded.
- On a computer with neither uv nor python3.11, the compile test only skips, with a warning.

## Autonomous decisions

- Keep 3.11, and how to keep it true. The read-only advisor here: keep 3.11, rely on the exact test, keep the tokenizer rules
  narrow, compare whole delimiters, cover t-strings and the tools/ and examples/ folders, name the missing interpreter when
  skipping. The Mac session: keep 3.11 (PyObjC installs on 3.11), build the always-run test from the tokenizer with
  `ast.parse(feature_version=(3, 11))` for the rest, give each rule a sample it must refuse, never install a Python in the
  exact test, and state that the full-suite runs are this item's check of library calls. Chosen: both tests, with every one
  of those conditions; they agree.
- The tokenizer test (revised after review, 2026-12-13). The Mac session's combined review (Codex: reject; its adversarial
  reviewer: not done) found real 3.11 refusals the six rules missed (`f"{f'{"a"}'}"`, nested format specs, a slice colon,
  a triple-quoted f-string inside a single-quoted one) and a valid form they refused (`f"{x:\` newline `}"`). Chosen: drop
  that test; make the compile test the guard, failing when uv has no 3.11; add the future-import test for forward-referencing
  annotations (shown by the reviewer to break import on 3.11 and not 3.14); leave out `ast.parse(feature_version=(3, 11))`,
  which adds nothing when the compile test runs. Accepted in full: the compiler is exact and a second grammar would drift.
