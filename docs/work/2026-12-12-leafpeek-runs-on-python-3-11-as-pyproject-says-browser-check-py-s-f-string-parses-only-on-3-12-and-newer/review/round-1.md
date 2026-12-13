---
verdict: accepted
judges: 1
---

# Review round 1: LeafPeek's minimum Python is 3.13, and that is kept true

**Who reviewed:** read-only reviewers who did not write the code: a reviewer agent on Windows; on the Mac (the Mac session) an
adversarial reviewer (done, nothing blocking) and Codex (still running when this round was written; the Mac session writes
only if it finds something). The change reviewed: b6eae0b and 274074a.

## Acceptance criteria

1. **Met.** Windows, CPython 3.13.18: `python -m leafpeek --help` and `browser-check --help` print their help (the reviewer
   ran both). The Mac: covered by its whole suite on 3.13 at 274074a, below.
2. **Met.** Windows, 3.13.18: 2200 passed, 246 skipped. The Mac, 3.13.18 at 274074a: 2417 passed, 45 skipped, 1 failed; the
   failure was not this item's (test_capture_names: the Party Quester request named three Windows-only captures, fixed in
   this round's commit), so design.md's "passed on 3.13 on both computers" holds.
3. **Met.** The reviewer: the search found uv's 3.13; 259 files listed and compiled with no error; a PEP 758 line in a scratch
   file gave "multiple exception types must be parenthesized".
4. **Met.** The three outcomes' tests pass.
5. **Met.** The future-import test passes over every file.
6. **Met.** check-rules exits 0; `tcw validate` 0 errors.
7. **Met.** The only "3.11" left outside docs/work is open question 4's history line.

## Findings and what was done (this round's follow-up commit)

- The compile test passes on an empty file list by itself (the future-import test would catch it): it now asserts the list
  is not empty.
- A `requires-python` not of the form `>=X.Y` broke collection with an unhelpful error: a clear assert names the form read.
- The child Python read its file list in the locale's encoding: it now runs with `-X utf8`.
- (The Mac session) both tests now also list untracked `.py` files that git would not ignore, so a new file is checked before
  its commit; and a future import above the module docstring is refused (it leaves the module without `__doc__`, which
  probe.py uses), with a test case.
- The item's title now says 3.13.
- Not changed: `_is_oldest` refuses a bare "Python 3.13" with no patch number (real interpreters always print one); the
  name-only line of browser_check.py:51 has no test of its own (it is the name alone, by reading).
- Corrected in the record: implement round 1's step 2 said b6eae0b only added lines; it also added the link-chmod skip to
  tests/test_conftest.py, which 274074a removed.

## Autonomous decisions

- The verdict: the Windows reviewer recommended `accepted` once the Mac's run on the final code was in; the adversarial
  reviewer found nothing blocking. Chosen: accepted, with the findings above applied.
- The raised minimum remains **flagged for the owner at qa**.
