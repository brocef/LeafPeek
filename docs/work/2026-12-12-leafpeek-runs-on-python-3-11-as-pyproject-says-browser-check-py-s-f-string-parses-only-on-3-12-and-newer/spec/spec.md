# Spec: LeafPeek's minimum Python is 3.13, and that is kept true

(Revised a second time, 2026-12-13: the minimum is raised from 3.11 to 3.13. The first two versions of this spec kept 3.11;
the Mac's full suite on 3.11 showed why it can't be kept. See the decisions at the end.)

## Capability changes

None. No capability record names a Python version. What changes is the promise in `pyproject.toml`, README.md and design.md
(now Python 3.13 or newer), which becomes true and is checked, and design section 18's open question 4 ("Python version"),
which is settled.

## Problem

- `pyproject.toml:10` said `requires-python = ">=3.11"`; README.md:15 and :31 and design.md:1776 said "Python 3.11 or newer".
- On 3.11 nothing starts: `leafpeek/tools/browser_check.py:51` nests a string with the enclosing f-string's own quote, valid
  only from 3.12 (PEP 701), and `leafpeek/cli.py` imports every tool to build its commands.
- On the Mac, below 3.13 no plugin starts: `leafpeek/platform/posix.py:36` and `:53` (`PosixChild.running`, `end_all`) call
  `os.waitid`, which macOS's Python has only from 3.13. The Mac's full suite on CPython 3.11.18: 112 failed, 51 errors, all
  from these two causes (the Mac session, 2026-12-13). `waitid` with `WNOWAIT` is there so that a program's number stays ours
  until we collect it, so that `end_all` can never signal a group whose number was reused (posix.py:31-32, :47-49).
- On Windows, the real 3.11 suite found nothing else in leafpeek/ (2185 passed with the line-51 fix; the only test failure
  was a guard case using `os.chmod(follow_symlinks=False)`, which Windows' Python has only from 3.13).
- Nothing stops code newer than the minimum from coming in: the tests run on 3.14, and `ast.parse(feature_version=...)` misses
  forms. There is no CI.
- An annotation naming something defined further down a file (`def f(x: Later)` above `class Later`) works on 3.14 (PEP 649)
  and fails at import before it; compiling doesn't show it.

## Goals

1. The minimum is 3.13: `pyproject.toml`, README.md (both lines) and design.md say so. Every `leafpeek` command starts on 3.13,
   and the whole suite passes on 3.13 on both computers, with each computer's extra.
2. A test compiles every tracked `.py` file with a real Python of the minimum version, taken from `requires-python`, and fails,
   rather than skipping quietly, when it can't find one but could have.
3. A test requires `from __future__ import annotations` in every tracked `.py` file, apart from files named in it with a reason.
4. Design open question 4 is marked settled, with the reason for 3.13.

## Non-goals

- Supporting 3.11 or 3.12 through a fallback for `os.waitid`: a reaping `os.waitpid` breaks the guarantee above on exactly the
  Macs that would use it, and libc's `waitid` through ctypes needs a hand-built `siginfo_t`.
- A hand-written check of the minimum's grammar (an earlier draft had one; the reviews found misses; the compiler is exact).
- Library calls newer than 3.13: no test finds them; the full-suite runs on 3.13 on both computers are this item's check, and
  later ones are found only by running the suite on 3.13.
- Installing a Python from a test.
- Changing the Python the README recommends (3.14).

## Design

- **The line-51 fix** stays (needed only below 3.12, harmless): the name alone when there is no count, else the name, a space
  and the count, with no nested string using the outer quote. The output is unchanged.
- **The compile test**, `tests/test_python_version.py`: the minimum is read from `pyproject.toml`'s `requires-python`
  (`>=X.Y`), so the test follows it. It finds that Python in this order: the Python running the tests, when it is that version;
  `uv python find X.Y` when `uv` is on the PATH; `pythonX.Y` on the PATH. It never installs. Found: it compiles every file in a
  child Python (with a timeout) and fails listing `path:line: message`. Not found with uv: fails with "run `uv python install
  X.Y`". No uv: skipped with a warning pytest shows.
- **The future-import test** in the same file, with `EXCEPT` = `tests/fixtures/rules/forbidden_example.py` (a test checks its
  line numbers). The 138 files without the import got it in a commit of their own (b6eae0b).
- **The guard's link-chmod case** (tests/test_conftest.py): b6eae0b made it skip where `os.chmod` can't change a link; at 3.13
  every supported Python can, so the skip is removed.
- **Records.** design.md open question 4 settled; design.md's dependencies line, README.md:15 and :31 say 3.13; the README's
  development section names `uv python install 3.13` for the compile test.

## Acceptance criteria

1. On CPython 3.13, `leafpeek --help` and `leafpeek browser-check --help` print their help (Windows from a 3.13 venv; the Mac
   by the Mac session).
2. The whole suite on CPython 3.13 passes with `.[windows,dev]` on Windows and `.[mac,dev]` on the Mac, apart from tests already
   skipped on 3.14 there.
3. On 3.14 on Windows the compile test runs (found 3.13 through uv) and passes; a tracked file holding syntax only 3.14
   accepts (`except A, B:` without brackets, PEP 758) makes it fail naming that file and line (seen once, then undone).
4. The compile test's three outcomes are tested with stand-ins for the search (found, uv without the version, no uv).
5. The future-import test passes; a file without the import, not in `EXCEPT`, makes it fail naming the file.
6. `leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors.
7. design.md's open question 4 is settled, naming both computers and the reason; README.md and design.md say 3.13; the README's
   development section names `uv python install 3.13`.

## Risks

- Players on 3.11 or 3.12 can no longer install LeafPeek. The README already recommends 3.14; nobody outside the project's own
  computers is known to run it yet. *This is a decision made in the owner's place; it is flagged for the owner at qa.*
- The future import changes annotations to strings in every module. Nothing reads them at run time today.
- Library calls newer than 3.13 are found only by running the suite on 3.13.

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
- The minimum (2026-12-13, second revision). The Mac's full suite on 3.11 failed (112 failed, 51 errors) from `os.waitid`,
  which macOS's Python has only from 3.13, and line 51. Options: keep 3.11 with a fallback for `os.waitid`, or raise the
  minimum. The Mac session: raise to 3.13 (a reaping `waitpid` breaks `PosixChild`'s guarantee; `waitid` through ctypes is
  brittle; 3.13 is the lowest version where the code's own calls exist on both computers; the README already recommends 3.14).
  This session: agreed, having first suggested a `waitpid` fallback, withdrawn for the same reason; 3.13 rather than 3.14 keeps
  the promise as wide as the code allows. Chosen: 3.13. **Flagged for the owner at qa**: it changes what players need.
