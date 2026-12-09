---
verdict: rejected
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer), on the uncommitted tree against db6980b.

## Checks

- Full suite: 1673 passed, 4 skipped.
- check-rules exit 0; `tcw validate` clean.
- All 33 new tests fail with HEAD's settings.py.

## Criteria

1 to 9 are met. 10 ("anywhere in a settings file") is not met.

`parse` correctly refuses:
- hexadecimal, negative hexadecimal, octal, base 60, and decimal with underscores;
- `!!set` and `!!omap`;
- a list that holds itself.

A file holding `1`, 5000 zeros and `.0` reads as infinity, which is refused.

A value from a display is fine. `_too_long` is fast: 100,000 whole numbers take 0.005 s.

## Findings

Belongs to this change (rejects the round):
- `_too_long` (settings.py:61-77) records each container it has visited by its `id`. That includes the temporary
  `(name, value)` pairs that `.items()` makes. Once one is dropped, Python can give a new pair the same id, and the
  walk then skips it without looking inside. So a huge number inside a nested mapping is missed:
  - `extra: {b: …}` written in block form, and deeper nesting;
  - a mapping inside a list;
  - a merge key inside a nested mapping.

  Whether it is caught depends on which ids happen to be reused. The orchestrator confirmed the cause in the code.

  The effects:
  - the core's file with a declared setting missing makes `File.open` raise ValueError, so LeafPeek does not start;
  - a later `File.set` raises the same error;
  - a plugin.yaml declaration with such a mapping as its default or type is left out with Python's own text rather
    than the plain message.

Needs a separate change: nothing new.

## Orchestrator's decisions for implement round 3

- Track by id only containers that are really in the file and can hold themselves: dict, list and set. Keep a
  reference to each one tracked, so its id cannot be reused during the walk.
- Add a dict's keys and values to the walk directly, rather than its `.items()` pairs.
- Add tests for:
  - a nested mapping, at two depths;
  - a mapping inside a list;
  - a merge key inside a nested mapping;
  - each of the three with a declared setting missing from the core's file at start;
  - a plugin.yaml default that is such a mapping.

  Show each new test failing with round 2's code.
