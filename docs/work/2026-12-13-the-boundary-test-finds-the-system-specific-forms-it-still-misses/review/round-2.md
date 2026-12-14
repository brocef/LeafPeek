---
verdict: rejected
judges: 2
---

# Review round 2: the boundary test finds the system-specific forms it still misses

**Who reviewed:** the adversarial code reviewer, a separate read-only agent that did not write the code, re-reviewing
implement round 2. It ran probe scripts comparing origin/main's tests/test_os_boundary.py with round 2's, and a set of
mutations (copies of the file with one rule broken each). Its verdict: NOT DONE, with three small fixes. The orchestrator
checked each against the code and accepted all three (below).

## Findings

1. **Accepted, fix now.** `visit_ClassDef` makes a class body a scope, and the methods inside it start from the class
   body's names. Python does not work that way: a method sees the names around the class, not the class body's. So a
   class attribute or a method named like a module-level alias hides that alias from every other method. Example:
   `import subprocess` / `run = subprocess.run` / `class T:` / `def run(self): pass` / `def go(self): run(['x'])` gives
   nothing from `starts_in`, where the call in `go` runs `subprocess.run` with no timeout. Round 2's autonomous decision
   that this "can only report more" was wrong: the class body can forget a name as well as make one.
2. **Accepted, fix now.** `with ... as sep`, `except E as sep` and `match x: case sep` (a capture pattern, and the names of
   `*rest` patterns) bind a name, but the visit does not forget an alias an assignment made. With a module-level
   `sep = os.sep`, a function that compares a `with ... as sep` value with `";"` is reported as a separator comparison:
   portable code reported. implement/round-2.md's autonomous decisions say these forms "make no alias today, so none can
   cause a false report". That is not true: not forgetting is what causes it.
3. **Accepted, add tests.** Three rules no test pins (breaking each fails no test): the class body as a scope (once fix 1
   is in); a comprehension's variable not leaking out of it (`import signal` / `s = signal` / `[s for s in range(3)]` /
   `s.SIGTERM` gives `{"signal.SIG*": 1}`); a function's defaults being visited (`import os` / `def f(k=os.killpg): pass`
   gives `{"os.killpg": 1}`).

## Decisions (the orchestrator's)

1. A function written directly in a class body starts from the names around the class, plus the names the class body's
   own imports made (so an import in a class body used by a method is still found). One starts case and one sites case.
2. `with ... as`, `except ... as` and `case` pattern names (`MatchAs`, `MatchStar`) forget an assignment-made alias, by
   binding the name to something unresolved through `_bind`. A must-report-nothing case for each, against a module-level
   `sep = os.sep`. Round 3's record corrects round 2's claim.
3. One `NEW_SITES` entry for each of the three rules, each shown to fail when its rule is broken.

This is the last round for this item. Findings after it that are not misses of something origin/main's copy found, or
false reports on code in leafpeek/, go to a follow-up item instead.

## What implement must do

Decisions 1 to 3, with tests and a mutation check, and the comparison with origin/main's copy again over every source.
