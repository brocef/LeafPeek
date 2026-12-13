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
2. A test that always runs (on 3.14 too) refuses Python source that 3.11 can't parse, in every tracked `.py` file, for the
   forms 3.12 and later added that the project could plausibly write: the f-string forms of PEP 701, t-strings (3.14), and what
   `ast.parse(..., feature_version=(3, 11))` does refuse (such as `type` statements and `def f[T]`).
3. A second test compiles every tracked `.py` file with a real Python 3.11 when one is installed, and is skipped otherwise,
   with a skip message naming what was looked for.
4. Design open question 4 is marked settled for both computers.

## Non-goals

- Python older than 3.11.
- Library calls that only exist from 3.12 (for example `itertools.batched`, `typing.override`). No test here finds them; the
  full-suite runs on 3.11 on both computers are this item's check of them (goal 1), and anything they find is fixed in this
  item. A later item may add a regular 3.11 run; none is set up here.
- Installing a Python for the tests. The second test never downloads or installs one.
- Changing the Python the README recommends (3.14).

## Design

- **The fix.** `browser_check.py:51` builds the same text without a nested string in a replacement field: the name alone when
  there is no count, else the name, a space and the count. The output is unchanged.
- **The always-run test (goal 2)**, built on the tokenizer of the Python running the tests (3.12 or later; on 3.11 it skips,
  as the second test covers that case exactly). For each tracked `.py` file it reports file and line for:
  1. inside a replacement field, a string or f-string whose quote is the enclosing f-string's own delimiter (the whole
     delimiter is compared: inside `f'''…'''` a `'…'` string is allowed, as 3.11 allows it);
  2. a backslash anywhere in a replacement field's expression part, including inside a nested string's text;
  3. a comment token inside a replacement field (a `#` in a format spec, such as `{x:#x}`, is not a comment and is allowed);
  4. a line break inside a replacement field of a single-quoted (not triple-quoted) f-string;
  5. a t-string (3.14);
  6. anything `ast.parse(source, feature_version=(3, 11))` refuses.
  Each rule has its own small source that the test must refuse and a near miss it must accept, so the test can't pass by
  finding nothing.
- **The exact test (goal 3)** looks for a Python 3.11 with `uv python find 3.11` (when `uv` is on the PATH) or `python3.11`
  on the PATH, never installing one. It compiles every tracked `.py` file with that interpreter in one run and reports each
  failure with file and line. When none is found, it is skipped with the message "no Python 3.11 found (uv python find 3.11,
  python3.11 on the PATH)".
- **The file set** is `git ls-files '*.py'` from the repository's root: leafpeek/, tests/, tools/ and examples/, so the
  test fixtures are included. Should a fixture ever need 3.12-only source on purpose, it is named in the test as excepted.
- **Records.** design.md:1957's open question 4 is marked settled: 3.11 is the minimum, checked on both computers, with
  PyObjC 13.1 on the Mac. README.md is unchanged (it already says 3.11).

## Acceptance criteria

1. On CPython 3.11, `python -c "import leafpeek.cli"` succeeds, and `leafpeek --help` and `leafpeek browser-check --help`
   print their help (run on Windows from the 3.11 venv; on the Mac by the Mac session).
2. The whole suite on CPython 3.11 passes with `.[windows,dev]` on Windows and with `.[mac,dev]` on the Mac, apart from tests
   already skipped on 3.14 there. Any failure that is 3.11-specific is fixed in this item.
3. On CPython 3.14, the always-run test passes over the repository, and each of its six rules refuses its own sample and
   accepts its near miss (a parametrised case per rule).
4. Putting the old line 51 back into `browser_check.py` makes the always-run test fail, naming `browser_check.py` and line 51
   (checked once in implement and written down in the round).
5. On Windows, where uv's 3.11.18 is installed, the exact test runs (it is not skipped) and passes. On a computer without
   3.11 it is skipped with the message above.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.
7. design.md's open question 4 says it is settled, naming both computers and the PyObjC version checked.

## Risks

- The tokenizer rules rebuild part of 3.11's grammar by hand and may drift from it, reporting code 3.11 accepts or missing
  code it refuses. The exact test, where 3.11 is installed, is the backstop. The near-miss cases in criterion 3 guard against
  the first kind.
- The exact test can skip forever on a computer without 3.11, and nothing would say so beyond the skip. Its message names
  what was looked for, and it is known to run on the Windows PC.
- Library calls newer than 3.11 are found only by running the suite on 3.11, which is not done regularly after this item
  (non-goal).
- The `tokenize` module's f-string tokens exist only from 3.12, so the always-run test is skipped when the suite itself runs
  on 3.11; the exact test covers that case.

## Autonomous decisions

- Keep 3.11, and how to keep it true. The read-only advisor here: keep 3.11, rely on the exact test, keep the tokenizer rules
  narrow, compare whole delimiters, cover t-strings and the tools/ and examples/ folders, name the missing interpreter when
  skipping. The Mac session: keep 3.11 (PyObjC installs on 3.11), build the always-run test from the tokenizer with
  `ast.parse(feature_version=(3, 11))` for the rest, give each rule a sample it must refuse, never install a Python in the
  exact test, and state that the full-suite runs are this item's check of library calls. Chosen: both tests, with every one
  of those conditions; they agree.
