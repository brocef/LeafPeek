---
verdict: accepted
judges: 3
---

# Review round 3

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) read round 2 (54d37db), and the Mac session read
round 3 (0539821) against round 2's re-review, which was set beforehand as the last round for this item.

## Verdicts

- **Codex on round 2: ACCEPT** for both items. Every trace it was asked for gave the spec's result; comparing old and new scanners
  over today's leafpeek/ and tests/, starts and console events are unchanged, and the only added picture report is a real call
  (tests/conftest.py:274); ten in-memory mutations were each caught.
- **Round 3 against round 2's NOT DONE:** all three findings are fixed. Methods start from the names around their class (plus the
  class body's imports); `with ... as`, `except ... as`, `case` names, `case [*x]`, `case {**x}` and `:=` forget an alias an
  assignment made; the class body as a scope, comprehension variables not leaking, and defaults being visited each have an entry.
  The one thing origin/main found that round 2 missed (an import of a `global` name inside a function) is found again.
- **Checked by the Mac session:** tests/test_os_boundary.py and tests/test_rules.py, 62 passed; the comparison script over every
  source gives, on the reviewer's own overwrite cases, the same counts as origin/main (2/2, 3/3, [1,4,5,7], 2/2), and more on the
  alias cases. The only loss is leafpeek/platform/mac/windows.py, which the test does not scan (accepted in round 2).

## Left as non-goals

`+=` and `del` do not forget an alias; lambdas and comprehensions in a class body see its names. Both are in the spec.

## Not checked here

The Windows run of tests/test_os_boundary.py (criterion 4).

## Autonomous decisions

- Accepted after the round set as the last; later findings would go to a follow-up item unless they were misses of what
  origin/main found or false reports on leafpeek/ code. None remained.
