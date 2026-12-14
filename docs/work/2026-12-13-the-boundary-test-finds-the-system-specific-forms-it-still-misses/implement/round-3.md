# Implement, round 3 (Mac, 2026-12-14)

This round answers review/round-2.md (the adversarial code reviewer: NOT DONE), with the orchestrator's decisions 1 to 3
recorded there. Only tests/test_os_boundary.py changed in code, besides this item's records. The plan gains step 8, which
describes this round.

## What was done

**Decision 1: methods start from the names around their class.** While it visits a class body, `_Finder` keeps
`around_class`: the names (and which of them assignments made) from just before the class, and the local names the class
body's own imports bind (`_bound_by`). A function written in the class body, also inside an `if` or `try` there, starts
from the names around the class plus the class body's import-made names, and then its own scope as before. Any scope
inside it (`_in_scope`) clears `around_class`, so a function inside a method is an ordinary nested function. Decorators,
defaults and annotations of a method are still visited in the class body, where Python evaluates them. The class body is
still a scope of its own: what it assigns is forgotten after it.

**Decision 2: more forms forget an assigned name.** `visit_withitem` (`with ... as sep`), `visit_ExceptHandler`
(`except E as sep`), `visit_MatchAs` (`case sep:` and `case [x] as sep:`), `visit_MatchStar` (`case [*sep]`) and
`visit_MatchMapping` (`case {**sep}`) bind the name to something unresolved, through `_bind` or `_bind_name`, so a name an
import made is still kept.

**Correction to implement/round-2.md.** Its autonomous decision says "`with ... as name`, `except ... as name`, `:=`,
`+=` and `del` are not followed. None of them makes an alias today, so none can cause a false report." That is wrong for
the first three: not following them means they do not forget an alias an assignment made, so code that reuses the name
for something portable was reported (review round 2, finding 2). The first two, `case` names and `:=` are now followed.
`+=` and `del` still are not: `sep += ","` and `del sep` after `sep = os.sep` leave `sep` standing for `os.sep`. Neither
form appears in leafpeek/ on such a name; they stay a known gap (the spec's non-goal), not a follow-up.

**Decision 3: three rules pinned.** New `NEW_SITES` entries: `s = signal` / `class T: s = None` / module-level `s.SIGTERM`
(the class body is a scope); `s = signal` / `[s for s in range(3)]` / `s.SIGTERM` (a comprehension's variable does not
leak); `def f(k=os.killpg): pass` (defaults are visited). Also for decision 1: a sites case (a class attribute `s = 1`
does not hide the module's `s` from a method) and a `NEW_SITES` entry for a class body's `import os` used in a method; a
starts case (a method named `run` does not hide the module's `run = subprocess.run` from another method) and one for a
class body's `from subprocess import run` used in a method after `run = None` in the class body.

**Mutation check.** A scratch script made one copy of the file per broken rule and ran the every-form and not-a-site tests:

| Rule broken | Tests that fail |
|---|---|
| m1 methods start from the class body's names | every-form-of-a-new-site, every-form-of-a-start |
| m2 the class body is not a scope | every-form-of-a-new-site |
| m3 the class body's imports not given to methods | every-form-of-a-new-site, every-form-of-a-start |
| m4 a comprehension is not a scope | every-form-of-a-new-site |
| m5 defaults not visited | every-form-of-a-new-site |
| m6 `with ... as` not bound | not-a-site |
| m7 `except ... as` not bound | not-a-site |
| m8 `case` capture not bound | not-a-site |
| m9 `case [*sep]` not bound | not-a-site |
| m10 `case {**sep}` not bound | not-a-site |
| m11 `:=` not bound | not-a-site |
| m12 `global` imports not read first | every-form-of-a-new-site |

**Comparison with origin/main.** The round-2 comparison script ran origin/main's copy and this one on 509 sources (the 492
of round 2 and the multi-line strings this round added): the reviewer's 25 round-1 cases, every `NEW_SITES` entry and
multi-line string in this file, and every file in leafpeek/ and tests/. For each it compared `sites_in`, `starts_in`,
`console_events_in` (counts per kind) and `picture_calls_in` (lines). The new copy finds at least what origin/main found on
every source but one, the same decided exception as round 2: leafpeek/platform/mac/windows.py, which the test does not scan,
where `Quartz` falls from 8 lines to 4 because an import inside `_quartz()` is local to it.

The reviewer's round-2 probe (25 cases) was run as well. It found one more case where origin/main found something round 2
missed: `def setup(): global os; import os` / `def go(): os.killpg(1, 9)`. Since that is a miss of something origin/main
found, it was fixed in this round (autonomous decisions, below); it now reports `os.killpg` 1, as origin/main does. Every
other probe case reports the same as origin/main or more, and its seven must-report-nothing cases (`with ... as`,
`except ... as`, `:=`, `case`, an ordinary from-import, `del`, a method's parameter) report nothing.

## Test result

Run just now from the worktree, on the Mac:
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2925 passed, 46 skipped** in 15 min 29 s (the same count as round 2: every new case is an assertion inside an existing test).
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

The Windows run is still not done (no Windows session here). The test reads only syntax trees.

## What the plan or spec got wrong

- Round 2's decision that a class body's methods start from the class body's names "can only report more" was wrong: a
  class body can forget a name (finding 1).
- Round 2's claim about `with`, `except` and `:=` (above).
- The spec's non-goal listed "a name rebound in another function through `global`" as missed, which also covered an
  import of a `global` name. origin/main's copy found that one, so it is followed now; an assignment through `global` is
  still missed, as the non-goal says.

## Records changed

The spec (non-goal, autonomous decisions) and the plan (step 8). No capability or taxonomy record. review/round-2.md
records the rejection.

## Rejections answered

review/round-2.md (rejected, judges 2): findings 1 to 3, by decisions 1 to 3 as described above.

## Autonomous decisions

- A function written anywhere in the class body's own statements (inside an `if` or `try` there too) counts as a method,
  not only one at the top of the body: Python gives every one of them the same names.
- Lambdas and comprehensions in a class body still start from the class body's names. Python gives a lambda the names
  around the class as well, but the review asked only about functions, and no example of a class-body lambda using a
  module alias exists in leafpeek/. Left as is, recorded here.
- `case {**rest}` (`MatchMapping`) is followed with `MatchAs` and `MatchStar`, since it binds a name the same way.
- `:=` is followed as an assignment (`_stands_for` of its value), not only as something that forgets. It had the same
  false-report problem as `with ... as`, and following it can only find more.
- An import of a name the function declares `global` is read with the module's own imports, cut down to the names so
  declared (`global os; import os, json` makes only `os` the module's). Without it, this round would still miss a use
  origin/main's copy found, which the review's closing rule does not allow to go to a follow-up.
- `+=` and `del` are still not followed (above): neither occurs on an alias in leafpeek/, and both can only cause a false
  report, which leafpeek/'s clean run shows is not happening.
