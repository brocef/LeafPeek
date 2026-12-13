# Plan: LeafPeek runs on Python 3.11

Each step leaves the suite passing on 3.14. Step 1 makes it pass on 3.11 too, so steps 2 and 3 can be checked on both.

## Step 1: the fix

- Change `leafpeek/tools/browser_check.py:51`: `f'{s.name} {s.count if s.count is not None else ''}'.strip()` becomes
  `(s.name if s.count is None else f"{s.name} {s.count}")`, inside the same `_grouped(...)` call. The two give the same text:
  the old form's trailing space, when there is no count, was removed by `.strip()`, and an item's name never begins or ends
  with a space.
- Done when: CPython 3.11 compiles every tracked `.py` file; `import leafpeek.cli`, `leafpeek --help` and
  `leafpeek browser-check --help` work on 3.11 (from the scratch venv with `.[windows,dev]`'s requirements); the existing
  tests of browser_check pass on 3.14.

## Step 2: the always-run test

- New file `tests/test_python_version.py`. Contents:
  - `tracked_python_files()`: `git ls-files -z '*.py'` from the repository's root, as paths (the test is skipped with a
    reason if git is missing, as other tests do).
  - `refusals(source: str) -> list[tuple[int, str]]`: line and rule for each form 3.11 can't parse, from
    `tokenize.generate_tokens` on the running Python (3.12+), walking FSTRING_START / FSTRING_MIDDLE / FSTRING_END with a stack
    of open f-strings (delimiter, whether triple-quoted) and, per f-string, the depth of `{` `}` (OP tokens) so that a
    replacement field's expression part is known (it ends at a top-level `:` or `!` or the closing `}`). Rules, as the spec
    numbers them:
    1. a STRING or FSTRING_START inside a field whose quote delimiter equals the enclosing f-string's delimiter (the
       delimiter compared whole: `'` against `'`, `'''` against `'''`), or, for a single-quoted enclosing f-string, whose
       quote character is the same;
    2. a backslash in the text of any token inside a field's expression part (a nested string's text included), and a
       line continuation there (two tokens on different lines with no NL/NEWLINE between them inside a single-quoted
       f-string's field also triggers rule 4);
    3. a COMMENT token inside a field;
    4. an NL token, or a token on a later line than the field's `{`, inside a field of a single-quoted f-string;
    5. a TSTRING_START token (looked up with `getattr(tokenize, "TSTRING_START", None)`, absent before 3.14);
    6. `ast.parse(source, feature_version=(3, 11))` raising SyntaxError (its line).
  - `test_no_file_holds_source_python_3_11_cannot_parse`: for every tracked file, `refusals` is empty; a failure lists
    `path:line rule` for each. Skipped on Python < 3.12 with the reason "the f-string tokens exist from Python 3.12; the
    3.11 compile test covers this Python".
  - `test_each_rule_refuses_its_sample_and_accepts_its_near_miss`, parametrised with one pair per rule, for example:
    1. `f'{'a'}'` refused, `f'''{'a'}'''` and `f'{"a"}'` accepted;
    2. `f"{'\n'.join(x)}"` refused, `f"{x}\n"` accepted;
    3. `f"""{x # c\n}"""` refused (triple-quoted, so only rule 3 applies), `f"{x:#x}"` accepted;
    4. `f"{x +\n y}"` refused, `f"""{x +\n y}"""` accepted;
    5. `t"{x}"` refused (skipped before 3.14), `"t{x}"` accepted;
    6. `type A = int` refused, `A = int` accepted.
- Done when: both tests pass on 3.14; putting the old line 51 back into `browser_check.py` makes the first test fail and
  name `leafpeek/tools/browser_check.py:51` (seen once, then undone; written down in the implement round).

## Step 3: the exact test

- In the same file: `python_3_11()` returns the path of a Python 3.11 or None: `shutil.which("uv")` then
  `uv python find 3.11` (exit 0 and a path whose `--version` starts "Python 3.11"), else `shutil.which("python3.11")`. It
  never runs `uv python install`.
- `test_every_file_compiles_with_python_3_11`: skipped when `python_3_11()` is None, with the message "no Python 3.11 found
  (uv python find 3.11, python3.11 on the PATH)". Otherwise it runs that interpreter once, as a child program started by the
  test (with a timeout), on a short script that reads the file list from standard input and `compile()`s each file,
  printing `path:line: message` for each failure; the test fails with that list if it is not empty.
- Done when: on Windows the test runs (not skipped) and passes; with the old line 51 put back it fails naming the line (seen
  once, then undone).

## Step 4: the full suite on 3.11

- On Windows: the whole suite from the scratch venv (CPython 3.11.18, `.[windows,dev]`'s requirements), with the repository's
  code on the path. On the Mac: the Mac session, the same with `.[mac,dev]`.
- Any 3.11-only failure is fixed in this step, each with a test where one can show it on 3.14; none is known before the runs.
- Done when: both runs pass apart from tests skipped on 3.14 on that computer; the counts are written in the implement round.

## Documentation Sync

CLAUDE.md has no Documentation Sync section and the project declares no `work.documentation`, so the documents this change
touches are chosen here:
- **design.md, section 17, open question 4** ("Python version"): marked settled: 3.11 is the minimum, checked on both
  computers on 2026-12-13 (CPython 3.11.18; PyObjC 13.1 on the Mac), and kept by tests/test_python_version.py.
- **design.md, the dependencies line (1773)**: unchanged ("Python 3.11 or newer" stays true).
- **README.md**: unchanged (it already says 3.11 or newer).
- **docs/capabilities/**: no record names a Python version; none changes (capabilities.yaml declares nothing).

## Verification

- What the tests can't check: that a player following the README on 3.11 gets a working install. QA plan scenario 1 does it
  by hand on each computer: a fresh 3.11 venv, the README's install line, `leafpeek --help`, `leafpeek doctor` with the game
  open.
- That the exact test doesn't skip forever: it is seen running on Windows (step 3), and the round records it.
