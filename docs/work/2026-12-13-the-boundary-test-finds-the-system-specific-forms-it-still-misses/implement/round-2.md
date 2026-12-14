# Implement, round 2 (Mac, 2026-12-14)

This round answers review/round-1.md (the adversarial code reviewer: rejected), with the orchestrator's decisions 1 to 5
recorded there. Only tests/test_os_boundary.py changed in code, besides this item's records and one new follow-up item.
The plan gains step 7, which describes this round.

## What was done, step by step

**Tests first, against round 1's code.** All new cases were added before any code change and run one at a time with a
scratch script outside the repository. Red against round 1:
- `NEW_SITES` (3 of the 11 new entries): `from os import killpg` / `killpg = functools.partial` in another function / a
  call in a third gave `{"os.killpg": 1}`, not 2; the same in one scope gave 1, not 2; `s = signal` / `def f(): s = None` /
  module-level `s.SIGTERM` gave nothing.
- `test_what_is_not_system_specific_is_not_a_site` (the reviewer's from-import variant was the first to fail),
  `test_every_form_of_a_start_is_found`, `test_every_form_of_a_console_event_is_found_and_words_are_not` and
  `test_the_picture_rule_finds_opencv_s_file_calls_however_imported_and_nothing_else` (the reviewer's finding-1 examples).
- The other 8 new `NEW_SITES` entries passed against round 1, as they should: the five pins of decision 4 (which pin
  rules round 1 already had), and three that pin what scoping must not lose (a module alias used in a function, a
  function's import used in a function inside it, an import below its use in the same function). Each was then shown to
  fail when its rule is broken (the mutation table below).

**Decision 1: an assignment never replaces a name an import made.** One rule for every binding, `_Finder._bind_name`:
a name an import made (in this scope or one around it) is kept; otherwise a resolved value makes an alias and an
unresolved one forgets it. `_imported_as` is the one place an import binds a name (and takes it out of `assigned`).

**Decisions 2 and 3: scoped names.** `_Finder` gains `visit_FunctionDef` (and the async one), `visit_Lambda`,
`visit_ClassDef` and the four comprehensions. Each visits its body through `_in_scope`: from a copy of the names around
it, with its parameters forgotten, its own imports read first (`_own_imports`, which reads `if`, `try`, `except`, `with`
and `match` blocks but not a nested function or class), and the names put back afterwards. Decorators, defaults,
annotations and base classes are visited in the scope around. `visit_AnnAssign` (with a value), `visit_For`, comprehension
variables and tuple or list targets (each name given something unresolved) go through `_bind`. `_visit` now reads only the
module's own imports first, so an import inside a function is local to it. It no longer clears the sites after that first
read: noting an import twice adds the same (line, kind) to a set.

**Decision 4: five rules pinned.** New `NEW_SITES` entries: `__import__("os.path", fromlist=["sep"])` then `p.altsep`
(`os.path.altsep`); `import _win32sysloader`; `import_module("os.path")` then `p.altsep`; a call with `creationflags=0` on
line 1 and a dictionary whose `"creationflags"` key is on line 3 (2 lines); `s = signal` / `def f(): import os as s;
s = None; s.killpg(1, 9)` (`os.killpg`).

**Mutation check.** A scratch script made one copy of the file per broken rule and ran every test that needs no
temporary folder and does not scan the repository:

| Rule broken | Tests that fail |
|---|---|
| 1 bare `__import__` ignores `fromlist` | every-form-of-a-new-site |
| 2 no `_win32` prefix | every-form-of-a-new-site |
| 3 no `assigned.discard` on import | every-form-of-a-new-site |
| 4 dictionary key on the dictionary's line | every-form-of-a-new-site |
| 5 `import_module("os.path")` gives `os` | every-form-of-a-new-site |
| 6 names not put back after a scope | new-site, start, not-a-site |
| 7 parameters not forgotten | not-a-site |
| 8 import-made names not kept | new-site, start, console event, picture |
| 9 a scope's own imports not read first | every-form-of-a-new-site |
| 10 imports in functions read for the whole module | not-a-site |
| 11 loop target not bound | not-a-site |
| 12 annotated assignment not bound | not-a-site |
| 13 comprehension variable not bound | not-a-site |
| 14 tuple target not bound | not-a-site |
| 15 `def` name not bound | start |
| 16 lambda parameters not forgotten | not-a-site |

On the first run, 11 to 15 failed no test: the not-a-site variants put `sep = os.sep` inside function `a`, so scoping
alone hid it from `b`. They now use a module-level `sep = os.sep`, so each form must forget it by itself. 15 also failed
no test, because the reviewer's `def sep()` case compares a call's result, which never resolves. I added a starts case in
which a function's own `def run(command)` hides the module's `run = subprocess.run`.

**Comparison with origin/main.** A scratch script ran origin/main's copy and this one on 492 sources: the reviewer's 25
cases from its probe scripts, every `NEW_SITES` entry and multi-line string in this file, and every file in leafpeek/ and
tests/. For each it compared `sites_in`, `starts_in`, `console_events_in` (counts per kind) and `picture_calls_in`
(lines). The new copy finds at least as much as origin/main on every source but one, and on all 25 of the reviewer's
cases. The one exception is leafpeek/platform/mac/windows.py (not scanned by the test, being in platform/): there `Quartz`
falls from 8 lines to 4. `_quartz()` imports Quartz inside itself, and `_window_list` assigns `Quartz = _quartz()`.
origin/main matched the two because they share a name. This is the decided rule that an import inside a function is local
to it, and the same pattern as the reviewer's from-import variant, which must report nothing. The file is still reported
at the import lines.

On the reviewer's cases, origin/main and the new copy give the same or more: `starts_import_overwritten` 2 and 2,
`console_kill_overwritten` 3 and 3, `pictures_overwritten` [1, 4, 5, 7] both, `sites_import_overwritten` 2 and 2. Its
must-report cases (`k_forget_in_inner_scope_starts`, `k_forget_sites`) now report 1 each. Its eight false-report cases
(a to h) report nothing.

**Decision 5.** Filed separately, at low priority:
leafpeek.work/2026-12-14-the-boundary-test-finds-separators-compared-with-a-tuple-of-text-and-a-start-method-compared-with-text.
It does not fit the existing follow-up item, which is about the program a subprocess runs. These two forms are
comparisons that ask which system this is.

**Records.** The spec's non-goal on assignments now describes scopes and says plainly what is still missed and where the
test still reports portable code. Goal 1 and the design say names are scoped. Its autonomous decisions record this
round's decisions. The module docstring says assignments are followed in their own function or class.

## Test result

Run just now from the worktree, on the Mac:
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2925 passed, 46 skipped** in 14 min 28 s
  (the same count as round 1: every new case is an assertion inside an existing test).
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

The Windows run is still not done (no Windows session here). The test reads only syntax trees.

## What the plan or spec got wrong

- The spec claimed that following assignments without scopes "errs towards reporting". It does not: an assignment in one
  function changed what a name meant in another, both ways (findings 1 and 3). The non-goal now says what is still
  missed: an alias used above the assignment that makes it, one made through `global` or held in an attribute, one
  forgotten in a branch, and a function's import used by name in another function. It also says that an import-made name
  reused for something portable is still reported.
- The plan's step 3 read every import in the file first, function-local ones included. That made a function's import
  known everywhere, which is how the reviewer's from-import variant reported portable code. Only the module's own imports
  are read first now, and each scope reads its own.
- My first not-a-site variants did not test the binding rules they were meant to test (the mutation check showed it).

## Records changed

The spec (non-goal, goal 1, design, autonomous decisions) and the plan (step 7). No capability or taxonomy record: none
is declared, and none was needed. The review round review/round-1.md records the rejection. New item filed (decision 5,
above).

## Rejections answered

review/round-1.md (rejected, judges 1): findings 1 to 5, by decisions 1 to 5 as described above.

## Autonomous decisions

- An import-made name is kept against parameters, loop variables and assignments in inner scopes too, not only in its own
  scope. Decision 1 asks that every use origin/main found is found again. origin/main followed only imports, so this is
  what keeps that true. The cost is that `from os import sep` / `def f(sep): sep == ";"` is still reported. "Parameters
  shadow outer aliases" is read as applying to aliases made by assignments.
- A `def` or `class` of a name forgets an assigned name of the same name in the scope around (the reviewer's case h). A
  starts case pins it.
- `import` inside a function is treated like `from ... import` there: local to the function, and known in the functions
  inside it.
- A class body is a scope, and the methods inside it start from the class body's names. Python does not let methods see
  the class body's names, so this can only report more.
- `with ... as name`, `except ... as name`, `:=`, `+=` and `del` are not followed. None of them makes an alias today, so
  none can cause a false report.
- The not-a-site variants use a module-level `sep = os.sep`, a stronger form than the reviewer's function-level one, which
  the existing two-function case still covers.
- The leafpeek/platform/mac/windows.py loss in the comparison is accepted as part of decision 2 (above).
- Decision 5's forms went to a new low-priority item rather than a comment on the subprocess-commands item.
