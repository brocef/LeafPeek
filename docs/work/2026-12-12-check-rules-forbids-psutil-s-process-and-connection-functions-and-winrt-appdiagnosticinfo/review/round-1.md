---
verdict: accepted
judges: 1
---

# Review round 1: check-rules forbids psutil and AppDiagnosticInfo; the boundary test catches more forms

**Who reviewed:** three read-only reviewers who did not write the code: a reviewer agent on Windows, and on the Mac (the Mac
session) Codex and an adversarial reviewer. Their findings were checked against the code; the change reviewed is 0a4b0bf.

## Acceptance criteria

1. **Met.** `leafpeek check-rules leafpeek/` exits 0; tests/test_rules.py has a case per goal-1 name, `GetWindowTextLengthW`
   included (the longer names are tried first, so it is no longer cut at `GetWindowText`).
2. **Met.** `multiprocessing.Process(target=f)`, the comment and `self.process_iterator` give nothing (test, and by hand).
3. **Met.** 13 new `NEW_SITES` entries and 6 allowed forms pass; `ALLOWED` stays empty. Codex found all 42 entries match.
4. **Met, after this round's fixes** (below): design.md section 2, rules.py's docstring and docs/plugins.md name the new
   names and the check's limits; the capability description now names all of them.
5. **Met.** Windows: 2200 passed, 246 skipped (run by the Windows reviewer as well as in the implement round). The Mac, at
   0a4b0bf (the Mac session): 2406 passed, 45 skipped, 0 failed; check-rules clean.

## Findings and what was done

- "never the packages they import" was not true: `scan()` reads every `.py` file under the folder, so a package kept inside
  it is read. Reworded to "not packages installed outside that folder" in rules.py, design.md and docs/plugins.md (both
  reviewers). Fixed.
- The item's title still named the focus functions, a non-goal. Retitled. Fixed.
- The spec's Design and goal 2 said a star import gets "the module's own kind"; the code's kind is "from os import *", which
  the reviewers judged right. The spec now says so. Fixed.
- The capability description named only one of the check's limits. Completed. Fixed.
- Import forms still missed (`builtins.__import__`, `importlib.__import__`, an f-string or bytes module name), a shadowed
  `__import__` reported (harmless), and the deferred forms in the spec's non-goals, with the rest of pywin32
  (`win32com.client`, `win32file`, `win32event`): moved to a new item (below), as none is a goal here.
- Not changed: `[AW]?` also matches `psutilA` (harmless; every name gets the suffix by design).
- No false alarms: the Windows reviewer scanned every `.py` file in the venv's site-packages for the 9 names; the only hit is
  a real psutil import in NumPy's test helpers.

## Follow-ups

- leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules (filed at the spec review).
- A new item for the boundary test's deferred forms (filed with this round).

## Autonomous decisions

- The verdict: the Windows reviewer recommended `accepted`; Codex accepted; the adversarial reviewer said merge with notes,
  nothing blocking. Chosen: accepted, with every note above applied or moved to a filed item.
